<script setup>
import { computed } from "vue";

const props = defineProps({
  scoreData: {
    type: Object,
    required: true,
  },
});

const displayMeasures = computed(() => {
  const measures = Array.isArray(props.scoreData?.measures)
    ? props.scoreData.measures
    : [];
  return measures.map((measure, mIndex) => {
    const notes = Array.isArray(measure?.notes) ? measure.notes : [];
    const expandedNotes = [];

    notes.forEach((note, noteIndex) => {
      expandedNotes.push(note);
      if (note?.duration === "2") {
        expandedNotes.push({
          id: `${note.id || `m${mIndex + 1}_n${noteIndex + 1}`}_dash`,
          pitch: "-",
          octave: "4",
          duration: "4",
          isDash: true,
          guqin: { action: "", stringOrder: "", position: "", finger: "" },
        });
      }
    });

    return {
      id: measure?.id || `m${mIndex + 1}`,
      notes: expandedNotes,
    };
  });
});
</script>

<template>
  <div class="score-renderer">
    <header class="score-header">
      <span class="academic-label">Rendered score</span>
      <span class="score-meta">
        ScoreModel · {{ displayMeasures.length }} measures
      </span>
    </header>

    <div v-if="displayMeasures.length > 0" class="score-body">
      <div class="score-flow">
        <div
          v-for="(measure, mIndex) in displayMeasures"
          :key="measure.id"
          class="measure"
        >
          <div
            v-for="(note, noteIndex) in measure.notes"
            :key="note.id || `${measure.id}_${noteIndex}`"
            class="note-col"
          >
            <!-- 简谱 -->
            <div class="jianpu">
              <div v-if="note.octave === '5'" class="octave-dot is-top" />
              <div v-if="note.octave === '3'" class="octave-dot is-bottom" />
              <span class="jianpu-num">{{ note.pitch }}</span>
              <div v-if="note.duration === '8'" class="duration-line" />
              <div v-if="note.duration === '16'" class="duration-double">
                <div class="duration-line" />
                <div class="duration-line" />
              </div>
            </div>

            <!-- 减字谱 -->
            <div v-if="!note.isDash" class="guqin">
              <div class="guqin-row">{{ note?.guqin?.action || " " }}</div>
              <div class="guqin-row">{{ note?.guqin?.stringOrder || " " }}</div>
              <div class="guqin-row">{{ note?.guqin?.position || " " }}</div>
              <div class="guqin-row">{{ note?.guqin?.finger || " " }}</div>
            </div>
            <div v-else class="guqin is-dash" />
          </div>

          <div v-if="mIndex < displayMeasures.length - 1" class="barline" />
        </div>
      </div>
    </div>

    <div v-else class="score-empty">No notes to render.</div>
  </div>
</template>

<style scoped>
.score-renderer {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 14px;
}

.score-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 14px;
}

.score-meta {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
}

.score-body {
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 20px 16px;
  min-height: 320px;
  overflow-x: auto;
}

.score-flow {
  display: flex;
  align-items: flex-start;
  flex-wrap: nowrap;
}

.measure {
  display: flex;
  align-items: flex-start;
}

.note-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 44px;
  flex-shrink: 0;
}

/* 简谱 */
.jianpu {
  position: relative;
  height: 52px;
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
  align-items: center;
  padding-bottom: 10px;
}

.octave-dot {
  position: absolute;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: var(--text);
}

.octave-dot.is-top {
  top: 6px;
}
.octave-dot.is-bottom {
  bottom: 1px;
}

.jianpu-num {
  font-family: "Songti SC", "SimSun", "Noto Serif SC", serif;
  font-size: 18px;
  font-weight: 600;
  color: var(--text);
  line-height: 1;
}

.duration-line {
  width: 18px;
  height: 1px;
  background: var(--text);
  margin-top: 3px;
}

.duration-double {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin-top: 3px;
}

/* 减字谱 */
.guqin {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  width: 100%;
  padding: 4px 0;
  border-radius: var(--r-sm);
  transition: background-color 0.12s;
}

.note-col:hover .guqin:not(.is-dash) {
  background: var(--accent-soft);
}

.guqin.is-dash {
  height: 96px;
}

.guqin-row {
  font-family: var(--font-guqin);
  font-size: 13px;
  color: var(--text);
  height: 18px;
  line-height: 18px;
  display: flex;
  align-items: center;
  justify-content: center;
}

/* 小节线 */
.barline {
  width: 1px;
  height: 150px;
  background: var(--border-strong);
  margin: 6px 10px 0;
  align-self: flex-start;
  flex-shrink: 0;
}

/* 空状态 */
.score-empty {
  padding: 48px 24px;
  text-align: center;
  color: var(--text-faint);
  font-family: var(--font-mono);
  font-size: 12px;
  border: 1px dashed var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
</style>
