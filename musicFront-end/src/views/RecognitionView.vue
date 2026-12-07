<script setup>
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  ref,
  watch,
} from "vue";
import axios from "axios";
import ScoreModelRenderer from "@/components/ScoreModelRenderer.vue";
import HorizontalStepper from "@/components/HorizontalStepper.vue";
import { convertLlmResultToScoreModel } from "@/utils/scoreModel.js";

const BACKEND_BASE = "http://127.0.0.1:5002";

const fileInput = ref(null);
const selectedFile = ref(null);
const previewImage = ref(null);
const pipelineStatus = ref("idle");
const errorMessage = ref("");
const activeTab = ref("upload");

const originalImageUrl = ref("");
const yoloBoxes = ref([]);
const jianziSequence = ref([]);
const topologyJson = ref(null);
const llmResult = ref([]);
const musicXml = ref("");
const scoreModel = ref(null);

const imageCanvas = ref(null);
const overlayViewport = ref(null);
const imageNaturalSize = ref({ width: 0, height: 0 });
const imageRenderMeta = ref({
  canvasWidth: 0,
  canvasHeight: 0,
  scale: 1,
  offsetX: 0,
  offsetY: 0,
  drawWidth: 0,
  drawHeight: 0,
  viewX1: 0,
  viewY1: 0,
  viewWidth: 0,
  viewHeight: 0,
});
const selectedGroupId = ref("");
const hoveredGroupId = ref("");
const hoverTooltipLayout = ref({ left: 8, top: 8, width: 320 });
const groupEditorFields = ref({
  right_fingering: "",
  left_fingering: "",
  left_finger: "",
  hui: "",
  xian: "",
});
const groupEditorError = ref("");
const reflowStatusMessage = ref("");
const isReflowing = ref(false);
const llmEditorError = ref("");
const llmStatusMessage = ref("");
const isRenderingFromLlm = ref(false);

const cloneJson = (value, fallback = null) => {
  try {
    return JSON.parse(JSON.stringify(value));
  } catch {
    return fallback;
  }
};

const toNumber = (value, fallback = 0) => {
  const num = Number(value);
  return Number.isFinite(num) ? num : fallback;
};

const ALLOWED_PITCH_VALUES = ["1", "2", "3", "4", "5", "6", "7"];
const ALLOWED_OCTAVE_VALUES = ["1", "2", "3", "4", "5", "6", "7"];
const ALLOWED_DURATION_VALUES = ["1", "2", "4", "8", "16", "32"];

const normalizeEnumValue = (value, allowedValues, fallbackValue) => {
  const text = String(value ?? "").trim();
  return allowedValues.includes(text) ? text : fallbackValue;
};

const extractSequenceOrder = (groupId) => {
  const matched = String(groupId || "").match(/(\d+)/);
  return matched
    ? toNumber(matched[1], Number.MAX_SAFE_INTEGER)
    : Number.MAX_SAFE_INTEGER;
};

const resolveGroupBbox = (group) => {
  if (!group || typeof group !== "object") return null;

  if (Array.isArray(group.group_bbox) && group.group_bbox.length === 4) {
    const [x1, y1, x2, y2] = group.group_bbox.map((v) => toNumber(v));
    if (x2 > x1 && y2 > y1) return [x1, y1, x2, y2];
  }

  const components = Array.isArray(group.components) ? group.components : [];
  if (components.length === 0) return null;

  const xValues = [];
  const yValues = [];
  components.forEach((item) => {
    if (!Array.isArray(item?.bbox) || item.bbox.length !== 4) return;
    xValues.push(toNumber(item.bbox[0]), toNumber(item.bbox[2]));
    yValues.push(toNumber(item.bbox[1]), toNumber(item.bbox[3]));
  });

  if (!xValues.length || !yValues.length) return null;
  const x1 = Math.min(...xValues);
  const y1 = Math.min(...yValues);
  const x2 = Math.max(...xValues);
  const y2 = Math.max(...yValues);

  return x2 > x1 && y2 > y1 ? [x1, y1, x2, y2] : null;
};

const formatJson = (value) => {
  try {
    return JSON.stringify(value ?? {}, null, 2);
  } catch {
    return "{}";
  }
};

const sortedTopologyEntries = computed(() => {
  if (!topologyJson.value || typeof topologyJson.value !== "object") return [];
  return Object.entries(topologyJson.value)
    .filter(([, group]) => group && typeof group === "object")
    .sort((a, b) => extractSequenceOrder(a[0]) - extractSequenceOrder(b[0]))
    .map(([groupId, group]) => ({
      groupId,
      group,
    }));
});

const topologyDisplayEntries = computed(() => {
  return sortedTopologyEntries.value.map((item) => {
    const isDeleted = Boolean(item.group.__deleted);
    const markerType = String(item.group?.marker_type || "")
      .trim()
      .toLowerCase();
    const isMarker = Boolean(
      item.group?.is_marker ||
      item.group?.is_section_start ||
      item.group?.is_section_end ||
      markerType === "start" ||
      markerType === "end",
    );
    const excludeFromLlm = isDeleted || isMarker;
    const displayGroupLabel = String(item.groupId);
    return {
      ...item,
      isDeleted,
      isMarker,
      excludeFromLlm,
      displayGroupLabel,
    };
  });
});

const totalTopologyGroupCount = computed(
  () => topologyDisplayEntries.value.length,
);
const deletedTopologyGroupCount = computed(
  () => topologyDisplayEntries.value.filter((item) => item.isDeleted).length,
);
const markerTopologyGroupCount = computed(
  () =>
    topologyDisplayEntries.value.filter(
      (item) => item.isMarker && !item.isDeleted,
    ).length,
);
const activeTopologyGroupCount = computed(
  () =>
    topologyDisplayEntries.value.filter((item) => !item.excludeFromLlm).length,
);

const topologyOverlayBoxes = computed(() => {
  return topologyDisplayEntries.value
    .map((item) => {
      const bbox = resolveGroupBbox(item.group);
      if (!bbox) return null;
      return {
        ...item,
        bbox,
      };
    })
    .filter(Boolean);
});

const hoveredTopologyGroup = computed(
  () =>
    topologyOverlayBoxes.value.find(
      (item) => item.groupId === hoveredGroupId.value,
    ) || null,
);
const selectedEditorDisplay = computed(
  () =>
    topologyDisplayEntries.value.find(
      (item) => item.groupId === selectedGroupId.value,
    ) || null,
);

const hoveredTopologyPromptFields = computed(() => {
  if (!hoveredTopologyGroup.value) return null;
  const group = hoveredTopologyGroup.value.group || {};
  return {
    "Right Hand": String(group.right_fingering || ""),
    "Left Hand": String(group.left_fingering || ""),
    "Left Finger": String(group.left_finger || ""),
    "Position(Hui)": String(group.hui || ""),
    "String(Xian)": String(group.xian || ""),
  };
});

const hoveredTopologyPromptPreview = computed(() => {
  if (!hoveredTopologyPromptFields.value) return "";
  return formatJson(hoveredTopologyPromptFields.value);
});

const topologyStageStyle = computed(() => {
  const canvasWidth = Math.max(
    0,
    Math.floor(toNumber(imageRenderMeta.value.canvasWidth, 0)),
  );
  const canvasHeight = Math.max(
    0,
    Math.floor(toNumber(imageRenderMeta.value.canvasHeight, 0)),
  );
  if (canvasWidth <= 0 || canvasHeight <= 0) {
    return { width: "100%", minHeight: "320px" };
  }
  return {
    width: `${canvasWidth}px`,
    height: `${canvasHeight}px`,
  };
});

const getTopologyBoxStyle = (bbox) => {
  if (!Array.isArray(bbox) || bbox.length !== 4) return { display: "none" };
  const x1 = toNumber(bbox[0], 0);
  const y1 = toNumber(bbox[1], 0);
  const x2 = toNumber(bbox[2], 0);
  const y2 = toNumber(bbox[3], 0);
  if (x2 <= x1 || y2 <= y1) return { display: "none" };

  const meta = imageRenderMeta.value;
  const canvasWidthRaw = toNumber(meta.canvasWidth, 0);
  const canvasHeightRaw = toNumber(meta.canvasHeight, 0);
  const scale = toNumber(meta.scale, 0);
  const viewX1 = toNumber(meta.viewX1, 0);
  const viewY1 = toNumber(meta.viewY1, 0);
  if (canvasWidthRaw <= 0 || canvasHeightRaw <= 0 || scale <= 0)
    return { display: "none" };
  const canvasWidth = Math.max(1, canvasWidthRaw);
  const canvasHeight = Math.max(1, canvasHeightRaw);

  const leftPx = toNumber(meta.offsetX, 0) + (x1 - viewX1) * scale;
  const topPx = toNumber(meta.offsetY, 0) + (y1 - viewY1) * scale;
  const widthPx = (x2 - x1) * scale;
  const heightPx = (y2 - y1) * scale;

  return {
    left: `${(leftPx / canvasWidth) * 100}%`,
    top: `${(topPx / canvasHeight) * 100}%`,
    width: `${(widthPx / canvasWidth) * 100}%`,
    height: `${(heightPx / canvasHeight) * 100}%`,
  };
};

const getSafeBbox = (bbox) => {
  if (!Array.isArray(bbox) || bbox.length !== 4) return null;
  const x1 = toNumber(bbox[0], 0);
  const y1 = toNumber(bbox[1], 0);
  const x2 = toNumber(bbox[2], 0);
  const y2 = toNumber(bbox[3], 0);
  if (x2 <= x1 || y2 <= y1) return null;
  return [x1, y1, x2, y2];
};

const selectedGroupObject = computed(() =>
  selectedGroupId.value
    ? topologyJson.value?.[selectedGroupId.value] || null
    : null,
);

const selectedGroupCropBbox = computed(() =>
  getSafeBbox(resolveGroupBbox(selectedGroupObject.value)),
);

const computeFocusSourceBbox = (imgWidth, imgHeight) => {
  const candidateBboxes = [];

  topologyDisplayEntries.value.forEach((item) => {
    const bbox = getSafeBbox(resolveGroupBbox(item.group));
    if (bbox) candidateBboxes.push(bbox);
  });

  if (candidateBboxes.length === 0) {
    yoloBoxes.value.forEach((box) => {
      const bbox = getSafeBbox(box?.bbox);
      if (bbox) candidateBboxes.push(bbox);
    });
  }

  if (candidateBboxes.length === 0) {
    return { x1: 0, y1: 0, x2: imgWidth, y2: imgHeight };
  }

  const minX = Math.min(...candidateBboxes.map((b) => b[0]));
  const minY = Math.min(...candidateBboxes.map((b) => b[1]));
  const maxX = Math.max(...candidateBboxes.map((b) => b[2]));
  const maxY = Math.max(...candidateBboxes.map((b) => b[3]));

  const spanX = Math.max(1, maxX - minX);
  const spanY = Math.max(1, maxY - minY);
  const padX = Math.max(16, spanX * 0.08);
  const padY = Math.max(16, spanY * 0.08);

  return {
    x1: Math.max(0, minX - padX),
    y1: Math.max(0, minY - padY),
    x2: Math.min(imgWidth, maxX + padX),
    y2: Math.min(imgHeight, maxY + padY),
  };
};

const buildCropImageStyle = (
  bbox,
  viewportWidth = 180,
  viewportHeight = 80,
) => {
  const safe = getSafeBbox(bbox);
  const naturalWidth = toNumber(imageNaturalSize.value.width, 0);
  const naturalHeight = toNumber(imageNaturalSize.value.height, 0);
  if (!safe || naturalWidth <= 0 || naturalHeight <= 0) return {};

  const pad = 8;
  const sx = Math.max(0, safe[0] - pad);
  const sy = Math.max(0, safe[1] - pad);
  const ex = Math.min(naturalWidth, safe[2] + pad);
  const ey = Math.min(naturalHeight, safe[3] + pad);
  const cropW = Math.max(1, ex - sx);
  const cropH = Math.max(1, ey - sy);
  const scale = Math.min(viewportWidth / cropW, viewportHeight / cropH);
  const scaledImageW = naturalWidth * scale;
  const scaledImageH = naturalHeight * scale;
  const offsetX = -sx * scale + (viewportWidth - cropW * scale) / 2;
  const offsetY = -sy * scale + (viewportHeight - cropH * scale) / 2;

  return {
    width: `${scaledImageW}px`,
    height: `${scaledImageH}px`,
    left: `${offsetX}px`,
    top: `${offsetY}px`,
  };
};

const updateHoverTooltipPosition = (event) => {
  if (!event) return;

  const viewportWidth =
    window.innerWidth || document.documentElement.clientWidth || 1200;
  const viewportHeight =
    window.innerHeight || document.documentElement.clientHeight || 800;
  const cursorX = event.clientX;
  const cursorY = event.clientY;
  const width = Math.max(240, Math.min(360, Math.floor(viewportWidth * 0.28)));
  const height = 190;
  const gap = 18;
  const edgePadding = 8;
  const preferLeft = cursorX > viewportWidth * 0.6;

  let left = preferLeft ? cursorX - width - gap : cursorX + gap;
  if (left + width > viewportWidth - edgePadding) {
    left = cursorX - width - gap;
  }
  if (left < edgePadding) {
    left = Math.min(cursorX + gap, viewportWidth - width - edgePadding);
  }

  let top = cursorY - Math.round(height * 0.36);
  if (top + height > viewportHeight - edgePadding) {
    top = viewportHeight - height - edgePadding;
  }
  if (top < edgePadding) {
    top = edgePadding;
  }

  const cursorGap = 16;
  const cursorInsideTooltip =
    cursorX >= left - cursorGap &&
    cursorX <= left + width + cursorGap &&
    cursorY >= top - cursorGap &&
    cursorY <= top + height + cursorGap;

  if (cursorInsideTooltip) {
    const belowTop = cursorY + gap;
    const aboveTop = cursorY - height - gap;
    if (belowTop + height <= viewportHeight - edgePadding) {
      top = belowTop;
    } else if (aboveTop >= edgePadding) {
      top = aboveTop;
    }
  }

  hoverTooltipLayout.value = { left, top, width };
};

const onGroupBoxMouseEnter = (groupId, event) => {
  hoveredGroupId.value = groupId;
  updateHoverTooltipPosition(event);
};

const onGroupBoxMouseMove = (event) => {
  if (!hoveredGroupId.value) return;
  updateHoverTooltipPosition(event);
};

const onGroupBoxMouseLeave = () => {
  hoveredGroupId.value = "";
};

const hoverTooltipStyle = computed(() => {
  if (!hoveredTopologyGroup.value) return {};
  return {
    position: "fixed",
    left: `${hoverTooltipLayout.value.left}px`,
    top: `${hoverTooltipLayout.value.top}px`,
    width: `${hoverTooltipLayout.value.width}px`,
  };
});

let cvRenderTimer = null;
const scheduleRenderImageWithBoxes = (delayMs = 0) => {
  if (cvRenderTimer) {
    clearTimeout(cvRenderTimer);
    cvRenderTimer = null;
  }
  cvRenderTimer = setTimeout(
    () => {
      renderImageWithBoxes();
    },
    Math.max(0, delayMs),
  );
};

const handleWindowResize = () => {
  if (activeTab.value !== "cv" || !originalImageUrl.value) return;
  scheduleRenderImageWithBoxes(0);
};

onMounted(() => {
  window.addEventListener("resize", handleWindowResize);
});

watch(
  () => activeTab.value,
  (tab) => {
    if (tab === "cv" && originalImageUrl.value) {
      scheduleRenderImageWithBoxes(0);
    }
  },
);

onBeforeUnmount(() => {
  window.removeEventListener("resize", handleWindowResize);
  if (cvRenderTimer) {
    clearTimeout(cvRenderTimer);
    cvRenderTimer = null;
  }
});

const resetTopologyInteractionState = () => {
  selectedGroupId.value = "";
  hoveredGroupId.value = "";
  hoverTooltipLayout.value = { left: 8, top: 8, width: 320 };
  groupEditorFields.value = {
    right_fingering: "",
    left_fingering: "",
    left_finger: "",
    hui: "",
    xian: "",
  };
  groupEditorError.value = "";
  reflowStatusMessage.value = "";
  llmEditorError.value = "";
  llmStatusMessage.value = "";
  isReflowing.value = false;
  isRenderingFromLlm.value = false;
};

const loadEditorFromGroup = (groupId) => {
  const group = topologyJson.value?.[groupId];
  if (!group || typeof group !== "object") {
    groupEditorFields.value = {
      right_fingering: "",
      left_fingering: "",
      left_finger: "",
      hui: "",
      xian: "",
    };
    return;
  }
  groupEditorFields.value = {
    right_fingering: String(group.right_fingering || ""),
    left_fingering: String(group.left_fingering || ""),
    left_finger: String(group.left_finger || ""),
    hui: String(group.hui || ""),
    xian: String(group.xian || ""),
  };
};

const openGroupEditor = (groupId) => {
  selectedGroupId.value = groupId;
  groupEditorError.value = "";
  loadEditorFromGroup(groupId);
};

const closeGroupEditor = () => {
  selectedGroupId.value = "";
  groupEditorFields.value = {
    right_fingering: "",
    left_fingering: "",
    left_finger: "",
    hui: "",
    xian: "",
  };
  groupEditorError.value = "";
};

const restoreSelectedGroup = () => {
  if (!selectedGroupId.value) return;
  loadEditorFromGroup(selectedGroupId.value);
  groupEditorError.value = "";
};

const saveSelectedGroupJson = () => {
  if (!selectedGroupId.value || !topologyJson.value?.[selectedGroupId.value])
    return;
  const currentGroup = topologyJson.value[selectedGroupId.value];
  const mergedGroup = { ...currentGroup };
  mergedGroup.right_fingering = String(
    groupEditorFields.value.right_fingering || "",
  ).trim();
  mergedGroup.left_fingering = String(
    groupEditorFields.value.left_fingering || "",
  ).trim();
  mergedGroup.left_finger = String(
    groupEditorFields.value.left_finger || "",
  ).trim();
  mergedGroup.hui = String(groupEditorFields.value.hui || "").trim();
  mergedGroup.xian = String(groupEditorFields.value.xian || "").trim();

  mergedGroup.fingering =
    mergedGroup.right_fingering || mergedGroup.left_fingering || "";
  mergedGroup.finger = mergedGroup.left_finger;
  mergedGroup.position = mergedGroup.hui;
  mergedGroup.string = mergedGroup.xian;

  const bbox = resolveGroupBbox(mergedGroup);
  if (bbox) mergedGroup.group_bbox = bbox;
  mergedGroup.sequence_index = Math.max(
    1,
    Math.round(
      toNumber(
        mergedGroup.sequence_index,
        extractSequenceOrder(selectedGroupId.value),
      ),
    ),
  );

  topologyJson.value = {
    ...topologyJson.value,
    [selectedGroupId.value]: mergedGroup,
  };

  groupEditorError.value = "";
  const selectedDisplay = topologyDisplayEntries.value.find(
    (item) => item.groupId === selectedGroupId.value,
  );
  const selectedLabel =
    selectedDisplay?.displayGroupLabel || selectedGroupId.value;
  reflowStatusMessage.value = `${selectedLabel} 已保存，可点击 "Next: music-theoretic reasoning"。`;
};

const toggleGroupDeleted = (groupId = selectedGroupId.value) => {
  if (!groupId || !topologyJson.value?.[groupId]) return;
  const currentGroup = topologyJson.value[groupId];
  const updatedGroup = {
    ...currentGroup,
    __deleted: !Boolean(currentGroup.__deleted),
  };
  topologyJson.value = {
    ...topologyJson.value,
    [groupId]: updatedGroup,
  };

  if (selectedGroupId.value === groupId) {
    loadEditorFromGroup(groupId);
  }

  const selectedDisplay = topologyDisplayEntries.value.find(
    (item) => item.groupId === groupId,
  );
  const selectedLabel = selectedDisplay?.displayGroupLabel || groupId;
  reflowStatusMessage.value = updatedGroup.__deleted
    ? `${selectedLabel} 已标记删除。`
    : `${selectedLabel} 已取消删除标记。`;
};

const buildReflowTopologyPayload = () => {
  const payload = {};

  topologyDisplayEntries.value.forEach((item) => {
    const { groupId, group, excludeFromLlm } = item;
    if (excludeFromLlm) return;

    const cleaned = cloneJson(group, {});
    delete cleaned.__deleted;
    cleaned.sequence_index = extractSequenceOrder(groupId);

    const rightFingering = String(cleaned.right_fingering || "").trim();
    const leftFingering = String(cleaned.left_fingering || "").trim();
    const leftFinger = String(
      cleaned.left_finger || cleaned.finger || "",
    ).trim();
    const hui = String(cleaned.hui || cleaned.position || "").trim();
    const xian = String(
      cleaned.xian || cleaned.string || cleaned.xian_digit || "",
    ).trim();

    cleaned.right_fingering = rightFingering;
    cleaned.left_fingering = leftFingering;
    cleaned.left_finger = leftFinger;
    cleaned.hui = hui;
    cleaned.xian = xian;
    cleaned.fingering = String(
      cleaned.fingering || rightFingering || leftFingering || "",
    ).trim();
    cleaned.finger = String(cleaned.finger || leftFinger || "").trim();
    cleaned.position = String(cleaned.position || hui || "").trim();
    cleaned.string = String(cleaned.string || xian || "").trim();

    const bbox = resolveGroupBbox(cleaned);
    if (bbox) cleaned.group_bbox = bbox;

    payload[String(groupId)] = cleaned;
  });

  return payload;
};

const normalizeLlmNoteInPlace = (note) => {
  if (!note || typeof note !== "object") return;
  note.pitch = normalizeEnumValue(note.pitch, ALLOWED_PITCH_VALUES, "1");
  note.octave = normalizeEnumValue(note.octave, ALLOWED_OCTAVE_VALUES, "4");
  note.duration = normalizeEnumValue(
    note.duration,
    ALLOWED_DURATION_VALUES,
    "4",
  );
};

const normalizeLlmField = (index, field) => {
  if (!Array.isArray(llmResult.value) || !llmResult.value[index]) return;
  const note = llmResult.value[index];
  if (field === "pitch") {
    note.pitch = normalizeEnumValue(note.pitch, ALLOWED_PITCH_VALUES, "1");
  } else if (field === "octave") {
    note.octave = normalizeEnumValue(note.octave, ALLOWED_OCTAVE_VALUES, "4");
  } else if (field === "duration") {
    note.duration = normalizeEnumValue(
      note.duration,
      ALLOWED_DURATION_VALUES,
      "4",
    );
  } else {
    normalizeLlmNoteInPlace(note);
  }
};

const buildLlmRenderPayload = () => {
  if (!Array.isArray(llmResult.value)) return [];
  return llmResult.value
    .filter((item) => item && typeof item === "object")
    .map((item) => {
      const note = cloneJson(item, {});
      note.pitch = normalizeEnumValue(note.pitch, ALLOWED_PITCH_VALUES, "1");
      note.octave = normalizeEnumValue(note.octave, ALLOWED_OCTAVE_VALUES, "4");
      note.duration = normalizeEnumValue(
        note.duration,
        ALLOWED_DURATION_VALUES,
        "4",
      );
      return note;
    });
};

const hasMusicXmlForExport = computed(
  () => typeof musicXml.value === "string" && musicXml.value.trim().length > 0,
);

const exportMusicXml = () => {
  const xmlText = String(musicXml.value || "").trim();
  if (!xmlText) {
    errorMessage.value = "当前没有可导出的 MusicXML。请先完成打谱渲染。";
    return;
  }

  try {
    const blob = new Blob([xmlText], {
      type: "application/vnd.recordare.musicxml+xml;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const now = new Date();
    const stamp = [
      now.getFullYear(),
      String(now.getMonth() + 1).padStart(2, "0"),
      String(now.getDate()).padStart(2, "0"),
      String(now.getHours()).padStart(2, "0"),
      String(now.getMinutes()).padStart(2, "0"),
      String(now.getSeconds()).padStart(2, "0"),
    ].join("");
    const filename = `boyajiepu_${stamp}.musicxml`;

    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  } catch (error) {
    errorMessage.value = error?.message || "导出 MusicXML 失败";
  }
};

const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const rerunFromEditedTopology = async () => {
  const topologyPayload = buildReflowTopologyPayload();
  if (Object.keys(topologyPayload).length === 0) {
    errorMessage.value = "至少保留一个有效减字组后再进入下一步。";
    return;
  }
  const previousSelectedGroupId = selectedGroupId.value;

  isReflowing.value = true;
  errorMessage.value = "";
  llmEditorError.value = "";
  llmStatusMessage.value = "";
  reflowStatusMessage.value =
    "正在基于修正结果执行下一步（拓扑 -> 乐理推理）...";
  pipelineStatus.value = "topology";
  activeTab.value = "topology";
  llmResult.value = [];

  try {
    const responsePromise = axios.post(
      `${BACKEND_BASE}/api/reflow_from_topology`,
      {
        topology_json: topologyPayload,
      },
    );

    await delay(7000);
    pipelineStatus.value = "llm";
    activeTab.value = "llm";
    llmStatusMessage.value = "正在执行乐理推理，请稍候...";

    const response = await responsePromise;
    const data = response?.data?.data || {};

    topologyJson.value = cloneJson(data.topology_json, topologyPayload);
    jianziSequence.value = cloneJson(data.jianzi_sequence, []);
    llmResult.value = cloneJson(data.llm_result, []);
    llmResult.value.forEach((note) => normalizeLlmNoteInPlace(note));
    musicXml.value = data.music_xml || "";
    if (Array.isArray(llmResult.value) && llmResult.value.length > 0) {
      scoreModel.value = convertLlmResultToScoreModel(llmResult.value, {
        strict: false,
      });
    } else {
      scoreModel.value =
        data.score_model || convertLlmResultToScoreModel([], { strict: false });
    }

    reflowStatusMessage.value =
      '乐理推理已完成，请在 LLM 页修正 Pitch/Octave/Duration 后点击 "Next: render score"。';
    llmStatusMessage.value = "乐理推理已完成，可先修正 Pitch/Octave/Duration。";
    selectedGroupId.value =
      previousSelectedGroupId &&
      topologyJson.value &&
      Object.prototype.hasOwnProperty.call(
        topologyJson.value,
        previousSelectedGroupId,
      )
        ? previousSelectedGroupId
        : "";
    if (selectedGroupId.value) {
      await nextTick();
      loadEditorFromGroup(selectedGroupId.value);
    }
  } catch (error) {
    pipelineStatus.value = "error";
    llmStatusMessage.value = "";
    errorMessage.value =
      error.response?.data?.message || error.message || "重跑失败";
  } finally {
    isReflowing.value = false;
  }
};

const goNextFromLlmToRender = async () => {
  const llmPayload = buildLlmRenderPayload();
  if (!llmPayload.length) {
    llmEditorError.value = "当前没有可渲染的音符，请先完成上一步推理。";
    return;
  }

  isRenderingFromLlm.value = true;
  errorMessage.value = "";
  llmEditorError.value = "";
  llmStatusMessage.value = "正在根据修正后的 LLM 结果生成打谱渲染...";

  try {
    const response = await axios.post(
      `${BACKEND_BASE}/api/render_from_llm_result`,
      {
        llm_result: llmPayload,
      },
    );
    const data = response?.data?.data || {};

    llmResult.value = cloneJson(data.llm_result, llmPayload);
    llmResult.value.forEach((note) => normalizeLlmNoteInPlace(note));
    musicXml.value = data.music_xml || "";
    if (data.score_model) {
      scoreModel.value = cloneJson(data.score_model, null);
    } else {
      scoreModel.value = convertLlmResultToScoreModel(llmResult.value, {
        strict: false,
      });
    }

    pipelineStatus.value = "xml";
    activeTab.value = "xml";
    pipelineStatus.value = "success";
    llmStatusMessage.value = "已基于修正结果完成打谱渲染。";
  } catch (error) {
    llmEditorError.value =
      error.response?.data?.message ||
      error.message ||
      "从修正后的 LLM 结果生成渲染失败";
  } finally {
    isRenderingFromLlm.value = false;
  }
};

const onDragOver = (e) => {
  e.preventDefault();
  e.dataTransfer.dropEffect = "copy";
};

const onDrop = (e) => {
  e.preventDefault();
  if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
    handleFileSelection(e.dataTransfer.files[0]);
  }
};

const onFileSelectChange = (e) => {
  if (e.target.files && e.target.files.length > 0) {
    handleFileSelection(e.target.files[0]);
  }
};

const handleFileSelection = (file) => {
  if (!file.type.startsWith("image/")) {
    errorMessage.value = "请上传图片文件。";
    return;
  }
  selectedFile.value = file;
  errorMessage.value = "";

  pipelineStatus.value = "idle";
  activeTab.value = "upload";
  originalImageUrl.value = "";
  yoloBoxes.value = [];
  jianziSequence.value = [];
  topologyJson.value = null;
  llmResult.value = [];
  musicXml.value = "";
  scoreModel.value = null;
  imageNaturalSize.value = { width: 0, height: 0 };
  imageRenderMeta.value = {
    canvasWidth: 0,
    canvasHeight: 0,
    scale: 1,
    offsetX: 0,
    offsetY: 0,
    drawWidth: 0,
    drawHeight: 0,
    viewX1: 0,
    viewY1: 0,
    viewWidth: 0,
    viewHeight: 0,
  };
  resetTopologyInteractionState();

  const reader = new FileReader();
  reader.onload = (e) => {
    previewImage.value = e.target.result;
  };
  reader.readAsDataURL(file);
};

const renderImageWithBoxes = () => {
  if (!imageCanvas.value || !originalImageUrl.value) return;

  const canvas = imageCanvas.value;
  const viewport = overlayViewport.value || canvas.parentElement;
  const viewportWidth = Math.max(
    1,
    Math.floor(toNumber(viewport?.clientWidth || canvas.clientWidth, 1)),
  );
  const viewportHeight = Math.max(
    1,
    Math.floor(toNumber(viewport?.clientHeight || canvas.clientHeight, 1)),
  );

  const ctx = canvas.getContext("2d");
  const img = new Image();
  img.onload = () => {
    const focus = computeFocusSourceBbox(img.width, img.height);
    const viewX1 = Math.max(0, toNumber(focus.x1, 0));
    const viewY1 = Math.max(0, toNumber(focus.y1, 0));
    const viewWidth = Math.max(1, toNumber(focus.x2, img.width) - viewX1);
    const viewHeight = Math.max(1, toNumber(focus.y2, img.height) - viewY1);

    const scale = viewportWidth / viewWidth;
    const drawWidth = viewWidth * scale;
    const drawHeight = viewHeight * scale;
    const stageWidth = Math.max(1, Math.round(viewportWidth));
    const stageHeight = Math.max(
      1,
      Math.round(Math.max(drawHeight, viewportHeight)),
    );
    const offsetX = (stageWidth - drawWidth) / 2;
    const offsetY =
      drawHeight < viewportHeight ? (stageHeight - drawHeight) / 2 : 0;

    canvas.width = stageWidth;
    canvas.height = stageHeight;

    imageNaturalSize.value = { width: img.width, height: img.height };
    imageRenderMeta.value = {
      canvasWidth: stageWidth,
      canvasHeight: stageHeight,
      scale,
      offsetX,
      offsetY,
      drawWidth,
      drawHeight,
      viewX1,
      viewY1,
      viewWidth,
      viewHeight,
    };

    ctx.clearRect(0, 0, stageWidth, stageHeight);
    ctx.drawImage(
      img,
      viewX1,
      viewY1,
      viewWidth,
      viewHeight,
      offsetX,
      offsetY,
      drawWidth,
      drawHeight,
    );
  };
  img.src = `${BACKEND_BASE}${originalImageUrl.value}`;
};

const applyPipelineResult = (data, fallbackImageUrl = "") => {
  originalImageUrl.value = data.original_image_url || fallbackImageUrl;
  yoloBoxes.value = cloneJson(data.yolo_boxes, []);
  jianziSequence.value = cloneJson(data.jianzi_sequence, []);
  topologyJson.value = cloneJson(data.topology_json, null);
  llmResult.value = cloneJson(data.llm_result, []);
  llmResult.value.forEach((note) => normalizeLlmNoteInPlace(note));
  musicXml.value = data.music_xml || "";
  imageNaturalSize.value = { width: 0, height: 0 };
  imageRenderMeta.value = {
    canvasWidth: 0,
    canvasHeight: 0,
    scale: 1,
    offsetX: 0,
    offsetY: 0,
    drawWidth: 0,
    drawHeight: 0,
    viewX1: 0,
    viewY1: 0,
    viewWidth: 0,
    viewHeight: 0,
  };
  resetTopologyInteractionState();

  if (Array.isArray(data.llm_result) && data.llm_result.length > 0) {
    scoreModel.value = convertLlmResultToScoreModel(data.llm_result, {
      strict: false,
    });
  } else {
    scoreModel.value =
      data.score_model || convertLlmResultToScoreModel([], { strict: false });
  }
};

const uploadAndProcess = async () => {
  if (!selectedFile.value) {
    errorMessage.value = "请先上传图片后再开始打谱。";
    return;
  }

  pipelineStatus.value = "uploading";
  errorMessage.value = "";

  const formData = new FormData();
  formData.append("file", selectedFile.value);
  formData.append("run_mode", "step1");

  try {
    const response = await axios.post(`${BACKEND_BASE}/api/upload`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    const data = response.data.data;

    pipelineStatus.value = "cv";
    activeTab.value = "cv";
    applyPipelineResult(data);
    scheduleRenderImageWithBoxes(120);
    reflowStatusMessage.value =
      '识别与聚合已完成。请先校对 group，再点击 "Next: music-theoretic reasoning"。';
  } catch (error) {
    pipelineStatus.value = "error";
    errorMessage.value =
      error.response?.data?.message || error.message || "上传处理失败";
  }
};

const loadSavedTestPictureResult = async () => {
  try {
    pipelineStatus.value = "uploading";
    errorMessage.value = "";
    const res = await axios.get(
      `${BACKEND_BASE}/static/uploads/testpicture-1.jpg_result.json`,
      {
        responseType: "text",
        transformResponse: [(value) => value],
      },
    );
    const text = String(res.data || "").replace(/^\uFEFF/, "");
    const data = JSON.parse(text);

    pipelineStatus.value = "cv";
    activeTab.value = "cv";
    applyPipelineResult(data, "/static/uploads/testpicture-1.jpg");
    scheduleRenderImageWithBoxes(120);
    reflowStatusMessage.value = "";
    llmStatusMessage.value = "";
    llmEditorError.value = "";

    await delay(800);
    pipelineStatus.value = "topology";
    activeTab.value = "topology";
    await delay(800);
    pipelineStatus.value = "llm";
    activeTab.value = "llm";
    await delay(800);
    pipelineStatus.value = "xml";
    activeTab.value = "xml";
    await delay(500);
    pipelineStatus.value = "success";
  } catch (error) {
    pipelineStatus.value = "error";
    errorMessage.value =
      error.response?.data?.message || error.message || "加载预计算结果失败";
  }
};

const reuploadImage = async () => {
  resetAll();
  await nextTick();
  setTimeout(() => {
    fileInput.value?.click();
  }, 0);
};

const resetAll = () => {
  originalImageUrl.value = "";
  previewImage.value = null;
  selectedFile.value = null;
  pipelineStatus.value = "idle";
  activeTab.value = "upload";
  musicXml.value = "";
  scoreModel.value = null;
  yoloBoxes.value = [];
  jianziSequence.value = [];
  llmResult.value = [];
  topologyJson.value = null;
  imageNaturalSize.value = { width: 0, height: 0 };
  imageRenderMeta.value = {
    canvasWidth: 0,
    canvasHeight: 0,
    scale: 1,
    offsetX: 0,
    offsetY: 0,
    drawWidth: 0,
    drawHeight: 0,
    viewX1: 0,
    viewY1: 0,
    viewWidth: 0,
    viewHeight: 0,
  };
  errorMessage.value = "";
  resetTopologyInteractionState();
};
</script>

<template>
  <div class="recognition-page">
    <!-- 页面标题 -->
    <header class="r-page-header">
      <div>
        <h1 class="r-page-title">Jianzipu Recognition Pipeline</h1>
        <p class="r-page-sub">
          Stage 1–4 · interactive inspection and correction
        </p>
      </div>
      <div class="r-header-actions">
        <button class="academic-btn" @click="reuploadImage">Re-upload</button>
        <button
          class="academic-btn academic-btn-primary"
          @click="loadSavedTestPictureResult"
        >
          Run Demo
        </button>
      </div>
    </header>

    <!-- Stepper -->
    <section
      v-show="pipelineStatus !== 'idle' && pipelineStatus !== 'uploading'"
      class="r-stepper-wrap"
    >
      <HorizontalStepper
        :pipelineStatus="pipelineStatus"
        :activeTab="activeTab"
        @update:activeTab="(v) => (activeTab = v)"
      />
    </section>

    <!-- 视图 0：上传 -->
    <div v-show="activeTab === 'upload'" class="r-upload-panel">
      <div class="r-upload-head">
        <div class="academic-label">Input</div>
        <button
          v-if="originalImageUrl || previewImage"
          class="academic-btn academic-btn-sm"
          @click="resetAll"
        >
          Reset
        </button>
      </div>

      <div
        v-if="!originalImageUrl && !previewImage"
        class="r-dropzone"
        @dragover="onDragOver"
        @drop="onDrop"
        @click="fileInput.click()"
      >
        <input
          type="file"
          ref="fileInput"
          class="hidden-input"
          accept="image/*"
          @change="onFileSelectChange"
        />
        <div class="r-dropzone-title">
          Drag a scanned jianzipu image here, or click to select
        </div>
        <div class="r-dropzone-hint">Supported formats: PNG, JPG, TIFF</div>
      </div>

      <div v-else-if="previewImage && !originalImageUrl" class="r-preview">
        <img :src="previewImage" class="r-preview-img" alt="Input preview" />
        <button
          class="academic-btn academic-btn-primary"
          @click="uploadAndProcess"
          :disabled="pipelineStatus !== 'idle' && pipelineStatus !== 'error'"
        >
          Start recognition
        </button>
      </div>
    </div>

    <!-- 视图 1：CV -->
    <div v-show="activeTab === 'cv'" class="r-cv">
      <div class="r-cv-grid">
        <section class="r-panel">
          <div class="academic-label">Original image</div>
          <div class="r-image-wrap">
            <img
              v-if="originalImageUrl"
              :src="BACKEND_BASE + originalImageUrl"
              class="r-image"
              alt="Original scan"
            />
          </div>
        </section>

        <section class="r-panel">
          <div class="r-panel-head">
            <div class="academic-label">
              Grouping overlay · {{ topologyOverlayBoxes.length }} groups
            </div>
            <button
              class="academic-btn academic-btn-primary academic-btn-sm"
              @click="rerunFromEditedTopology"
              :disabled="isReflowing || activeTopologyGroupCount === 0"
            >
              {{
                isReflowing ? "Processing…" : "Next: music-theoretic reasoning"
              }}
            </button>
          </div>

          <div class="r-counts">
            <span class="r-count"
              ><b>{{ activeTopologyGroupCount }}</b> active</span
            >
            <span class="r-count"
              ><b>{{ markerTopologyGroupCount }}</b> markers</span
            >
            <span class="r-count"
              ><b>{{ deletedTopologyGroupCount }}</b> deleted</span
            >
          </div>

          <div v-if="reflowStatusMessage" class="r-status">
            {{ reflowStatusMessage }}
          </div>

          <div ref="overlayViewport" class="r-canvas-viewport">
            <div class="r-canvas-stage" :style="topologyStageStyle">
              <canvas ref="imageCanvas" class="r-canvas"></canvas>
              <button
                v-for="item in topologyOverlayBoxes"
                :key="item.groupId"
                class="r-group-box"
                :class="{
                  'is-deleted': item.isDeleted,
                  'is-marker': item.isMarker && !item.isDeleted,
                }"
                :style="getTopologyBoxStyle(item.bbox)"
                @mouseenter="onGroupBoxMouseEnter(item.groupId, $event)"
                @mousemove="onGroupBoxMouseMove($event)"
                @mouseleave="onGroupBoxMouseLeave"
                @click.stop="openGroupEditor(item.groupId)"
              >
                <span class="r-group-label">{{ item.displayGroupLabel }}</span>
              </button>
            </div>
          </div>
        </section>
      </div>

      <teleport to="body">
        <div
          v-if="hoveredTopologyGroup"
          :style="hoverTooltipStyle"
          class="r-tooltip"
        >
          <div class="r-tooltip-head">
            <span>{{ hoveredTopologyGroup.displayGroupLabel }}</span>
            <span class="r-tooltip-tag">LLM fields</span>
          </div>
          <pre class="r-tooltip-body">{{ hoveredTopologyPromptPreview }}</pre>
        </div>
      </teleport>

      <section v-if="selectedGroupId" class="r-editor-panel">
        <div class="r-panel-head">
          <div>
            <span class="academic-label">Edit group</span>
            <span class="r-editor-id">{{
              selectedEditorDisplay?.displayGroupLabel || selectedGroupId
            }}</span>
            <span
              v-if="topologyJson?.[selectedGroupId]?.__deleted"
              class="r-deleted-flag"
              >deleted</span
            >
          </div>
          <button
            class="academic-btn academic-btn-sm"
            @click="closeGroupEditor"
          >
            Close
          </button>
        </div>

        <div class="r-editor-actions">
          <button
            class="academic-btn academic-btn-primary academic-btn-sm"
            @click="saveSelectedGroupJson"
          >
            Save
          </button>
          <button
            class="academic-btn academic-btn-sm"
            @click="restoreSelectedGroup"
          >
            Restore
          </button>
          <button
            class="academic-btn academic-btn-sm"
            :class="{
              'is-danger': !topologyJson?.[selectedGroupId]?.__deleted,
            }"
            @click="toggleGroupDeleted()"
          >
            {{
              topologyJson?.[selectedGroupId]?.__deleted
                ? "Unmark"
                : "Mark deleted"
            }}
          </button>
        </div>

        <div class="r-editor-grid">
          <div class="r-editor-fields">
            <label class="r-field">
              <span>Right Hand</span>
              <input v-model="groupEditorFields.right_fingering" type="text" />
            </label>
            <label class="r-field">
              <span>Left Hand</span>
              <input v-model="groupEditorFields.left_fingering" type="text" />
            </label>
            <label class="r-field">
              <span>Left Finger</span>
              <input v-model="groupEditorFields.left_finger" type="text" />
            </label>
            <label class="r-field">
              <span>Position (Hui)</span>
              <input v-model="groupEditorFields.hui" type="text" />
            </label>
            <label class="r-field">
              <span>String (Xian)</span>
              <input v-model="groupEditorFields.xian" type="text" />
            </label>
          </div>

          <div class="r-editor-crop">
            <div class="academic-label">Crop preview</div>
            <div class="r-crop-frame">
              <img
                v-if="
                  selectedGroupCropBbox &&
                  originalImageUrl &&
                  imageNaturalSize.width > 0
                "
                :src="BACKEND_BASE + originalImageUrl"
                class="r-crop-img"
                :style="buildCropImageStyle(selectedGroupCropBbox, 260, 130)"
                alt="Group crop"
              />
              <div v-else class="r-crop-empty">No bounding box</div>
            </div>
          </div>
        </div>

        <p v-if="groupEditorError" class="r-error-inline">
          {{ groupEditorError }}
        </p>
        <p v-else class="r-hint-inline">
          Edit the 5 fields above. Save, then click "Next: music-theoretic
          reasoning".
        </p>
      </section>
    </div>

    <!-- 视图 2：Topology -->
    <div v-show="activeTab === 'topology'" class="r-list-view">
      <div class="r-list-head">
        <h2 class="r-list-title">Topology inspection</h2>
        <div class="r-counts">
          <span class="r-count"
            ><b>{{ activeTopologyGroupCount }}</b> active</span
          >
          <span class="r-count"
            ><b>{{ markerTopologyGroupCount }}</b> markers</span
          >
          <span class="r-count"
            ><b>{{ deletedTopologyGroupCount }}</b> deleted</span
          >
        </div>
      </div>

      <div class="r-card-grid">
        <article
          v-for="item in topologyDisplayEntries"
          :key="item.groupId"
          class="r-topo-card"
          :class="{
            'is-deleted': item.isDeleted,
            'is-marker': item.isMarker && !item.isDeleted,
          }"
        >
          <header class="r-topo-head">
            <span class="r-topo-id">{{
              item.displayGroupLabel.toUpperCase()
            }}</span>
            <span class="r-topo-count"
              >{{ item.group.components?.length || 0 }} parts</span
            >
          </header>

          <div v-if="item.isDeleted" class="r-tag r-tag-danger">
            Marked deleted
          </div>
          <div v-else-if="item.isMarker" class="r-tag r-tag-warning">
            Section marker
          </div>

          <dl class="r-kv">
            <div class="r-kv-row">
              <dt>Right Hand</dt>
              <dd class="guqin-glyph">
                {{ item.group.right_fingering || "—" }}
              </dd>
            </div>
            <div class="r-kv-row">
              <dt>Left Hand</dt>
              <dd class="guqin-glyph">
                {{ item.group.left_fingering || "—" }}
              </dd>
            </div>
            <div class="r-kv-row">
              <dt>Left Finger</dt>
              <dd class="guqin-glyph">{{ item.group.left_finger || "—" }}</dd>
            </div>
            <div class="r-kv-row">
              <dt>Position (Hui)</dt>
              <dd class="guqin-glyph">{{ item.group.hui || "—" }}</dd>
            </div>
            <div class="r-kv-row">
              <dt>String (Xian)</dt>
              <dd class="guqin-glyph">{{ item.group.xian || "—" }}</dd>
            </div>
          </dl>
        </article>
      </div>
    </div>

    <!-- 视图 3：LLM -->
    <div v-show="activeTab === 'llm'" class="r-list-view">
      <div class="r-list-head">
        <h2 class="r-list-title">Music-theoretic inference</h2>
        <div class="r-list-head-right">
          <span class="r-count"
            ><b>{{ llmResult?.length || 0 }}</b> notes</span
          >
          <button
            class="academic-btn academic-btn-primary academic-btn-sm"
            @click="goNextFromLlmToRender"
            :disabled="isRenderingFromLlm || !llmResult?.length"
          >
            {{ isRenderingFromLlm ? "Rendering…" : "Next: render score" }}
          </button>
        </div>
      </div>

      <div v-if="llmStatusMessage" class="r-status">{{ llmStatusMessage }}</div>
      <div v-if="llmEditorError" class="r-error-inline">
        {{ llmEditorError }}
      </div>

      <div class="r-llm-grid">
        <article v-for="(note, idx) in llmResult" :key="idx" class="r-llm-card">
          <header class="r-llm-head">
            <span class="r-llm-idx">#{{ idx + 1 }}</span>
            <span class="r-llm-glyph guqin-glyph">
              {{ note.action || "" }}{{ note.string || ""
              }}{{ note.position || "" }}
            </span>
          </header>

          <div class="r-llm-fields">
            <label class="r-llm-field">
              <span>Pitch</span>
              <select
                v-model="note.pitch"
                @change="normalizeLlmField(idx, 'pitch')"
              >
                <option
                  v-for="p in ALLOWED_PITCH_VALUES"
                  :key="`p-${idx}-${p}`"
                  :value="p"
                >
                  {{ p }}
                </option>
              </select>
            </label>
            <label class="r-llm-field">
              <span>Octave</span>
              <select
                v-model="note.octave"
                @change="normalizeLlmField(idx, 'octave')"
              >
                <option
                  v-for="o in ALLOWED_OCTAVE_VALUES"
                  :key="`o-${idx}-${o}`"
                  :value="o"
                >
                  {{ o }}
                </option>
              </select>
            </label>
            <label class="r-llm-field">
              <span>Duration</span>
              <select
                v-model="note.duration"
                @change="normalizeLlmField(idx, 'duration')"
              >
                <option
                  v-for="d in ALLOWED_DURATION_VALUES"
                  :key="`d-${idx}-${d}`"
                  :value="d"
                >
                  1/{{ d }}
                </option>
              </select>
            </label>
          </div>
        </article>
      </div>
    </div>

    <!-- 视图 4：XML -->
    <div v-show="activeTab === 'xml'" class="r-render-view">
      <header class="r-render-head">
        <h2 class="r-list-title">Rendered score (MusicXML → web renderer)</h2>
        <button
          class="academic-btn academic-btn-primary academic-btn-sm"
          @click="exportMusicXml"
          :disabled="!hasMusicXmlForExport"
        >
          Export MusicXML
        </button>
      </header>

      <div class="r-render-body">
        <ScoreModelRenderer
          v-if="scoreModel && scoreModel.noteCount > 0"
          :score-data="scoreModel"
        />
        <div v-else class="r-render-empty">Waiting for XML generation…</div>
      </div>
    </div>

    <!-- 全局错误 -->
    <div v-if="errorMessage" class="r-error-banner">
      <span class="r-error-tag">Error</span>
      <span>{{ errorMessage }}</span>
    </div>
  </div>
</template>

<style scoped>
.recognition-page {
  background: var(--bg);
  padding-bottom: 32px;
}

/* 页面标题 */
.r-page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.r-page-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
  color: var(--text);
}
.r-page-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}
.r-header-actions {
  display: flex;
  gap: 8px;
}

/* Stepper */
.r-stepper-wrap {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg-subtle);
  margin-bottom: 20px;
  overflow: hidden;
}

/* Upload */
.r-upload-panel {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 20px;
  max-width: 640px;
  margin: 32px auto 0;
}
.r-upload-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}
.r-dropzone {
  border: 1px dashed var(--border-strong);
  border-radius: var(--r-md);
  padding: 48px 24px;
  text-align: center;
  cursor: pointer;
  background: var(--bg-subtle);
  transition:
    border-color 0.12s,
    background-color 0.12s;
}
.r-dropzone:hover {
  border-color: var(--accent);
  background: var(--bg);
}
.r-dropzone-title {
  font-size: 14px;
  color: var(--text);
  margin-bottom: 6px;
}
.r-dropzone-hint {
  font-size: 12px;
  color: var(--text-faint);
}
.hidden-input {
  display: none;
}

.r-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
}
.r-preview-img {
  max-height: 320px;
  max-width: 100%;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg-subtle);
}

/* CV 双栏 */
.r-cv-grid {
  display: grid;
  grid-template-columns: 2fr 3fr;
  gap: 12px;
}
@media (max-width: 1024px) {
  .r-cv-grid {
    grid-template-columns: 1fr;
  }
}

.r-panel {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 12px;
  background: var(--bg);
  display: flex;
  flex-direction: column;
  min-height: 0;
}
.r-panel-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.r-image-wrap {
  flex: 1;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 320px;
  overflow: hidden;
}
.r-image {
  max-width: 100%;
  max-height: 60vh;
  object-fit: contain;
}

.r-counts {
  display: flex;
  gap: 12px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}
.r-count {
  font-size: 12px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.r-count b {
  color: var(--text);
  font-weight: 600;
}

.r-status {
  font-size: 12px;
  color: var(--text-muted);
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 6px 10px;
  margin-bottom: 8px;
  font-family: var(--font-mono);
}

.r-canvas-viewport {
  position: relative;
  flex: 1;
  min-height: 320px;
  overflow: auto;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.r-canvas-stage {
  position: relative;
  margin: 0 auto;
}
.r-canvas {
  display: block;
}

.r-group-box {
  position: absolute;
  border: 1.5px solid var(--accent);
  background: rgba(31, 58, 95, 0.06);
  border-radius: 2px;
  cursor: pointer;
  padding: 0;
  transition: background-color 0.12s;
}
.r-group-box:hover {
  background: rgba(31, 58, 95, 0.14);
}
.r-group-box.is-deleted {
  border-color: var(--danger);
  background: rgba(138, 47, 47, 0.06);
}
.r-group-box.is-marker {
  border-color: var(--warning);
  background: rgba(138, 106, 47, 0.06);
}
.r-group-label {
  position: absolute;
  top: -17px;
  left: 0;
  font-size: 10px;
  font-family: var(--font-mono);
  background: var(--accent);
  color: #fff;
  padding: 1px 5px;
  border-radius: 2px;
  white-space: nowrap;
}
.r-group-box.is-deleted .r-group-label {
  background: var(--danger);
}
.r-group-box.is-marker .r-group-label {
  background: var(--warning);
}

/* Tooltip */
.r-tooltip {
  z-index: 9999;
  max-height: 52vh;
  overflow: auto;
  border: 1px solid var(--border-strong);
  border-radius: var(--r-md);
  background: var(--bg);
  padding: 10px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
  pointer-events: none;
}
.r-tooltip-head {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  font-family: var(--font-mono);
  color: var(--text-muted);
  margin-bottom: 6px;
  font-weight: 600;
}
.r-tooltip-tag {
  color: var(--accent);
}
.r-tooltip-body {
  margin: 0;
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 1.5;
  color: var(--text);
  white-space: pre-wrap;
  word-break: break-word;
}

/* Editor panel */
.r-editor-panel {
  margin-top: 12px;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 14px;
  background: var(--bg);
}
.r-editor-id {
  font-family: var(--font-mono);
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  margin-left: 8px;
}
.r-deleted-flag {
  margin-left: 8px;
  font-size: 11px;
  color: var(--danger);
  border: 1px solid var(--danger);
  padding: 1px 6px;
  border-radius: 2px;
}
.r-editor-actions {
  display: flex;
  gap: 8px;
  margin: 10px 0 12px;
  flex-wrap: wrap;
}
.r-editor-actions .is-danger {
  color: var(--danger);
  border-color: var(--danger);
}

.r-editor-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
@media (max-width: 720px) {
  .r-editor-grid {
    grid-template-columns: 1fr;
  }
}

.r-editor-fields {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.r-field {
  display: grid;
  grid-template-columns: 100px 1fr;
  align-items: center;
  gap: 8px;
}
.r-field span {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.r-field input {
  width: 100%;
  padding: 5px 8px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  font-family: var(--font-ui);
  font-size: 13px;
  color: var(--text);
  background: var(--bg);
  outline: none;
}
.r-field input:focus {
  border-color: var(--accent);
}

.r-editor-crop {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.r-crop-frame {
  position: relative;
  width: 260px;
  height: 130px;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.r-crop-img {
  position: absolute;
  max-width: none;
  pointer-events: none;
  user-select: none;
}
.r-crop-empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-faint);
  font-size: 11px;
  font-family: var(--font-mono);
}

.r-error-inline {
  margin-top: 10px;
  font-size: 12px;
  color: var(--danger);
  background: var(--danger-soft);
  border: 1px solid var(--danger);
  border-radius: var(--r-sm);
  padding: 6px 10px;
}
.r-hint-inline {
  margin-top: 10px;
  font-size: 12px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

/* Topology / LLM 列表视图 */
.r-list-view {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  padding: 14px;
}
.r-list-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}
.r-list-title {
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 600;
  margin: 0;
  color: var(--text);
}
.r-list-head-right {
  display: flex;
  gap: 12px;
  align-items: center;
}

.r-card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 10px;
}
.r-topo-card {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 10px 12px;
  background: var(--bg);
}
.r-topo-card.is-deleted {
  border-color: var(--danger);
  background: var(--danger-soft);
}
.r-topo-card.is-marker {
  border-color: var(--warning);
  background: var(--warning-soft);
}
.r-topo-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
}
.r-topo-id {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
}
.r-topo-count {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.r-tag {
  display: inline-block;
  font-size: 10px;
  font-family: var(--font-mono);
  padding: 1px 6px;
  border-radius: 2px;
  margin-bottom: 8px;
}
.r-tag-danger {
  color: var(--danger);
  border: 1px solid var(--danger);
}
.r-tag-warning {
  color: var(--warning);
  border: 1px solid var(--warning);
}

.r-kv {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.r-kv-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 12px;
}
.r-kv-row dt {
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
.r-kv-row dd {
  margin: 0;
  font-size: 14px;
  color: var(--text);
}

/* LLM cards */
.r-llm-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 10px;
}
.r-llm-card {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 10px;
  background: var(--bg);
}
.r-llm-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
}
.r-llm-idx {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--accent);
  font-weight: 600;
}
.r-llm-glyph {
  font-size: 22px;
  line-height: 1;
  writing-mode: vertical-rl;
  letter-spacing: 1px;
}
.r-llm-fields {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.r-llm-field {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}
.r-llm-field span {
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 11px;
}
.r-llm-field select {
  padding: 3px 6px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  font-family: var(--font-ui);
  font-size: 12px;
  color: var(--text);
  background: var(--bg);
  outline: none;
}
.r-llm-field select:focus {
  border-color: var(--accent);
}

/* Render view */
.r-render-view {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  overflow: hidden;
}
.r-render-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-subtle);
  flex-wrap: wrap;
}
.r-render-body {
  min-height: 480px;
  padding: 16px;
  display: flex;
  align-items: flex-start;
  justify-content: center;
}
.r-render-empty {
  align-self: center;
  color: var(--text-faint);
  font-family: var(--font-mono);
  font-size: 13px;
}

/* 全局错误 */
.r-error-banner {
  position: fixed;
  bottom: 20px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 100;
  display: flex;
  align-items: center;
  gap: 10px;
  background: var(--danger-soft);
  border: 1px solid var(--danger);
  border-radius: var(--r-md);
  padding: 10px 16px;
  font-size: 13px;
  color: var(--danger);
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.1);
}
.r-error-tag {
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 700;
  padding: 1px 6px;
  background: var(--danger);
  color: #fff;
  border-radius: 2px;
}
</style>
