<template>
  <div class="acc-root">
    <!-- Idle -->
    <div v-if="pipelineStatus === 'idle'" class="acc-panel acc-idle">
      <div class="acc-idle-title">Waiting for input</div>
      <div class="acc-idle-sub">
        Per-stage diagnostics will appear here during processing.
      </div>
    </div>

    <!-- Uploading -->
    <div
      v-else-if="pipelineStatus === 'uploading'"
      class="acc-panel acc-loading"
    >
      <span class="acc-spinner" />
      <div>
        <div class="acc-loading-title">
          Sending request to inference pipeline…
        </div>
        <div class="acc-loading-sub">
          Network round-trip and model inference may take 10–30 s.
        </div>
      </div>
    </div>

    <!-- Stages -->
    <template
      v-if="
        ['cv', 'topology', 'llm', 'xml', 'success'].includes(pipelineStatus)
      "
    >
      <!-- 1. CV -->
      <article class="acc-card" :class="`is-${getStatus(1)}`">
        <header class="acc-header" @click="toggleExpand(1)">
          <span class="acc-step" :class="`is-${getStatus(1)}`">
            <template v-if="getStatus(1) === 'done'">✓</template>
            <template v-else>1</template>
          </span>
          <div class="acc-header-text">
            <div class="acc-title">Visual feature extraction</div>
            <div class="acc-sub">YOLO-based glyph detection</div>
          </div>
          <span class="acc-chevron" :class="{ 'is-open': isExpanded[1] }"
            >▾</span
          >
        </header>

        <div v-show="isExpanded[1]" class="acc-body">
          <div class="acc-stats">
            <div class="acc-stat">
              <div class="acc-stat-value">
                {{ getStatus(1) === "pending" ? "—" : yoloBoxes.length || 0 }}
              </div>
              <div class="acc-stat-label">Detected glyphs</div>
            </div>
            <div class="acc-stat">
              <div class="acc-stat-value">YOLO</div>
              <div class="acc-stat-label">Detection model</div>
            </div>
          </div>
        </div>
      </article>

      <!-- 2. Topology -->
      <article class="acc-card" :class="`is-${getStatus(2)}`">
        <header class="acc-header" @click="toggleExpand(2)">
          <span class="acc-step" :class="`is-${getStatus(2)}`">
            <template v-if="getStatus(2) === 'done'">✓</template>
            <template v-else>2</template>
          </span>
          <div class="acc-header-text">
            <div class="acc-title">Topology serialization</div>
            <div class="acc-sub">Context assembly and alignment</div>
          </div>
          <span class="acc-chevron" :class="{ 'is-open': isExpanded[2] }"
            >▾</span
          >
        </header>

        <div v-show="isExpanded[2]" class="acc-body">
          <div class="acc-list">
            <template v-if="jianziSequence && jianziSequence.length > 0">
              <div
                v-for="(item, idx) in jianziSequence"
                :key="idx"
                class="acc-list-row"
              >
                <span class="acc-list-idx">{{ idx + 1 }}</span>
                <span class="acc-list-main guqin-glyph">{{
                  item.action || "—"
                }}</span>
                <span class="acc-list-tags">
                  <span v-if="item.string" class="acc-tag"
                    >{{ item.string }} string</span
                  >
                  <span
                    v-if="item.position && item.position.trim()"
                    class="acc-tag"
                    >{{ item.position }} hui</span
                  >
                  <span v-if="item.finger" class="acc-tag"
                    >{{ item.finger }} finger</span
                  >
                </span>
              </div>
            </template>
            <div v-else class="acc-empty">No topology data yet.</div>
          </div>
        </div>
      </article>

      <!-- 3. LLM -->
      <article class="acc-card" :class="`is-${getStatus(3)}`">
        <header class="acc-header" @click="toggleExpand(3)">
          <span class="acc-step" :class="`is-${getStatus(3)}`">
            <template v-if="getStatus(3) === 'done'">✓</template>
            <template v-else>3</template>
          </span>
          <div class="acc-header-text">
            <div class="acc-title">Music-theoretic inference</div>
            <div class="acc-sub">
              Translate fingering into pitch and duration
            </div>
          </div>
          <span class="acc-chevron" :class="{ 'is-open': isExpanded[3] }"
            >▾</span
          >
        </header>

        <div v-show="isExpanded[3]" class="acc-body">
          <div class="acc-list">
            <template v-if="llmResult && llmResult.length > 0">
              <div
                v-for="(note, idx) in llmResult"
                :key="idx"
                class="acc-list-row"
              >
                <span class="acc-list-idx">{{ idx + 1 }}</span>
                <span class="acc-list-main">
                  <span class="acc-tag acc-tag-accent"
                    >{{ note.pitch || "R" }}/{{ note.octave || "4" }}</span
                  >
                  <span class="acc-tag">{{
                    formatDuration(note.duration)
                  }}</span>
                </span>
                <span class="acc-list-tags">
                  <span class="guqin-glyph"
                    >{{ note.action
                    }}{{ note.string ? ` (${note.string})` : "" }}</span
                  >
                </span>
              </div>
            </template>
            <div v-else class="acc-empty">Waiting for inference…</div>
          </div>
        </div>
      </article>

      <!-- 4. XML -->
      <article class="acc-card" :class="`is-${getStatus(4)}`">
        <header class="acc-header" @click="toggleExpand(4)">
          <span class="acc-step" :class="`is-${getStatus(4)}`">
            <template v-if="getStatus(4) === 'done'">✓</template>
            <template v-else>4</template>
          </span>
          <div class="acc-header-text">
            <div class="acc-title">MusicXML ready</div>
            <div class="acc-sub">
              Importable into standard notation software
            </div>
          </div>
          <span class="acc-chevron" :class="{ 'is-open': isExpanded[4] }"
            >▾</span
          >
        </header>

        <div v-show="isExpanded[4]" class="acc-body">
          <div class="acc-summary">
            <p class="acc-summary-text">
              Pipeline complete. MusicXML and score model have been generated;
              the renderer is ready.
            </p>
            <div class="acc-summary-tags">
              <span class="acc-tag">{{ llmResult?.length || 0 }} notes</span>
              <span class="acc-tag">XML / JSON</span>
            </div>
          </div>
        </div>
      </article>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch } from "vue";

const props = defineProps({
  pipelineStatus: { type: String, default: "idle" },
  yoloBoxes: { type: Array, default: () => [] },
  jianziSequence: { type: Array, default: () => [] },
  llmResult: { type: Array, default: () => [] },
});

const isExpanded = ref({ 1: false, 2: false, 3: false, 4: false });

const phaseOrder = [
  "idle",
  "uploading",
  "cv",
  "topology",
  "llm",
  "xml",
  "success",
  "error",
];
const phaseIndex = computed(() => phaseOrder.indexOf(props.pipelineStatus));

const getStatus = (stepId) => {
  const targetMap = { 1: 2, 2: 3, 3: 4, 4: 5 };
  const targetIdx = targetMap[stepId];
  if (phaseIndex.value < targetIdx) return "pending";
  if (phaseIndex.value === targetIdx) return "active";
  return "done";
};

watch(
  () => props.pipelineStatus,
  () => {
    if (["idle", "uploading", "error"].includes(props.pipelineStatus)) {
      isExpanded.value = { 1: false, 2: false, 3: false, 4: false };
      return;
    }

    let activeStep = 0;
    if (props.pipelineStatus === "cv") activeStep = 1;
    if (props.pipelineStatus === "topology") activeStep = 2;
    if (props.pipelineStatus === "llm") activeStep = 3;
    if (props.pipelineStatus === "xml" || props.pipelineStatus === "success")
      activeStep = 4;

    if (activeStep > 0) {
      isExpanded.value = { 1: false, 2: false, 3: false, 4: false };
      isExpanded.value[activeStep] = true;
    }
  },
  { immediate: true },
);

const toggleExpand = (stepId) => {
  isExpanded.value[stepId] = !isExpanded.value[stepId];
};

const formatDuration = (d) => {
  const map = {
    4: "quarter (1 beat)",
    8: "eighth (0.5 beat)",
    16: "sixteenth (0.25 beat)",
    2: "half (2 beats)",
    1: "whole",
  };
  return map[d] || `1/${d}`;
};
</script>

<style scoped>
.acc-root {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 通用面板 */
.acc-panel {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  padding: 16px;
}

.acc-idle {
  text-align: center;
}
.acc-idle-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-muted);
}
.acc-idle-sub {
  font-size: 12px;
  color: var(--text-faint);
  margin-top: 4px;
  font-family: var(--font-mono);
}

.acc-loading {
  display: flex;
  align-items: center;
  gap: 12px;
}
.acc-loading-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--accent);
}
.acc-loading-sub {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
  font-family: var(--font-mono);
}

.acc-spinner {
  width: 16px;
  height: 16px;
  border: 2px solid var(--border-strong);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: acc-spin 0.8s linear infinite;
  flex-shrink: 0;
}
@keyframes acc-spin {
  to {
    transform: rotate(360deg);
  }
}

/* 卡片 */
.acc-card {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  overflow: hidden;
  transition: border-color 0.12s;
}
.acc-card.is-pending {
  opacity: 0.72;
}
.acc-card.is-active {
  border-color: var(--accent);
  border-left-width: 3px;
}
.acc-card.is-done {
  border-color: var(--border);
}
.acc-card.is-done .acc-step {
  background: var(--success);
  color: #fff;
  border-color: var(--success);
}

/* 头部 */
.acc-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  cursor: pointer;
  user-select: none;
}
.acc-header:hover {
  background: var(--bg-subtle);
}

.acc-step {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  flex-shrink: 0;
  border: 1px solid var(--border-strong);
  background: var(--bg);
  color: var(--text-muted);
}
.acc-step.is-active {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent);
}
.acc-step.is-done {
  background: var(--success);
  border-color: var(--success);
  color: #fff;
}

.acc-header-text {
  flex: 1;
  min-width: 0;
}
.acc-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.3;
}
.acc-card.is-pending .acc-title {
  color: var(--text-muted);
  font-weight: 500;
}
.acc-sub {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
  font-family: var(--font-mono);
}

.acc-chevron {
  font-size: 12px;
  color: var(--text-faint);
  transition: transform 0.15s;
  display: inline-block;
}
.acc-chevron.is-open {
  transform: rotate(180deg);
}

/* 展开体 */
.acc-body {
  padding: 0 14px 14px;
  border-top: 1px solid var(--border);
}

.acc-stats {
  display: flex;
  gap: 12px;
  margin-top: 12px;
}
.acc-stat {
  flex: 1;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 10px;
  text-align: center;
  background: var(--bg-subtle);
}
.acc-stat-value {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  color: var(--text);
  line-height: 1;
}
.acc-stat-label {
  font-size: 10px;
  color: var(--text-muted);
  margin-top: 4px;
  font-family: var(--font-mono);
  text-transform: uppercase;
  letter-spacing: 0.3px;
}

/* 列表 */
.acc-list {
  margin-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 220px;
  overflow-y: auto;
}
.acc-list-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 8px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
  font-size: 12px;
}
.acc-list-idx {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-faint);
  width: 16px;
  text-align: center;
  flex-shrink: 0;
}
.acc-list-main {
  flex: 1;
  display: flex;
  gap: 6px;
  align-items: center;
  min-width: 0;
  color: var(--text);
  font-size: 13px;
}
.acc-list-tags {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  justify-content: flex-end;
}

.acc-tag {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-muted);
  border: 1px solid var(--border);
  border-radius: 2px;
  padding: 1px 6px;
  background: var(--bg);
  white-space: nowrap;
}
.acc-tag-accent {
  color: var(--accent);
  border-color: var(--accent-border);
  background: var(--accent-soft);
}

.acc-empty {
  text-align: center;
  padding: 16px 8px;
  font-size: 11px;
  color: var(--text-faint);
  font-family: var(--font-mono);
}

/* 总结块 */
.acc-summary {
  margin-top: 12px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 12px;
  background: var(--bg-subtle);
}
.acc-summary-text {
  font-size: 12px;
  color: var(--text);
  margin: 0 0 8px;
  line-height: 1.6;
}
.acc-summary-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
</style>
