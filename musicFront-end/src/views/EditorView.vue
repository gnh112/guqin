<script setup>
import { ref, computed, watch, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ElMessage } from "element-plus";
import {
  SAMPLE_JIANZI_DATA,
  STANDARD_TUNING,
  TUNINGS as LOCAL_TUNINGS,
  RIGHT_HAND_TECHNIQUES,
  LEFT_HAND_TECHNIQUES,
  calculatePitch,
  midiToNoteName,
  midiToSolfege,
} from "@/data/jianzipu.js";
import { fetchTunings } from "@/api/tuning.js";

const route = useRoute();

const TUNINGS = ref([...LOCAL_TUNINGS]);
const currentTuning = ref(STANDARD_TUNING);
const scoreData = ref(JSON.parse(JSON.stringify(SAMPLE_JIANZI_DATA)));

onMounted(async () => {
  if (route.query.from === "recognition") {
    try {
      const raw = sessionStorage.getItem("recognitionData");
      if (raw) {
        const parsed = JSON.parse(raw);
        if (Array.isArray(parsed) && parsed.length > 0) {
          scoreData.value = parsed.map((item) => ({
            ...item,
            duration: item.duration || 1.0,
          }));
          sessionStorage.removeItem("recognitionData");
        }
      }
    } catch (e) {
      console.error("加载识别数据失败:", e);
    }
  }

  try {
    const res = await fetchTunings();
    if (res.code === 200 && res.data && res.data.length > 0) {
      TUNINGS.value = res.data.map((t) => ({
        name: t.name,
        alias: t.alias || "",
        description: t.description || "",
        strings: (t.strings || []).map((s) => ({
          number: s.stringNumber,
          openPitch: s.openPitch,
          solfege: s.solfege,
          noteName: s.noteName,
        })),
      }));
      currentTuning.value = TUNINGS.value[0];
    }
  } catch (e) {
    console.error("加载定弦失败，使用本地数据:", e);
  }
});

const selectedIndex = ref(-1);
const outputFormat = ref("jianpu");
const showStructureTree = ref(true);
const editingCell = ref(-1);
const tempEditValue = ref("");
const beatsPerMeasure = ref(4);
const tempo = ref(60);
const defaultDuration = ref(1.0);
const exportFormat = ref("txt");

const jianpuNotes = computed(() => {
  return scoreData.value.map((item) => {
    const midi = item.pitch.midi;
    const solfege = item.pitch.solfege;
    const octave = Math.floor(midi / 12) - 1;
    const baseOctave = 4;
    const octaveDiff = octave - baseOctave;

    return {
      id: item.id,
      solfege,
      noteName: item.pitch.noteName,
      midi,
      octaveDots: octaveDiff,
      char: item.char,
      type: item.components.type,
      confidence: item.confidence,
    };
  });
});

const staffNotes = computed(() => {
  const notePositions = { C: 0, D: 1, E: 2, F: 3, G: 4, A: 5, B: 6 };
  let xAccum = 0;
  return scoreData.value.map((item) => {
    const midi = item.pitch.midi;
    const noteName = midiToNoteName(midi);
    const match = noteName.match(/^([A-G])(#?)(\d)$/);
    const duration = item.duration || 1.0;
    const x = xAccum;
    xAccum += duration * 50;
    if (!match)
      return { x, y: 50, hasSharp: false, midi, duration, id: item.id };
    const [, note, sharp, octStr] = match;
    const oct = parseInt(octStr);
    const pos = notePositions[note] + (oct - 4) * 7;
    const y = 85 - pos * 5;
    return {
      x,
      y,
      hasSharp: sharp === "#",
      noteName: note + oct,
      midi,
      duration,
      id: item.id,
    };
  });
});

const staffTotalWidth = computed(() => {
  if (staffNotes.value.length === 0) return 600;
  const last = staffNotes.value[staffNotes.value.length - 1];
  return Math.max(600, last.x + (last.duration || 1) * 50 + 100);
});

function selectNote(index) {
  selectedIndex.value = index;
}

function startInlineEdit(index) {
  editingCell.value = index;
  tempEditValue.value = scoreData.value[index].char;
}

function finishInlineEdit(index) {
  if (editingCell.value === index) {
    scoreData.value[index].char = tempEditValue.value;
    editingCell.value = -1;
  }
}

function deleteNote(index) {
  scoreData.value.splice(index, 1);
  if (selectedIndex.value >= scoreData.value.length) {
    selectedIndex.value = scoreData.value.length - 1;
  }
}

function addNote() {
  const newNote = {
    id: Date.now(),
    char: "散勾一",
    components: {
      rightHand: "勾",
      string: 1,
      leftHand: null,
      hui: null,
      fen: null,
      type: "open",
    },
    pitch: { solfege: "5", noteName: "C3", midi: 48 },
    confidence: 1.0,
    duration: defaultDuration.value,
  };
  scoreData.value.push(newNote);
  selectedIndex.value = scoreData.value.length - 1;
}

function changeTuning(tuningName) {
  const tuning = TUNINGS.value.find((t) => t.name === tuningName);
  if (tuning) {
    currentTuning.value = tuning;
    recalculateAllPitches();
  }
}

function recalculateAllPitches() {
  scoreData.value.forEach((item) => {
    const result = calculatePitch(
      item.components.string,
      item.components.hui,
      item.components.type,
      currentTuning.value,
    );
    if (result) {
      item.pitch = result;
    }
  });
}

function midiToPitchInfo(midi) {
  const noteNames = [
    "C",
    "C",
    "D",
    "D",
    "E",
    "F",
    "F",
    "G",
    "G",
    "A",
    "A",
    "B",
  ];
  const alters = [0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0];
  const index = midi % 12;
  const octave = Math.floor(midi / 12) - 1;
  return {
    step: noteNames[index],
    alter: alters[index],
    octave: octave,
  };
}

function durationToMusicXML(dur) {
  const divisions = 4;
  if (dur >= 4) return { type: "whole", duration: divisions * 4 };
  if (dur >= 2) return { type: "half", duration: divisions * 2 };
  if (dur >= 1) return { type: "quarter", duration: divisions };
  if (dur >= 0.5) return { type: "eighth", duration: divisions / 2 };
  return { type: "16th", duration: divisions / 4 };
}

function generateMusicXML() {
  const divisions = 4;
  const keyFifths = 0;
  let measures = [];
  let currentMeasureNotes = [];
  let beatCount = 0;

  scoreData.value.forEach((item) => {
    const dur = item.duration || 1.0;
    const pitchInfo = midiToPitchInfo(item.pitch.midi);
    const durationInfo = durationToMusicXML(dur);

    let pitchXML = `
          <pitch>
            <step>${pitchInfo.step}</step>${pitchInfo.alter ? `\n            <alter>${pitchInfo.alter}</alter>` : ""}
            <octave>${pitchInfo.octave}</octave>
          </pitch>`;

    currentMeasureNotes.push(
      `        <note>${pitchXML}
          <duration>${durationInfo.duration}</duration>
          <type>${durationInfo.type}</type>
        </note>`,
    );

    beatCount += dur;
    if (beatCount >= beatsPerMeasure.value) {
      measures.push(currentMeasureNotes);
      currentMeasureNotes = [];
      beatCount = 0;
    }
  });

  if (currentMeasureNotes.length > 0) {
    measures.push(currentMeasureNotes);
  }

  const measuresXML = measures
    .map((notes, idx) => {
      let attrXML = "";
      if (idx === 0) {
        attrXML = `
      <attributes>
        <divisions>${divisions}</divisions>
        <key>
          <fifths>${keyFifths}</fifths>
        </key>
        <time>
          <beats>${beatsPerMeasure.value}</beats>
          <beat-type>4</beat-type>
        </time>
        <clef>
          <sign>G</sign>
          <line>2</line>
        </clef>
      </attributes>
      <direction placement="above">
        <direction-type>
          <metronome>
            <beat-unit>quarter</beat-unit>
            <per-minute>${tempo.value}</per-minute>
          </metronome>
        </direction-type>
      </direction>`;
      }
      return `    <measure number="${idx + 1}">${attrXML}
${notes.join("\n")}
    </measure>`;
    })
    .join("\n");

  return `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"
  "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="3.1">
  <work>
    <work-title>古琴曲 - ${currentTuning.value.name}</work-title>
  </work>
  <identification>
    <encoding>
      <software>GuqinTab Editor</software>
      <encoding-date>${new Date().toISOString().split("T")[0]}</encoding-date>
    </encoding>
  </identification>
  <part-list>
    <score-part id="P1">
      <part-name>古琴</part-name>
      <score-instrument id="P1-I1">
        <instrument-name>Guqin</instrument-name>
      </score-instrument>
    </score-part>
  </part-list>
  <part id="P1">
${measuresXML}
  </part>
</score-partwise>`;
}

function exportScore() {
  let content = "";
  let filename = "";
  let mimeType = "";

  if (exportFormat.value === "musicxml") {
    content = generateMusicXML();
    filename = "guqin_score.musicxml";
    mimeType = "application/vnd.recordare.musicxml+xml";
  } else if (exportFormat.value === "json") {
    const exportData = {
      tuning: currentTuning.value.name,
      beatsPerMeasure: beatsPerMeasure.value,
      tempo: tempo.value,
      notes: scoreData.value,
    };
    content = JSON.stringify(exportData, null, 2);
    filename = "guqin_score.json";
    mimeType = "application/json";
  } else {
    const lines = scoreData.value.map((n) => {
      if (outputFormat.value === "jianpu") {
        return n.pitch.solfege;
      }
      return n.pitch.noteName;
    });
    content =
      outputFormat.value === "jianpu"
        ? `1=${currentTuning.value.strings[2].noteName} ${beatsPerMeasure.value}/4 ♩=${tempo.value}\n${lines.join(" ")}`
        : lines.join(" ");
    filename = "guqin_score.txt";
    mimeType = "text/plain";
  }

  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
  ElMessage.success(`乐谱已导出为 ${exportFormat.value.toUpperCase()} 格式`);
}

function printScore() {
  const printWindow = window.open("", "_blank", "width=800,height=600");
  if (!printWindow) {
    ElMessage.error("无法打开打印窗口，请允许弹出窗口");
    return;
  }

  const lines = scoreData.value.map((n) => n.pitch.solfege);
  const jianpuText = `1=${currentTuning.value.strings[2].noteName}  ${beatsPerMeasure.value}/4  ♩=${tempo.value}`;

  const measures = [];
  for (let i = 0; i < lines.length; i += beatsPerMeasure.value) {
    measures.push(lines.slice(i, i + beatsPerMeasure.value).join("  "));
  }

  const jianziChars = scoreData.value.map((n) => n.char);
  const jianziMeasures = [];
  for (let i = 0; i < jianziChars.length; i += beatsPerMeasure.value) {
    jianziMeasures.push(
      jianziChars.slice(i, i + beatsPerMeasure.value).join("  "),
    );
  }

  printWindow.document.write(`<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <title>GuqinTab — Print</title>
  <style>
    body {
      font-family: 'Kaiti SC', 'STKaiti', 'KaiTi', 'Songti SC', serif;
      padding: 40px;
      color: #18181b;
    }
    h1 { text-align: center; font-size: 22px; margin-bottom: 8px; font-weight: 600; }
    .meta { text-align: center; color: #52525b; font-size: 13px; margin-bottom: 24px; font-family: monospace; }
    .section-title { font-size: 14px; font-weight: 600; margin: 20px 0 10px; border-bottom: 1px solid #e4e4e7; padding-bottom: 4px; }
    .jianpu-header { font-size: 13px; color: #52525b; margin-bottom: 12px; font-family: monospace; }
    .measure-line { font-size: 20px; letter-spacing: 6px; line-height: 2; font-family: 'Songti SC', serif; }
    .jianzi-line { font-size: 17px; letter-spacing: 6px; line-height: 2; }
    .tuning-info { font-size: 12px; color: #71717a; margin-top: 30px; text-align: center; font-family: monospace; }
    @media print { body { padding: 20px; } }
  </style>
</head>
<body>
  <h1>Guqin Score</h1>
  <div class="meta">Tuning: ${currentTuning.value.name} | Open strings: ${currentTuning.value.strings.map((s) => s.solfege).join("-")}</div>

  <div class="section-title">Jianpu</div>
  <div class="jianpu-header">${jianpuText}</div>
  ${measures.map((m) => `<div class="measure-line">${m}  |</div>`).join("\n  ")}

  <div class="section-title">Jianzipu</div>
  ${jianziMeasures.map((m) => `<div class="jianzi-line">${m}  |</div>`).join("\n  ")}

  <div class="tuning-info">
    Note names: ${currentTuning.value.strings.map((s) => s.noteName).join("-")} | Total ${scoreData.value.length} notes
  </div>
</body>
</html>`);
  printWindow.document.close();
  printWindow.focus();
  setTimeout(() => {
    printWindow.print();
  }, 300);
}

async function shareScore() {
  const lines = scoreData.value.map((n) => n.pitch.solfege);
  const jianpuText = `1=${currentTuning.value.strings[2].noteName} ${beatsPerMeasure.value}/4 ♩=${tempo.value}\n${lines.join(" ")}`;
  const jianziText = scoreData.value.map((n) => n.char).join(" ");

  const shareText =
    `【GuqinTab — ${currentTuning.value.name}】\n\n` +
    `Tuning: ${currentTuning.value.name}\n` +
    `Open strings: ${currentTuning.value.strings.map((s) => s.solfege).join("-")}\n\n` +
    `Jianpu:\n${jianpuText}\n\n` +
    `Jianzipu:\n${jianziText}`;

  try {
    await navigator.clipboard.writeText(shareText);
    ElMessage.success("乐谱内容已复制到剪贴板");
  } catch (e) {
    const textarea = document.createElement("textarea");
    textarea.value = shareText;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    document.execCommand("copy");
    document.body.removeChild(textarea);
    ElMessage.success("乐谱内容已复制到剪贴板");
  }
}

const selectedNoteDetail = computed(() => {
  if (selectedIndex.value < 0 || selectedIndex.value >= scoreData.value.length)
    return null;
  return scoreData.value[selectedIndex.value];
});
</script>

<template>
  <div class="editor-page">
    <!-- 页面标题 -->
    <header class="e-page-header">
      <div>
        <h1 class="e-page-title">Editor & Transcription</h1>
        <p class="e-page-sub">
          Tri-view synchronized editing of jianzipu, structure, and staff
          notation
        </p>
      </div>
    </header>

    <!-- 工具条 -->
    <section class="e-toolbar">
      <div class="e-toolbar-group">
        <span class="academic-label">Score</span>
        <el-select
          v-model="currentTuning.name"
          size="small"
          style="width: 140px"
          @change="changeTuning"
        >
          <el-option
            v-for="t in TUNINGS"
            :key="t.name"
            :label="t.name"
            :value="t.name"
          >
            <span>{{ t.name }}</span>
            <span class="e-opt-sub">{{ t.alias }}</span>
          </el-option>
        </el-select>

        <el-radio-group v-model="outputFormat" size="small">
          <el-radio-button value="jianpu">Jianpu</el-radio-button>
          <el-radio-button value="staff">Staff</el-radio-button>
        </el-radio-group>

        <label class="e-inline">
          <span class="e-inline-label">Time</span>
          <el-input-number
            v-model="beatsPerMeasure"
            :min="2"
            :max="8"
            size="small"
            style="width: 72px"
            controls-position="right"
          />
          <span class="e-inline-suffix">/ 4</span>
        </label>

        <label class="e-inline">
          <span class="e-inline-label">♩ =</span>
          <el-input-number
            v-model="tempo"
            :min="30"
            :max="200"
            :step="5"
            size="small"
            style="width: 80px"
            controls-position="right"
          />
        </label>
      </div>

      <div class="e-toolbar-divider" />

      <div class="e-toolbar-group">
        <span class="academic-label">Edit</span>
        <el-select
          v-model="defaultDuration"
          size="small"
          style="width: 96px"
          placeholder="Duration"
        >
          <el-option label="Whole (1)" :value="4" />
          <el-option label="Half (1/2)" :value="2" />
          <el-option label="Quarter (1/4)" :value="1" />
          <el-option label="Eighth (1/8)" :value="0.5" />
          <el-option label="16th (1/16)" :value="0.25" />
        </el-select>
        <button class="academic-btn academic-btn-sm" @click="addNote">
          + Note
        </button>
      </div>

      <div class="e-toolbar-divider" />

      <div class="e-toolbar-group">
        <span class="academic-label">Export</span>
        <el-select v-model="exportFormat" size="small" style="width: 110px">
          <el-option label="Text (TXT)" value="txt" />
          <el-option label="MusicXML" value="musicxml" />
          <el-option label="JSON" value="json" />
        </el-select>
        <button
          class="academic-btn academic-btn-primary academic-btn-sm"
          @click="exportScore"
        >
          Export
        </button>
        <button class="academic-btn academic-btn-sm" @click="printScore">
          Print
        </button>
        <button class="academic-btn academic-btn-sm" @click="shareScore">
          Copy
        </button>
      </div>
    </section>

    <!-- 三面板 -->
    <section class="e-grid">
      <!-- Panel 1: Jianzipu -->
      <article class="e-panel">
        <header class="e-panel-head">
          <span class="academic-label">Jianzipu</span>
          <span class="e-panel-meta">{{ scoreData.length }} glyphs</span>
        </header>

        <div class="e-jz-grid">
          <div
            v-for="(item, i) in scoreData"
            :key="item.id"
            class="e-jz-cell"
            :class="{
              'is-selected': selectedIndex === i,
              'is-low-confidence': item.confidence < 0.7,
            }"
            @click="selectNote(i)"
            @dblclick="startInlineEdit(i)"
          >
            <div v-if="editingCell !== i" class="e-jz-glyph guqin-glyph">
              {{ item.char }}
            </div>
            <el-input
              v-else
              v-model="tempEditValue"
              size="small"
              @blur="finishInlineEdit(i)"
              @keyup.enter="finishInlineEdit(i)"
              autofocus
              class="guqin-glyph"
            />
            <div class="e-jz-solfege">{{ item.pitch.solfege }}</div>
            <button
              v-if="selectedIndex === i"
              class="e-jz-delete"
              @click.stop="deleteNote(i)"
              aria-label="Delete note"
            >
              ×
            </button>
          </div>
        </div>
      </article>

      <!-- Panel 2: Structure -->
      <article class="e-panel">
        <header class="e-panel-head">
          <span class="academic-label">Structure</span>
        </header>

        <div v-if="selectedNoteDetail" class="e-struct">
          <div class="e-struct-glyph guqin-glyph">
            {{ selectedNoteDetail.char }}
          </div>

          <dl class="e-struct-list">
            <div class="e-struct-row">
              <dt>Right hand</dt>
              <dd>
                {{ selectedNoteDetail.components.rightHand }}
                <span class="e-struct-sub">{{
                  RIGHT_HAND_TECHNIQUES[selectedNoteDetail.components.rightHand]
                    ?.description || ""
                }}</span>
              </dd>
            </div>
            <div class="e-struct-row">
              <dt>String</dt>
              <dd>#{{ selectedNoteDetail.components.string }}</dd>
            </div>
            <div
              v-if="selectedNoteDetail.components.leftHand"
              class="e-struct-row"
            >
              <dt>Left hand</dt>
              <dd>
                {{ selectedNoteDetail.components.leftHand }}
                <span class="e-struct-sub">{{
                  LEFT_HAND_TECHNIQUES[selectedNoteDetail.components.leftHand]
                    ?.description || ""
                }}</span>
              </dd>
            </div>
            <div v-if="selectedNoteDetail.components.hui" class="e-struct-row">
              <dt>Hui</dt>
              <dd>#{{ selectedNoteDetail.components.hui }}</dd>
            </div>
            <div class="e-struct-row">
              <dt>Type</dt>
              <dd>
                <el-tag
                  size="small"
                  :type="
                    selectedNoteDetail.components.type === 'harmonic'
                      ? 'success'
                      : selectedNoteDetail.components.type === 'pressed'
                        ? 'warning'
                        : 'info'
                  "
                >
                  {{
                    selectedNoteDetail.components.type === "open"
                      ? "Open"
                      : selectedNoteDetail.components.type === "harmonic"
                        ? "Harmonic"
                        : "Pressed"
                  }}
                </el-tag>
              </dd>
            </div>
            <div class="e-struct-row">
              <dt>Pitch</dt>
              <dd>
                {{ selectedNoteDetail.pitch.noteName }}
                <span class="e-struct-sub"
                  >solfege {{ selectedNoteDetail.pitch.solfege }} · MIDI
                  {{ selectedNoteDetail.pitch.midi }}</span
                >
              </dd>
            </div>
          </dl>
        </div>

        <div v-else class="e-empty">
          Select a glyph to inspect its decomposition.
        </div>
      </article>

      <!-- Panel 3: Jianpu / Staff -->
      <article class="e-panel e-panel-wide">
        <header class="e-panel-head">
          <span class="academic-label">{{
            outputFormat === "jianpu" ? "Jianpu" : "Staff"
          }}</span>
          <span class="e-panel-meta"
            >1={{ currentTuning.strings[2].noteName }} · {{ beatsPerMeasure }}/4
            · ♩={{ tempo }}</span
          >
        </header>

        <!-- Jianpu -->
        <div v-if="outputFormat === 'jianpu'" class="e-jianpu-wrap">
          <div class="e-jianpu-row">
            <div
              v-for="(note, i) in jianpuNotes"
              :key="note.id"
              class="e-jianpu-cell"
              :class="{ 'is-selected': selectedIndex === i }"
              @click="selectNote(i)"
            >
              <div v-if="note.octaveDots > 0" class="e-octave e-octave-top">
                <span
                  v-for="d in note.octaveDots"
                  :key="d"
                  class="e-octave-dot"
                />
              </div>
              <div
                class="e-jianpu-num"
                :class="
                  note.type === 'harmonic'
                    ? 'is-harmonic'
                    : note.type === 'pressed'
                      ? 'is-pressed'
                      : ''
                "
              >
                {{ note.solfege }}
              </div>
              <div v-if="note.octaveDots < 0" class="e-octave e-octave-bottom">
                <span
                  v-for="d in Math.abs(note.octaveDots)"
                  :key="d"
                  class="e-octave-dot"
                />
              </div>
              <div
                v-if="
                  (i + 1) % beatsPerMeasure === 0 && i < jianpuNotes.length - 1
                "
                class="e-barline"
              />
            </div>
          </div>

          <div class="e-jianpu-caption">
            <div
              v-for="(note, i) in jianpuNotes"
              :key="'jz-' + note.id"
              class="e-jianpu-caption-cell guqin-glyph"
            >
              {{ note.char }}
            </div>
          </div>
        </div>

        <!-- Staff -->
        <div v-else class="e-staff-wrap">
          <svg
            :width="staffTotalWidth"
            height="180"
            class="e-staff-svg"
            role="img"
            aria-label="Staff notation"
          >
            <title>Staff notation of detected guqin notes</title>
            <text
              x="15"
              y="68"
              font-size="36"
              fill="#18181b"
              font-family="serif"
            >
              𝄞
            </text>

            <line
              v-for="l in 5"
              :key="l"
              :x1="50"
              :y1="40 + (l - 1) * 10"
              :x2="staffTotalWidth - 20"
              :y2="40 + (l - 1) * 10"
              stroke="#a1a1aa"
              stroke-width="0.8"
            />

            <g
              v-for="(note, i) in staffNotes"
              :key="note.id"
              :transform="`translate(${80 + note.x}, 0)`"
              @click="selectNote(i)"
              class="e-staff-note"
            >
              <line
                v-if="note.y >= 90"
                x1="-8"
                :y1="90"
                x2="18"
                :y2="90"
                stroke="#a1a1aa"
                stroke-width="0.8"
              />
              <line
                v-if="note.y >= 100"
                x1="-8"
                :y1="100"
                x2="18"
                :y2="100"
                stroke="#a1a1aa"
                stroke-width="0.8"
              />
              <line
                v-if="note.y <= 30"
                x1="-8"
                :y1="30"
                x2="18"
                :y2="30"
                stroke="#a1a1aa"
                stroke-width="0.8"
              />

              <text
                v-if="note.hasSharp"
                :x="-12"
                :y="note.y + 4"
                font-size="12"
                fill="#18181b"
              >
                ♯
              </text>

              <ellipse
                v-if="note.duration >= 4"
                cx="5"
                :cy="note.y"
                rx="7"
                ry="5"
                fill="none"
                :stroke="selectedIndex === i ? '#1f3a5f' : '#18181b'"
                stroke-width="1.8"
                transform="rotate(-15, 5, 0)"
              />
              <ellipse
                v-else-if="note.duration >= 2"
                cx="5"
                :cy="note.y"
                rx="6"
                ry="4.5"
                fill="none"
                :stroke="selectedIndex === i ? '#1f3a5f' : '#18181b'"
                stroke-width="1.8"
                transform="rotate(-15, 5, 0)"
              />
              <ellipse
                v-else
                cx="5"
                :cy="note.y"
                rx="6"
                ry="4.5"
                :fill="selectedIndex === i ? '#1f3a5f' : '#18181b'"
                transform="rotate(-15, 5, 0)"
              />

              <template v-if="note.duration < 4">
                <line
                  v-if="note.y >= 60"
                  x1="11"
                  :y1="note.y"
                  x2="11"
                  :y2="note.y - 30"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
                <line
                  v-else
                  x1="-1"
                  :y1="note.y"
                  x2="-1"
                  :y2="note.y + 30"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
              </template>

              <template v-if="note.duration <= 0.5 && note.duration > 0.25">
                <path
                  v-if="note.y >= 60"
                  :d="`M 11 ${note.y - 30} Q 22 ${note.y - 22} 15 ${note.y - 14}`"
                  fill="none"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
                <path
                  v-else
                  :d="`M -1 ${note.y + 30} Q -12 ${note.y + 22} -5 ${note.y + 14}`"
                  fill="none"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
              </template>

              <template v-if="note.duration <= 0.25">
                <path
                  v-if="note.y >= 60"
                  :d="`M 11 ${note.y - 30} Q 22 ${note.y - 22} 15 ${note.y - 14}`"
                  fill="none"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
                <path
                  v-if="note.y >= 60"
                  :d="`M 11 ${note.y - 24} Q 22 ${note.y - 16} 15 ${note.y - 8}`"
                  fill="none"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
                <path
                  v-if="note.y < 60"
                  :d="`M -1 ${note.y + 30} Q -12 ${note.y + 22} -5 ${note.y + 14}`"
                  fill="none"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
                <path
                  v-if="note.y < 60"
                  :d="`M -1 ${note.y + 24} Q -12 ${note.y + 16} -5 ${note.y + 8}`"
                  fill="none"
                  stroke="#18181b"
                  stroke-width="1.2"
                />
              </template>

              <circle
                v-if="
                  note.duration === 1.5 ||
                  note.duration === 0.75 ||
                  note.duration === 3.0
                "
                cx="14"
                :cy="note.y"
                r="1.5"
                fill="#18181b"
              />

              <text
                x="5"
                y="115"
                text-anchor="middle"
                font-size="9"
                fill="#52525b"
              >
                {{ scoreData[i]?.pitch.solfege }}
              </text>
            </g>

            <template v-for="(note, i) in staffNotes" :key="'bar-' + i">
              <line
                v-if="
                  (i + 1) % beatsPerMeasure === 0 && i < staffNotes.length - 1
                "
                :x1="80 + note.x + (note.duration || 1) * 50 - 10"
                y1="40"
                :x2="80 + note.x + (note.duration || 1) * 50 - 10"
                y2="80"
                stroke="#52525b"
                stroke-width="1"
              />
            </template>
          </svg>
        </div>
      </article>
    </section>

    <!-- 底部信息栏 -->
    <footer class="e-footer">
      <div class="e-footer-row">
        <span
          ><span class="academic-label">Tuning</span>
          {{ currentTuning.name }}</span
        >
        <span
          ><span class="academic-label">Open</span>
          {{ currentTuning.strings.map((s) => s.solfege).join("-") }}</span
        >
        <span
          ><span class="academic-label">Notes</span>
          {{ currentTuning.strings.map((s) => s.noteName).join("-") }}</span
        >
      </div>
      <div class="e-footer-hint">
        Double-click a jianzipu cell to edit inline. All three panels stay
        synchronized.
      </div>
    </footer>
  </div>
</template>

<style scoped>
.editor-page {
  padding-bottom: 24px;
}

.e-page-header {
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.e-page-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
  color: var(--text);
}
.e-page-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}

/* Toolbar */
.e-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
  padding: 12px 16px;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  margin-bottom: 16px;
}
.e-toolbar-group {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.e-toolbar-divider {
  width: 1px;
  height: 20px;
  background: var(--border);
}
.e-inline {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.e-inline-label {
  font-size: 12px;
  color: var(--text-muted);
}
.e-inline-suffix {
  font-size: 12px;
  color: var(--text-muted);
}
.e-opt-sub {
  font-size: 11px;
  color: var(--text-faint);
  margin-left: 8px;
}

/* 3-panel grid */
.e-grid {
  display: grid;
  grid-template-columns: 1.1fr 0.9fr 1.6fr;
  gap: 12px;
}
@media (max-width: 1100px) {
  .e-grid {
    grid-template-columns: 1fr;
  }
}

.e-panel {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  padding: 12px;
  display: flex;
  flex-direction: column;
  min-height: 240px;
}
.e-panel-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 10px;
}
.e-panel-meta {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

/* Jianzipu panel */
.e-jz-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 6px;
}
.e-jz-cell {
  position: relative;
  padding: 8px 4px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  text-align: center;
  cursor: pointer;
  background: var(--bg);
  transition:
    border-color 0.12s,
    background-color 0.12s;
}
.e-jz-cell:hover {
  border-color: var(--border-strong);
}
.e-jz-cell.is-selected {
  border-color: var(--accent);
  background: var(--accent-soft);
}
.e-jz-cell.is-low-confidence {
  border-style: dashed;
  border-color: var(--warning);
}

.e-jz-glyph {
  font-size: 20px;
  line-height: 1.1;
}
.e-jz-solfege {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.e-jz-delete {
  position: absolute;
  top: -6px;
  right: -6px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--danger);
  color: #fff;
  border: none;
  cursor: pointer;
  font-size: 12px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* Structure panel */
.e-struct {
  padding: 4px 0;
}
.e-struct-glyph {
  font-size: 40px;
  text-align: center;
  padding: 8px 0 12px;
}
.e-struct-list {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.e-struct-row {
  display: grid;
  grid-template-columns: 90px 1fr;
  gap: 8px;
  align-items: baseline;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}
.e-struct-row:last-child {
  border-bottom: none;
}
.e-struct-row dt {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
.e-struct-row dd {
  margin: 0;
  color: var(--text);
}
.e-struct-sub {
  display: block;
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}

.e-empty {
  padding: 40px 12px;
  text-align: center;
  color: var(--text-faint);
  font-size: 12px;
  font-family: var(--font-mono);
}

/* Jianpu panel */
.e-jianpu-wrap {
  padding: 4px 0;
}
.e-jianpu-row {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 1px;
  margin-bottom: 10px;
}
.e-jianpu-cell {
  position: relative;
  padding: 18px 10px 22px;
  min-width: 34px;
  text-align: center;
  border-radius: var(--r-sm);
  cursor: pointer;
  transition: background-color 0.12s;
}
.e-jianpu-cell:hover {
  background: var(--bg-subtle);
}
.e-jianpu-cell.is-selected {
  background: var(--accent-soft);
}

.e-jianpu-num {
  font-family: "Songti SC", "SimSun", serif;
  font-size: 18px;
  font-weight: 600;
  line-height: 1;
  color: var(--text);
}
.e-jianpu-num.is-harmonic {
  color: var(--success);
}
.e-jianpu-num.is-pressed {
  color: var(--warning);
}

.e-octave {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 2px;
}
.e-octave-top {
  top: 6px;
}
.e-octave-bottom {
  bottom: 6px;
}
.e-octave-dot {
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--text);
}

.e-barline {
  position: absolute;
  right: 0;
  top: 12px;
  bottom: 12px;
  width: 1px;
  background: var(--border-strong);
}

.e-jianpu-caption {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 1px;
  border-top: 1px solid var(--border);
  padding-top: 8px;
}
.e-jianpu-caption-cell {
  min-width: 34px;
  padding: 2px 10px;
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
}

/* Staff */
.e-staff-wrap {
  overflow-x: auto;
  padding: 4px 0;
}
.e-staff-svg {
  display: block;
  margin: 0 auto;
}
.e-staff-note {
  cursor: pointer;
}

/* Footer */
.e-footer {
  margin-top: 16px;
  padding: 10px 0;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  font-size: 12px;
}
.e-footer-row {
  display: flex;
  gap: 20px;
  flex-wrap: wrap;
}
.e-footer-row .academic-label {
  margin-right: 4px;
}
.e-footer-hint {
  color: var(--text-muted);
  font-family: var(--font-mono);
  font-size: 11px;
}
</style>
