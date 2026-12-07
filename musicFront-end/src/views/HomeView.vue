<script setup>
import { useRouter } from "vue-router";
import { ref, onMounted } from "vue";
import { fetchAllPieces } from "@/api/piece.js";

const router = useRouter();
const recentPieces = ref([]);

onMounted(async () => {
  try {
    const res = await fetchAllPieces();
    if (res.code === 200 && res.data) {
      recentPieces.value = res.data.slice(0, 5).map((p) => ({
        title: p.title,
        author: p.author,
        dynasty: p.dynasty,
        difficulty: p.difficulty,
      }));
    }
  } catch (e) {
    recentPieces.value = [
      { title: "广陵散", author: "嵇康", dynasty: "魏晋", difficulty: 5 },
      { title: "高山流水", author: "伯牙", dynasty: "先秦", difficulty: 4 },
      { title: "平沙落雁", author: "朱权", dynasty: "明", difficulty: 3 },
      { title: "潇湘水云", author: "郭沔", dynasty: "宋", difficulty: 4 },
      { title: "梅花三弄", author: "桓伊", dynasty: "晋", difficulty: 3 },
    ];
  }
});
</script>

<template>
  <div class="panorama-layout">
    <!-- A区：顶部导航栏 -->
    <header class="area-a" @click="router.push('/')">
      <div class="brand">
        <span class="brand-name">GuqinTab</span>
        <span class="brand-sub"
          >Interactive Jianzipu Recognition & Transcription</span
        >
      </div>
      <div class="controls">
        <span class="status-badge">Demo Online</span>
        <button class="primary-btn" @click.stop="router.push('/recognition')">
          Launch App
        </button>
      </div>
    </header>

    <!-- B区：识别主界面 (用 CSS 绘制减字谱并精准框选) -->
    <section class="area-b" @click="router.push('/recognition')">
      <div class="panel-header">
        <span class="panel-title">B. Computer Vision Pipeline</span>
        <span class="panel-tag">YOLOv11 Active</span>
      </div>
      <div class="panel-content b-content">
        <!-- 模拟 CV 左侧画布 -->
        <div class="cv-canvas">
          <div class="paper-texture"></div>

          <!-- 减字谱阵列 -->
          <div class="score-layout">
            <!-- 检测框 1 -->
            <div class="detect-box" style="transform: translateY(20px)">
              <span class="box-label">勾 · 0.98</span>
              <div class="glyph-wrap">
                <span class="gz">勾</span>
                <span class="gz-small">三</span>
              </div>
              <i class="corner tl"></i><i class="corner tr"></i>
              <i class="corner bl"></i><i class="corner br"></i>
            </div>

            <!-- 检测框 2 (当前选中) -->
            <div class="detect-box active" style="transform: translateY(60px)">
              <span class="box-label">挑 · 0.92</span>
              <div class="glyph-wrap">
                <span class="gz">挑</span>
                <span class="gz-small">六</span>
              </div>
              <i class="corner tl"></i><i class="corner tr"></i>
              <i class="corner bl"></i><i class="corner br"></i>
            </div>

            <!-- 检测框 3 -->
            <div class="detect-box" style="transform: translateY(10px)">
              <span class="box-label">抹 · 0.89</span>
              <div class="glyph-wrap">
                <span class="gz">抹</span>
                <span class="gz-small">四</span>
              </div>
              <i class="corner tl"></i><i class="corner tr"></i>
              <i class="corner bl"></i><i class="corner br"></i>
            </div>
          </div>

          <!-- 纸张上的红色印章 -->
          <div class="red-seal">琴</div>
        </div>

        <!-- 模拟 CV 右侧截取面板 -->
        <div class="cv-sidebar">
          <div class="sidebar-title">Extracted Crops</div>
          <div class="crop-box">
            <div class="glyph-wrap">
              <span class="gz">勾</span>
              <span class="gz-small">三</span>
            </div>
          </div>
          <div class="crop-box active">
            <div class="glyph-wrap">
              <span class="gz">挑</span>
              <span class="gz-small">六</span>
            </div>
          </div>
          <div class="crop-box">
            <div class="glyph-wrap">
              <span class="gz">抹</span>
              <span class="gz-small">四</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- C区：编辑器预览 -->
    <section class="area-c" @click="router.push('/editor')">
      <div class="panel-header">
        <span class="panel-title">C. Editor & Transcription</span>
      </div>
      <div class="panel-content c-content">
        <div class="editor-col">
          <div class="col-title">Jianzipu</div>
          <div class="glyph-box">
            <span class="glyph-main">挑</span><span class="glyph-sub">六</span>
          </div>
          <div class="glyph-box active">
            <span class="glyph-main">勾</span><span class="glyph-sub">三</span>
          </div>
        </div>
        <div class="editor-col">
          <div class="col-title">Structure</div>
          <div class="tree-view">
            <div class="tree-row">
              <span class="dot red"></span>Right Hand: 勾
            </div>
            <div class="tree-row"><span class="dot blue"></span>String: 3</div>
            <div class="tree-row">
              <span class="dot green"></span>Left Hand: 大
            </div>
            <div class="tree-row"><span class="dot orange"></span>Hui: 9</div>
          </div>
        </div>
        <div class="editor-col">
          <div class="col-title">Jianpu</div>
          <div class="jianpu-view">
            <div class="jianpu-num"><span class="dot-top"></span>5</div>
            <div class="jianpu-num active">3</div>
            <div class="jianpu-num">1<span class="line-bottom"></span></div>
          </div>
        </div>
      </div>
    </section>

    <!-- D区：曲库列表 -->
    <section class="area-d" @click="router.push('/library')">
      <div class="panel-header">
        <span class="panel-title">D. Piece Library</span>
        <span class="search-bar">Search corpus...</span>
      </div>
      <div class="panel-content d-content">
        <div class="list-row header">
          <span>Title</span><span>Author</span><span>Dynasty</span
          ><span>Level</span>
        </div>
        <div class="list-row" v-for="(p, i) in recentPieces" :key="i">
          <span class="title-cell">{{ p.title }}</span>
          <span>{{ p.author }}</span>
          <span>{{ p.dynasty }}</span>
          <span class="diff">{{ p.difficulty }}</span>
        </div>
      </div>
    </section>

    <!-- E区：知识图谱 -->
    <section class="area-e" @click="router.push('/kg-search')">
      <div class="panel-header">
        <span class="panel-title">E. Knowledge Graph</span>
      </div>
      <div class="panel-content e-content">
        <div class="graph-preview">
          <div class="node center">古琴</div>
          <div class="node n1">广陵散</div>
          <div class="node n2">嵇康</div>
          <div class="node n3">魏晋</div>
          <svg class="edges">
            <line x1="60" y1="40" x2="20" y2="20" stroke="#ccc" />
            <line x1="60" y1="40" x2="100" y2="20" stroke="#ccc" />
            <line x1="60" y1="40" x2="20" y2="70" stroke="#ccc" />
          </svg>
        </div>
        <div class="info-list">
          <div class="info-item"><span>Nodes</span><span>1,240</span></div>
          <div class="info-item"><span>Edges</span><span>3,500</span></div>
          <div class="info-item"><span>Types</span><span>10</span></div>
        </div>
      </div>
    </section>

    <!-- F区：音频打谱 / LLM 推理 -->
    <section class="area-f" @click="router.push('/audio')">
      <div class="panel-header">
        <span class="panel-title">F. Audio Transcription</span>
      </div>
      <div class="panel-content f-content">
        <div class="audio-wave-area">
          <div class="wave-label">Input Audio (Pitch & Beat)</div>
          <div class="wave-bars">
            <div class="bar" style="height: 30%"></div>
            <div class="bar" style="height: 60%"></div>
            <div class="bar" style="height: 80%"></div>
            <div class="bar" style="height: 40%"></div>
            <div class="bar active" style="height: 90%"></div>
            <div class="bar" style="height: 50%"></div>
            <div class="bar" style="height: 20%"></div>
            <div class="bar" style="height: 70%"></div>
            <div class="bar" style="height: 40%"></div>
            <div class="bar" style="height: 60%"></div>
            <div class="bar" style="height: 30%"></div>
            <div class="bar" style="height: 10%"></div>
          </div>
        </div>
        <div class="topo-list">
          <div class="topo-label">LLM Output (JSON)</div>
          <div class="topo-item">
            <div class="code-key">"pitch":</div>
            <div class="code-val">"5"</div>
            <div class="code-key">"dur":</div>
            <div class="code-val">"1/4"</div>
          </div>
          <div class="topo-item active">
            <div class="code-key">"pitch":</div>
            <div class="code-val">"3"</div>
            <div class="code-key">"dur":</div>
            <div class="code-val">"1/8"</div>
          </div>
          <div class="topo-item">
            <div class="code-key">"pitch":</div>
            <div class="code-val">"1"</div>
            <div class="code-key">"dur":</div>
            <div class="code-val">"1/2"</div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* 全景拼图布局 */
.panorama-layout {
  display: grid;
  grid-template-columns: 1.5fr 1fr 1fr 1fr;
  grid-template-rows: 48px 2fr 1fr;
  grid-template-areas:
    "header header header header"
    "area-b area-b area-d area-f"
    "area-c area-c area-e area-f";
  width: 100%;
  height: calc(100vh - 56px);
  gap: 2px;
  background: var(--border-strong);
  border-top: 2px solid var(--border-strong);
  box-sizing: border-box;
  overflow: hidden;
}

.panorama-layout > * {
  background: var(--bg);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  cursor: pointer;
  transition: background 0.15s;
}
.panorama-layout > *:hover {
  background: #f8f9fa;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 12px;
  border-bottom: 1px solid var(--border);
  background: var(--bg-subtle);
  flex-shrink: 0;
}
.panel-title {
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--text);
}
.panel-tag {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--accent);
  background: var(--accent-soft);
  padding: 2px 6px;
  border-radius: 2px;
}
.panel-content {
  flex: 1;
  position: relative;
  overflow: hidden;
}

/* ================= A区 ================= */
.area-a {
  grid-area: header;
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  padding: 0 16px;
  background: var(--accent);
  color: #fff;
  cursor: default;
}
.area-a:hover {
  background: var(--accent);
}
.brand {
  display: flex;
  align-items: center;
  gap: 12px;
}
.brand-name {
  font-size: 16px;
  font-weight: 700;
}
.brand-sub {
  font-size: 12px;
  opacity: 0.8;
  font-family: var(--font-mono);
}
.controls {
  display: flex;
  align-items: center;
  gap: 16px;
}
.status-badge {
  font-size: 11px;
  background: rgba(255, 255, 255, 0.2);
  padding: 2px 8px;
  border-radius: 10px;
}
.primary-btn {
  background: #fff;
  color: var(--accent);
  border: none;
  padding: 6px 14px;
  font-size: 12px;
  font-weight: 600;
  border-radius: 2px;
  cursor: pointer;
}

/* ================= B区：CV 工作台 ================= */
.area-b {
  grid-area: area-b;
}
.b-content {
  display: flex;
  background: #eef1f5;
  padding: 8px;
  gap: 8px;
}

.cv-canvas {
  flex: 1;
  background: #fcf9f2; /* 泛黄宣纸底色 */
  border: 1px solid var(--border-strong);
  border-radius: 2px;
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}
/* 纸张网格纹理 */
.paper-texture {
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(139, 69, 19, 0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(139, 69, 19, 0.05) 1px, transparent 1px);
  background-size: 20px 20px;
  pointer-events: none;
}

/* 排版：减字谱阵列 */
.score-layout {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 40px;
  width: 100%;
  height: 100%;
  padding-top: 20px;
  position: relative;
  z-index: 2;
}

/* 检测框（直接包裹文字） */
.detect-box {
  position: relative;
  border: 1.5px solid rgba(31, 58, 95, 0.5);
  background: rgba(31, 58, 95, 0.05);
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  cursor: pointer;
  transition: all 0.2s;
}
.detect-box:hover {
  border-color: var(--accent);
  background: rgba(31, 58, 95, 0.1);
}
.detect-box.active {
  border-width: 2px;
  border-color: var(--accent);
  background: rgba(31, 58, 95, 0.15);
  box-shadow: 0 0 0 3px rgba(31, 58, 95, 0.15);
  z-index: 10;
}

/* 框标签 */
.box-label {
  position: absolute;
  top: -22px;
  left: -1.5px;
  background: var(--accent);
  color: #fff;
  font-family: var(--font-mono);
  font-size: 10px;
  padding: 2px 8px;
  white-space: nowrap;
}
/* 四角 */
.corner {
  position: absolute;
  width: 4px;
  height: 4px;
  background: #fff;
  border: 1px solid var(--accent);
}
.corner.tl {
  top: -2.5px;
  left: -2.5px;
}
.corner.tr {
  top: -2.5px;
  right: -2.5px;
}
.corner.bl {
  bottom: -2.5px;
  left: -2.5px;
}
.corner.br {
  bottom: -2.5px;
  right: -2.5px;
}

/* 减字谱字形 */
.glyph-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}
.gz {
  font-family: var(--font-guqin);
  font-size: 36px;
  line-height: 1;
  color: var(--guqin-ink);
}
.gz-small {
  font-family: var(--font-guqin);
  font-size: 18px;
  line-height: 1;
  color: var(--text-muted);
}

/* 红色印章 */
.red-seal {
  position: absolute;
  bottom: 20px;
  right: 30px;
  width: 36px;
  height: 36px;
  border: 2px solid #c0392b;
  color: #c0392b;
  font-family: var(--font-guqin);
  font-size: 22px;
  font-weight: bold;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 2px;
  transform: rotate(-10deg);
  opacity: 0.7;
  pointer-events: none;
}

/* 右侧截取预览 */
.cv-sidebar {
  width: 110px;
  background: var(--bg);
  border: 1px solid var(--border-strong);
  border-radius: 2px;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px;
  gap: 12px;
}
.sidebar-title {
  font-family: var(--font-mono);
  font-size: 9px;
  color: var(--text-muted);
  text-transform: uppercase;
  border-bottom: 1px solid var(--border);
  padding-bottom: 4px;
  width: 100%;
  text-align: center;
}
.crop-box {
  width: 56px;
  height: 56px;
  background: #fcf9f2;
  border: 1px dashed var(--border-strong);
  display: flex;
  align-items: center;
  justify-content: center;
}
.crop-box .gz {
  font-size: 24px;
}
.crop-box .gz-small {
  font-size: 14px;
}
.crop-box.active {
  border: 1.5px solid var(--accent);
  box-shadow: 0 0 4px rgba(31, 58, 95, 0.3);
  background: var(--accent-soft);
}

/* ================= C区 ================= */
.area-c {
  grid-area: area-c;
}
.c-content {
  display: grid;
  grid-template-columns: 1fr 1.2fr 1fr;
  gap: 1px;
  background: var(--border);
}
.editor-col {
  background: var(--bg);
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.col-title {
  font-family: var(--font-mono);
  font-size: 9px;
  color: var(--text-muted);
  border-bottom: 1px dotted var(--border-strong);
  padding-bottom: 4px;
}
.glyph-box {
  border: 1px solid var(--border);
  border-radius: 2px;
  padding: 4px;
  display: flex;
  flex-direction: column;
  align-items: center;
  background: #fafafa;
}
.glyph-box.active {
  border-color: var(--accent);
  background: var(--accent-soft);
}
.glyph-main {
  font-family: var(--font-guqin);
  font-size: 20px;
  color: var(--guqin-ink);
}
.glyph-sub {
  font-family: var(--font-guqin);
  font-size: 12px;
  color: var(--text-muted);
}
.tree-view {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-left: 8px;
  border-left: 1px solid var(--border-strong);
  margin-top: 4px;
}
.tree-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text);
}
.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}
.dot.red {
  background: #c98b8b;
}
.dot.blue {
  background: #7ba3c9;
}
.dot.green {
  background: #8bba8b;
}
.dot.orange {
  background: #d1a87a;
}
.jianpu-view {
  display: flex;
  justify-content: space-around;
  align-items: center;
  height: 100%;
  padding-bottom: 8px;
}
.jianpu-num {
  font-family: var(--font-serif);
  font-size: 18px;
  font-weight: 600;
  position: relative;
  width: 24px;
  text-align: center;
}
.jianpu-num.active {
  color: var(--accent);
}
.dot-top {
  position: absolute;
  top: -2px;
  left: 50%;
  transform: translateX(-50%);
  width: 3px;
  height: 3px;
  border-radius: 50%;
  background: var(--text);
}
.line-bottom {
  position: absolute;
  bottom: -4px;
  left: 50%;
  transform: translateX(-50%);
  width: 16px;
  height: 1px;
  background: var(--text);
}

/* ================= D区 ================= */
.area-d {
  grid-area: area-d;
}
.search-bar {
  border: 1px solid var(--border);
  padding: 2px 8px;
  font-size: 11px;
  color: var(--text-faint);
  border-radius: 2px;
}
.d-content {
  padding: 8px;
}
.list-row {
  display: grid;
  grid-template-columns: 2fr 1fr 1fr 0.5fr;
  padding: 6px 8px;
  font-size: 12px;
  font-family: var(--font-mono);
  border-bottom: 1px solid var(--border);
}
.list-row.header {
  font-weight: 600;
  color: var(--text-muted);
  background: var(--bg-subtle);
}
.list-row:hover {
  background: var(--accent-soft);
}
.title-cell {
  color: var(--accent);
  font-weight: 600;
  font-family: var(--font-serif);
  font-size: 13px;
}

/* ================= E区 ================= */
.area-e {
  grid-area: area-e;
}
.e-content {
  display: flex;
  padding: 16px;
  gap: 16px;
}
.graph-preview {
  flex: 1;
  position: relative;
  background: #fafafa;
  border: 1px solid var(--border);
}
.node {
  position: absolute;
  background: #fff;
  border: 1px solid var(--border-strong);
  padding: 2px 6px;
  font-size: 10px;
  border-radius: 10px;
}
.node.center {
  top: 30px;
  left: 50px;
  background: var(--accent);
  color: #fff;
  border-color: var(--accent);
}
.node.n1 {
  top: 10px;
  left: 10px;
}
.node.n2 {
  top: 10px;
  left: 90px;
}
.node.n3 {
  top: 60px;
  left: 10px;
}
.edges {
  position: absolute;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.info-list {
  width: 100px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.info-item {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  font-family: var(--font-mono);
  border-bottom: 1px dotted var(--border-strong);
}

/* ================= F区 ================= */
.area-f {
  grid-area: area-f;
}
.f-content {
  display: flex;
  flex-direction: column;
  padding: 12px;
  gap: 16px;
}
.audio-wave-area {
  background: #f8f9fa;
  border: 1px solid var(--border);
  padding: 8px;
}
.wave-label {
  font-family: var(--font-mono);
  font-size: 9px;
  color: var(--text-muted);
  margin-bottom: 8px;
}
.wave-bars {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  height: 50px;
  gap: 2px;
}
.bar {
  flex: 1;
  background: #b5b9c0;
  border-radius: 1px;
}
.bar.active {
  background: var(--accent);
}
.topo-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.topo-label {
  font-family: var(--font-mono);
  font-size: 9px;
  color: var(--text-muted);
  margin-bottom: 4px;
}
.topo-item {
  display: flex;
  justify-content: space-between;
  padding: 6px 8px;
  background: #2d2d2d;
  border-radius: 2px;
  font-family: var(--font-mono);
  font-size: 11px;
}
.topo-item.active {
  border-left: 2px solid var(--accent);
  background: #3a3a3a;
}
.code-key {
  color: #7ba3c9;
}
.code-val {
  color: #d1a87a;
}
</style>
