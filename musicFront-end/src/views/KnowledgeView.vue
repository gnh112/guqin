<script setup>
import { ref, computed, onMounted } from "vue";
import { HUI_POSITIONS } from "@/data/jianzipu.js";
import { fetchTechniques } from "@/api/technique.js";
import { fetchSchools } from "@/api/school.js";
import { fetchTunings } from "@/api/tuning.js";

const activeTab = ref("fingering");
const fingeringType = ref("right");
const searchQuery = ref("");
const selectedTechnique = ref(null);
const selectedSchool = ref(null);

const allTechniques = ref([]);
const SCHOOLS = ref([]);
const TUNINGS = ref([]);

onMounted(async () => {
  try {
    const [techRes, schoolRes, tuningRes] = await Promise.all([
      fetchTechniques(),
      fetchSchools(),
      fetchTunings(),
    ]);
    if (techRes.code === 200) {
      allTechniques.value = (techRes.data || []).map((t) => ({
        ...t,
        char: t.charName,
      }));
    }
    if (schoolRes.code === 200) SCHOOLS.value = schoolRes.data || [];
    if (tuningRes.code === 200) {
      TUNINGS.value = (tuningRes.data || []).map((t) => ({
        ...t,
        strings: (t.strings || []).map((s) => ({
          number: s.stringNumber,
          openPitch: s.openPitch,
          solfege: s.solfege,
          noteName: s.noteName,
        })),
      }));
    }
  } catch (e) {
    console.error("加载知识数据失败:", e);
  }
});

const rightHandList = computed(() =>
  allTechniques.value
    .filter((t) => t.handType === "R")
    .filter((item) => matchesQuery(item)),
);
const leftHandList = computed(() =>
  allTechniques.value
    .filter((t) => t.handType === "L")
    .filter((item) => matchesQuery(item)),
);
const currentFingeringList = computed(() =>
  fingeringType.value === "right" ? rightHandList.value : leftHandList.value,
);

function matchesQuery(item) {
  if (!searchQuery.value) return true;
  const q = searchQuery.value.toLowerCase();
  return (
    (item.char && item.char.includes(q)) ||
    (item.pinyin && item.pinyin.includes(q)) ||
    (item.description && item.description.includes(q)) ||
    (item.english && item.english.toLowerCase().includes(q))
  );
}

function selectTechnique(tech) {
  selectedTechnique.value = tech;
}

const huiData = computed(() =>
  Object.entries(HUI_POSITIONS).map(([num, ratio]) => ({
    number: parseInt(num),
    ratio,
    percentage: (ratio * 100).toFixed(1),
    position: ratio,
  })),
);

const strings = computed(() => {
  if (TUNINGS.value.length === 0) return [];
  return TUNINGS.value[0].strings.map((s) => ({ ...s, label: `#${s.number}` }));
});

const directionLabel = (d) =>
  ({
    inward: "Inward",
    outward: "Outward",
    both: "Both",
  })[d] || "Mixed";

const positionLabel = (p) =>
  ({
    press: "Press",
    vibrato: "Vibrato",
    slide: "Slide",
    harmonic: "Harmonic",
  })[p] || p;
</script>

<template>
  <div class="knowledge-page">
    <header class="k-page-header">
      <div>
        <h1 class="k-page-title">Knowledge Base</h1>
        <p class="k-page-sub">
          Fingering, hui positions, schools, and tuning systems
        </p>
      </div>
    </header>

    <el-tabs v-model="activeTab" class="k-tabs">
      <el-tab-pane name="fingering" label="Fingering" />
      <el-tab-pane name="hui" label="Hui positions" />
      <el-tab-pane name="schools" label="Schools" />
      <el-tab-pane name="tuning" label="Tunings" />
    </el-tabs>

    <!-- Fingering -->
    <div v-if="activeTab === 'fingering'" class="k-fingering">
      <div class="k-fingering-list">
        <div class="k-list-controls">
          <el-radio-group v-model="fingeringType" size="small">
            <el-radio-button value="right"
              >Right hand ({{ rightHandList.length }})</el-radio-button
            >
            <el-radio-button value="left"
              >Left hand ({{ leftHandList.length }})</el-radio-button
            >
          </el-radio-group>
          <el-input
            v-model="searchQuery"
            placeholder="Search…"
            size="small"
            clearable
            style="width: 220px"
          />
        </div>

        <div class="k-tech-grid">
          <div
            v-for="tech in currentFingeringList"
            :key="tech.char"
            class="k-tech-card"
            :class="{ 'is-selected': selectedTechnique?.char === tech.char }"
            @click="selectTechnique(tech)"
          >
            <div
              class="k-tech-glyph guqin-glyph"
              :class="fingeringType === 'right' ? 'is-right' : 'is-left'"
            >
              {{ tech.char }}
            </div>
            <div class="k-tech-body">
              <div class="k-tech-head">
                <span class="k-tech-char guqin-glyph">{{ tech.char }}</span>
                <span class="k-tech-pinyin">{{ tech.pinyin }}</span>
                <el-tag v-if="tech.direction" size="small" type="info">{{
                  directionLabel(tech.direction)
                }}</el-tag>
              </div>
              <p class="k-tech-desc">{{ tech.description }}</p>
              <p class="k-tech-en">{{ tech.english }}</p>
            </div>
          </div>
        </div>
      </div>

      <aside class="k-detail">
        <div v-if="selectedTechnique" class="k-detail-inner">
          <div class="k-detail-glyph guqin-glyph">
            {{ selectedTechnique.char }}
          </div>
          <div class="k-detail-title">{{ selectedTechnique.pinyin }}</div>

          <dl class="k-kv">
            <div class="k-kv-row">
              <dt>Category</dt>
              <dd>
                {{ fingeringType === "right" ? "Right hand" : "Left hand" }}
              </dd>
            </div>
            <div v-if="selectedTechnique.finger" class="k-kv-row">
              <dt>Finger</dt>
              <dd>{{ selectedTechnique.finger }}</dd>
            </div>
            <div v-if="selectedTechnique.direction" class="k-kv-row">
              <dt>Direction</dt>
              <dd>{{ directionLabel(selectedTechnique.direction) }}</dd>
            </div>
            <div v-if="selectedTechnique.position" class="k-kv-row">
              <dt>Technique</dt>
              <dd>{{ positionLabel(selectedTechnique.position) }}</dd>
            </div>
            <div class="k-kv-row">
              <dt>Description</dt>
              <dd>{{ selectedTechnique.description }}</dd>
            </div>
            <div class="k-kv-row">
              <dt>English</dt>
              <dd>{{ selectedTechnique.english }}</dd>
            </div>
          </dl>

          <div class="k-tip">
            <div class="academic-label">Practice note</div>
            <p>
              {{
                fingeringType === "right"
                  ? "Right-hand plucking: pay attention to the contact angle and force for a clean, bright tone."
                  : "Left-hand stopping: press precisely on the hui positions and keep the hand shape stable during slides."
              }}
            </p>
          </div>
        </div>
        <div v-else class="k-empty">
          Select a fingering card to inspect details.
        </div>
      </aside>
    </div>

    <!-- Hui -->
    <div v-if="activeTab === 'hui'" class="k-hui">
      <section class="k-panel">
        <header class="k-panel-head">
          <span class="academic-label">Guqin string & hui diagram</span>
        </header>
        <div class="k-hui-svg-wrap">
          <svg
            width="900"
            height="280"
            viewBox="0 0 900 280"
            class="k-hui-svg"
            role="img"
            aria-label="Guqin string and hui diagram"
          >
            <title>Guqin string and hui positions</title>
            <rect
              x="40"
              y="30"
              width="820"
              height="220"
              rx="4"
              fill="#f7f7f8"
              stroke="#e4e4e7"
            />

            <text
              x="30"
              y="20"
              font-size="11"
              fill="#52525b"
              text-anchor="middle"
              font-family="serif"
            >
              岳山
            </text>
            <text
              x="870"
              y="20"
              font-size="11"
              fill="#52525b"
              text-anchor="middle"
              font-family="serif"
            >
              龙龈
            </text>

            <g v-for="hui in huiData" :key="hui.number">
              <circle
                :cx="50 + hui.position * 800"
                :cy="25"
                :r="hui.number === 7 ? 4 : 2.5"
                :fill="hui.number === 7 ? '#1f3a5f' : '#a1a1aa'"
              />
              <text
                :x="50 + hui.position * 800"
                :y="15"
                font-size="10"
                fill="#52525b"
                text-anchor="middle"
              >
                {{ hui.number }}
              </text>
            </g>

            <g v-for="(s, i) in strings" :key="s.number">
              <line
                :x1="50"
                :y1="55 + i * 30"
                :x2="850"
                :y2="55 + i * 30"
                stroke="#3d2b1f"
                :stroke-width="2 - i * 0.15"
                :opacity="1 - i * 0.06"
              />
              <text
                :x="20"
                :y="59 + i * 30"
                font-size="10"
                fill="#3d2b1f"
                text-anchor="middle"
              >
                {{ s.number }}
              </text>
              <text
                :x="875"
                :y="59 + i * 30"
                font-size="10"
                fill="#52525b"
                text-anchor="start"
              >
                {{ s.solfege }}
              </text>
            </g>

            <g v-for="hui in huiData" :key="'l-' + hui.number">
              <line
                :x1="50 + hui.position * 800"
                :y1="40"
                :x2="50 + hui.position * 800"
                :y2="260"
                stroke="#d4d4d8"
                stroke-width="0.5"
                stroke-dasharray="4 4"
              />
              <text
                :x="50 + hui.position * 800"
                :y="275"
                font-size="8"
                fill="#a1a1aa"
                text-anchor="middle"
              >
                {{ hui.percentage }}%
              </text>
            </g>
          </svg>
        </div>
      </section>

      <section class="k-panel">
        <header class="k-panel-head">
          <span class="academic-label">Hui position table</span>
        </header>
        <el-table :data="huiData" size="small" stripe>
          <el-table-column label="Hui" width="80" align="center">
            <template #default="{ row }">
              <el-tag :type="row.number === 7 ? 'warning' : 'info'" size="small"
                >#{{ row.number }}</el-tag
              >
            </template>
          </el-table-column>
          <el-table-column label="Ratio" width="110" align="center">
            <template #default="{ row }">{{ row.percentage }}%</template>
          </el-table-column>
          <el-table-column label="Fraction" width="100" align="center">
            <template #default="{ row }">
              {{
                {
                  1: "1/8",
                  2: "1/6",
                  3: "1/5",
                  4: "1/4",
                  5: "1/3",
                  6: "2/5",
                  7: "1/2",
                  8: "3/5",
                  9: "2/3",
                  10: "3/4",
                  11: "4/5",
                  12: "5/6",
                  13: "7/8",
                }[row.number]
              }}
            </template>
          </el-table-column>
          <el-table-column label="Remark">
            <template #default="{ row }">
              <span class="k-remark">
                {{
                  row.number === 7
                    ? "Center of string; harmonic = octave above open string"
                    : row.number === 4
                      ? "Quarter point; harmonic = two octaves above"
                      : row.number === 5
                        ? "Third point; harmonic = octave + perfect fifth"
                        : `${row.percentage}% of string length from yueshan`
                }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </section>
    </div>

    <!-- Schools -->
    <div v-if="activeTab === 'schools'" class="k-schools">
      <div
        v-for="school in SCHOOLS"
        :key="school.name"
        class="k-school-card"
        @click="selectedSchool = school"
      >
        <div class="k-school-mark guqin-glyph">
          {{ school.name.slice(0, 2) }}
        </div>
        <div class="k-school-body">
          <h3 class="k-school-name">{{ school.name }}</h3>
          <dl class="k-kv k-kv-tight">
            <div class="k-kv-row">
              <dt>Region</dt>
              <dd>{{ school.region }}</dd>
            </div>
            <div class="k-kv-row">
              <dt>Founder</dt>
              <dd>{{ school.founder }}</dd>
            </div>
            <div class="k-kv-row">
              <dt>Period</dt>
              <dd>{{ school.era }}</dd>
            </div>
            <div class="k-kv-row">
              <dt>Style</dt>
              <dd>{{ school.style }}</dd>
            </div>
            <div class="k-kv-row">
              <dt>Rep.</dt>
              <dd>{{ school.representative }}</dd>
            </div>
          </dl>
        </div>
      </div>
    </div>

    <!-- Tunings -->
    <div v-if="activeTab === 'tuning'" class="k-tunings">
      <div v-for="tuning in TUNINGS" :key="tuning.name" class="k-panel">
        <div class="k-tuning-head">
          <div class="k-tuning-mark guqin-glyph">{{ tuning.name }}</div>
          <div>
            <h3 class="k-tuning-name">{{ tuning.name }}</h3>
            <el-tag size="small" type="info">{{ tuning.alias }}</el-tag>
          </div>
        </div>
        <p v-if="tuning.description" class="k-tuning-desc">
          {{ tuning.description }}
        </p>
        <div class="k-tuning-grid">
          <div
            v-for="s in tuning.strings"
            :key="s.number"
            class="k-tuning-cell"
          >
            <div class="academic-label">{{ s.number }}</div>
            <div class="k-tuning-solfege">{{ s.solfege }}</div>
            <div class="k-tuning-note">{{ s.noteName }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.knowledge-page {
  padding-bottom: 24px;
}

.k-page-header {
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 8px;
}
.k-page-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
}
.k-page-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}

.k-tabs {
  margin-bottom: 16px;
}

.k-panel {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 14px;
  margin-bottom: 12px;
  background: var(--bg);
}
.k-panel-head {
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
}

/* Fingering layout */
.k-fingering {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 16px;
}
@media (max-width: 900px) {
  .k-fingering {
    grid-template-columns: 1fr;
  }
}

.k-fingering-list {
  min-width: 0;
}

.k-list-controls {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.k-tech-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 8px;
}

.k-tech-card {
  display: flex;
  gap: 12px;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  cursor: pointer;
  transition:
    border-color 0.12s,
    background-color 0.12s;
}
.k-tech-card:hover {
  border-color: var(--border-strong);
}
.k-tech-card.is-selected {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.k-tech-glyph {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 22px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.k-tech-glyph.is-right {
  border-left: 3px solid var(--accent);
}
.k-tech-glyph.is-left {
  border-left: 3px solid var(--success);
}

.k-tech-body {
  flex: 1;
  min-width: 0;
}
.k-tech-head {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
  flex-wrap: wrap;
}
.k-tech-char {
  font-size: 15px;
  font-weight: 600;
}
.k-tech-pinyin {
  font-size: 12px;
  color: var(--text-muted);
}
.k-tech-desc {
  font-size: 12px;
  color: var(--text);
  margin: 0 0 2px;
  line-height: 1.5;
}
.k-tech-en {
  font-size: 11px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}

.k-detail {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 16px;
  background: var(--bg);
  align-self: start;
  position: sticky;
  top: 72px;
}
.k-detail-inner {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.k-detail-glyph {
  font-size: 40px;
  text-align: center;
  padding: 8px 0;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.k-detail-title {
  text-align: center;
  font-size: 14px;
  color: var(--text-muted);
}

.k-kv {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.k-kv-row {
  display: grid;
  grid-template-columns: 90px 1fr;
  gap: 8px;
  align-items: baseline;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}
.k-kv-row:last-child {
  border-bottom: none;
  padding-bottom: 0;
}
.k-kv-row dt {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
.k-kv-row dd {
  margin: 0;
  color: var(--text);
}
.k-kv-tight .k-kv-row {
  padding-bottom: 4px;
}

.k-tip {
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 10px;
  background: var(--bg-subtle);
}
.k-tip p {
  margin: 4px 0 0;
  font-size: 12px;
  color: var(--text-muted);
  line-height: 1.6;
}

.k-empty {
  text-align: center;
  padding: 40px 12px;
  color: var(--text-faint);
  font-size: 12px;
  font-family: var(--font-mono);
}

/* Hui */
.k-hui-svg-wrap {
  overflow-x: auto;
}
.k-hui-svg {
  display: block;
  margin: 0 auto;
}
.k-remark {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

/* Schools */
.k-schools {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(380px, 1fr));
  gap: 12px;
}
.k-school-card {
  display: flex;
  gap: 14px;
  padding: 14px;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  cursor: pointer;
  transition: border-color 0.12s;
}
.k-school-card:hover {
  border-color: var(--border-strong);
}
.k-school-mark {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
  font-size: 16px;
  font-weight: 600;
}
.k-school-body {
  flex: 1;
  min-width: 0;
}
.k-school-name {
  font-family: var(--font-serif);
  font-size: 15px;
  font-weight: 600;
  margin: 0 0 8px;
}

/* Tunings */
.k-tunings {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.k-tuning-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}
.k-tuning-mark {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
  font-size: 15px;
  font-weight: 600;
}
.k-tuning-name {
  font-family: var(--font-serif);
  font-size: 15px;
  font-weight: 600;
  margin: 0 0 4px;
}
.k-tuning-desc {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0 0 12px;
}
.k-tuning-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 6px;
}
.k-tuning-cell {
  text-align: center;
  padding: 8px 4px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.k-tuning-solfege {
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
  margin: 4px 0 2px;
}
.k-tuning-note {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
</style>
