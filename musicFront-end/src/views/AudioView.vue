<script setup>
import { ref, onUnmounted } from "vue";
import { ElMessage } from "element-plus";
import {
  AudioAnalyzer,
  generateDemoAudio,
  midiToNoteName,
  midiToSolfege,
  estimateTempo,
  estimateKey,
} from "@/utils/audioAnalyzer.js";

const activeMode = ref("upload");
const audioFile = ref(null);
const audioUrl = ref("");
const isRecording = ref(false);
const isAnalyzing = ref(false);
const analysisDone = ref(false);
const playbackProgress = ref(0);
const isPlaying = ref(false);
const currentTime = ref(0);
const duration = ref(0);

const analysisResult = ref(null);
const detectedNotes = ref([]);
const detectedBeats = ref([]);
const currentNoteIndex = ref(-1);

const mediaRecorder = ref(null);
const audioChunks = ref([]);
const recordingDuration = ref(0);
let recordingTimer = null;

let analyzer = null;
let sourceNode = null;
let playStartTime = 0;
let playStartOffset = 0;
let animFrameId = null;

function handleAudioUpload(file) {
  audioFile.value = file.raw;
  audioUrl.value = URL.createObjectURL(file.raw);
  analysisDone.value = false;
  return false;
}

async function useDemoAudio() {
  try {
    ElMessage.info("正在生成示例音频...");
    const blob = await generateDemoAudio();
    audioFile.value = blob;
    audioUrl.value = URL.createObjectURL(blob);
    analysisDone.value = false;
    ElMessage.success("示例音频已生成 (C4-D4-F4-G4-A4)");
  } catch (err) {
    console.error("生成示例音频失败:", err);
    ElMessage.error("生成示例音频失败");
  }
}

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    mediaRecorder.value = new MediaRecorder(stream);
    audioChunks.value = [];

    mediaRecorder.value.ondataavailable = (e) => {
      audioChunks.value.push(e.data);
    };

    mediaRecorder.value.onstop = () => {
      const blob = new Blob(audioChunks.value, { type: "audio/webm" });
      audioFile.value = blob;
      audioUrl.value = URL.createObjectURL(blob);
      stream.getTracks().forEach((t) => t.stop());
    };

    mediaRecorder.value.start();
    isRecording.value = true;
    recordingDuration.value = 0;
    recordingTimer = setInterval(() => {
      recordingDuration.value++;
    }, 1000);
  } catch (err) {
    console.error("Recording failed:", err);
    ElMessage.error("无法访问麦克风");
  }
}

function stopRecording() {
  if (mediaRecorder.value && isRecording.value) {
    mediaRecorder.value.stop();
    isRecording.value = false;
    clearInterval(recordingTimer);
  }
}

async function startAnalysis() {
  if (!audioFile.value) return;
  isAnalyzing.value = true;

  try {
    analyzer = new AudioAnalyzer();
    await analyzer.loadAudio(audioFile.value);
    const notes = analyzer.analyzeFullAudio();
    const totalDuration = analyzer.getDuration();

    detectedNotes.value = notes.map((n, i) => ({
      id: i,
      noteName: midiToNoteName(n.midi),
      solfege: midiToSolfege(n.midi),
      startTime: n.startTime,
      endTime: n.endTime,
      duration: n.duration,
      confidence: n.confidence,
      edited: false,
    }));

    duration.value = totalDuration;

    detectedBeats.value = [];
    const beatInterval = notes.length >= 3 ? 60 / estimateTempo(notes) : 0.5;
    for (let t = 0; t < totalDuration; t += beatInterval) {
      detectedBeats.value.push({
        time: t,
        isMeasureStart: Math.round(t / beatInterval) % 4 === 0,
      });
    }

    analysisResult.value = {
      estimatedTempo: estimateTempo(notes),
      estimatedKey: estimateKey(notes),
      totalNotes: notes.length,
      totalDuration: totalDuration.toFixed(1),
    };

    analysisDone.value = true;

    if (notes.length === 0) {
      ElMessage.warning("未检测到有效音符，请确认音频质量");
    } else {
      ElMessage.success(`分析完成，检测到 ${notes.length} 个音符`);
    }
  } catch (err) {
    console.error("音频分析失败:", err);
    ElMessage.error("音频分析失败: " + err.message);
  } finally {
    isAnalyzing.value = false;
  }
}

function togglePlayback() {
  if (isPlaying.value) stopPlayback();
  else startPlayback();
}

function startPlayback() {
  if (!analyzer || !analyzer.audioBuffer) return;
  isPlaying.value = true;
  playStartOffset = currentTime.value;
  sourceNode = analyzer.play(playStartOffset);
  playStartTime = analyzer.audioContext.currentTime;

  sourceNode.onended = () => {
    if (isPlaying.value) {
      stopPlayback();
      currentTime.value = 0;
      playbackProgress.value = 0;
      currentNoteIndex.value = -1;
    }
  };

  updatePlaybackPosition();
}

function stopPlayback() {
  isPlaying.value = false;
  if (sourceNode) {
    try {
      sourceNode.stop();
    } catch (e) {
      /* already stopped */
    }
    sourceNode = null;
  }
  if (animFrameId) {
    cancelAnimationFrame(animFrameId);
    animFrameId = null;
  }
}

function updatePlaybackPosition() {
  if (!isPlaying.value || !analyzer) return;

  const elapsed = analyzer.audioContext.currentTime - playStartTime;
  currentTime.value = playStartOffset + elapsed;
  playbackProgress.value = (currentTime.value / duration.value) * 100;

  const idx = detectedNotes.value.findIndex(
    (n) => currentTime.value >= n.startTime && currentTime.value < n.endTime,
  );
  currentNoteIndex.value = idx;

  if (currentTime.value >= duration.value) {
    stopPlayback();
    currentTime.value = 0;
    playbackProgress.value = 0;
    currentNoteIndex.value = -1;
    return;
  }

  animFrameId = requestAnimationFrame(updatePlaybackPosition);
}

function resetPlayback() {
  stopPlayback();
  currentTime.value = 0;
  playbackProgress.value = 0;
  currentNoteIndex.value = -1;
}

function getConfClass(conf) {
  if (conf >= 0.9) return "is-high";
  if (conf >= 0.75) return "is-mid";
  return "is-low";
}

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

onUnmounted(() => {
  stopPlayback();
  if (recordingTimer) clearInterval(recordingTimer);
  if (isRecording.value) stopRecording();
  if (analyzer) analyzer.close();
});
</script>

<template>
  <div class="audio-page">
    <header class="a-page-header">
      <div>
        <h1 class="a-page-title">Audio Transcription</h1>
        <p class="a-page-sub">
          Pitch and beat analysis from uploaded or recorded audio
        </p>
      </div>
    </header>

    <!-- Stage: 输入 -->
    <section v-if="!analysisDone" class="a-input-panel">
      <div class="a-mode-row">
        <el-radio-group v-model="activeMode" size="small">
          <el-radio-button value="upload">Upload</el-radio-button>
          <el-radio-button value="record">Record</el-radio-button>
        </el-radio-group>
      </div>

      <div v-if="activeMode === 'upload'">
        <div v-if="!audioUrl" class="a-dropzone">
          <el-upload
            :auto-upload="false"
            :show-file-list="false"
            accept="audio/*"
            :on-change="handleAudioUpload"
            drag
          >
            <div class="a-dropzone-inner">
              <div class="a-dropzone-title">
                Drag an audio file here, or click to select
              </div>
              <div class="a-dropzone-hint">WAV · MP3 · FLAC · OGG</div>
            </div>
          </el-upload>
        </div>

        <div v-else class="a-file-row">
          <div class="a-file-info">
            <div class="a-file-name">{{ audioFile?.name || "Audio file" }}</div>
            <div class="a-file-meta">Loaded</div>
          </div>
          <button
            class="academic-btn academic-btn-sm"
            @click="
              audioUrl = '';
              audioFile = null;
            "
          >
            Remove
          </button>
        </div>

        <div class="a-demo-row">
          <button class="academic-btn academic-btn-sm" @click="useDemoAudio">
            Use demo audio (C4–D4–F4–G4–A4)
          </button>
        </div>
      </div>

      <div v-if="activeMode === 'record'" class="a-record-panel">
        <button
          class="a-record-btn"
          :class="{ 'is-recording': isRecording }"
          @click="isRecording ? stopRecording() : startRecording()"
        >
          {{ isRecording ? "Stop" : "Record" }}
        </button>
        <p class="a-record-status">
          {{
            isRecording
              ? `Recording · ${formatTime(recordingDuration)}`
              : audioUrl
                ? "Recording complete"
                : "Click to start recording"
          }}
        </p>
      </div>

      <div v-if="audioUrl" class="a-analyze-row">
        <button
          class="academic-btn academic-btn-primary"
          :disabled="isAnalyzing"
          @click="startAnalysis"
        >
          {{ isAnalyzing ? "Analyzing…" : "Start analysis" }}
        </button>
      </div>

      <div v-if="isAnalyzing" class="a-pipeline">
        <div class="a-pipeline-step is-active">Pitch estimation</div>
        <div class="a-pipeline-arrow">→</div>
        <div class="a-pipeline-step">Onset / offset</div>
        <div class="a-pipeline-arrow">→</div>
        <div class="a-pipeline-step">Beat tracking</div>
        <div class="a-pipeline-arrow">→</div>
        <div class="a-pipeline-step">Score generation</div>
      </div>
    </section>

    <!-- Stage: 结果 -->
    <template v-if="analysisDone">
      <!-- Stats + Playback -->
      <section class="a-panel">
        <div class="a-stats-row">
          <div class="a-stat">
            <div class="academic-label">Tempo</div>
            <div class="a-stat-value">
              ♩ = {{ analysisResult.estimatedTempo }}
            </div>
          </div>
          <div class="a-stat">
            <div class="academic-label">Key</div>
            <div class="a-stat-value">{{ analysisResult.estimatedKey }}</div>
          </div>
          <div class="a-stat">
            <div class="academic-label">Notes</div>
            <div class="a-stat-value">{{ analysisResult.totalNotes }}</div>
          </div>
          <div class="a-stat">
            <div class="academic-label">Duration</div>
            <div class="a-stat-value">{{ analysisResult.totalDuration }}s</div>
          </div>
        </div>

        <div class="a-playback">
          <div class="a-playback-controls">
            <button
              class="academic-btn academic-btn-sm"
              @click="resetPlayback"
              aria-label="Reset"
            >
              ↺
            </button>
            <button
              class="academic-btn academic-btn-primary academic-btn-sm"
              @click="togglePlayback"
            >
              {{ isPlaying ? "Pause" : "Play" }}
            </button>
            <span class="a-time"
              >{{ formatTime(currentTime) }} / {{ formatTime(duration) }}</span
            >
          </div>
          <el-slider
            v-model="playbackProgress"
            :show-tooltip="false"
            class="a-slider"
          />
        </div>

        <div class="a-waveform">
          <svg
            :width="Math.max(800, detectedNotes.length * 60)"
            height="80"
            class="a-waveform-svg"
            role="img"
            aria-label="Detected note bars"
          >
            <title>
              Detected note sequence, {{ detectedNotes.length }} notes
            </title>
            <g v-for="beat in detectedBeats" :key="beat.time">
              <line
                :x1="beat.time * 80"
                y1="0"
                :x2="beat.time * 80"
                y2="80"
                :stroke="beat.isMeasureStart ? '#d4d4d8' : '#e4e4e7'"
                :stroke-width="beat.isMeasureStart ? 1 : 0.5"
              />
            </g>

            <g v-for="(note, i) in detectedNotes" :key="note.id">
              <rect
                :x="note.startTime * 80 + 2"
                :y="10"
                :width="Math.max(note.duration * 80 - 4, 8)"
                height="40"
                rx="2"
                :class="[
                  'a-wave-bar',
                  getConfClass(note.confidence),
                  { 'is-current': currentNoteIndex === i },
                ]"
                @click="currentNoteIndex = i"
              />
              <text
                :x="note.startTime * 80 + note.duration * 40"
                y="34"
                text-anchor="middle"
                font-size="12"
                fill="#fff"
                font-weight="600"
              >
                {{ note.solfege }}
              </text>
              <text
                :x="note.startTime * 80 + note.duration * 40"
                y="68"
                text-anchor="middle"
                font-size="9"
                fill="#52525b"
              >
                {{ note.noteName }}
              </text>
            </g>

            <line
              :x1="currentTime * 80"
              y1="0"
              :x2="currentTime * 80"
              y2="80"
              stroke="#1f3a5f"
              stroke-width="1.5"
            />
          </svg>
        </div>

        <div class="a-legend">
          <span class="a-legend-item"
            ><span class="a-legend-dot is-high" /> high confidence ≥ 0.90</span
          >
          <span class="a-legend-item"
            ><span class="a-legend-dot is-mid" /> medium 0.75–0.89</span
          >
          <span class="a-legend-item"
            ><span class="a-legend-dot is-low" /> low &lt; 0.75</span
          >
        </div>
      </section>

      <!-- Jianpu draft -->
      <section class="a-panel">
        <header class="a-panel-head">
          <span class="academic-label">Generated jianpu draft</span>
          <span class="a-panel-meta"
            >editable · 1={{ analysisResult.estimatedKey }} · ♩={{
              analysisResult.estimatedTempo
            }}</span
          >
        </header>

        <div class="a-jianpu-row">
          <div
            v-for="(note, i) in detectedNotes"
            :key="note.id"
            class="a-jianpu-cell"
            :class="{
              'is-selected': currentNoteIndex === i,
              'is-low-confidence': note.confidence < 0.8,
            }"
            @click="currentNoteIndex = i"
          >
            <div class="a-jianpu-num">{{ note.solfege }}</div>
            <div v-if="note.duration >= 1" class="a-jianpu-dur">
              {{ note.duration >= 2 ? "—" : "" }}
            </div>
            <div
              v-if="note.confidence < 0.8"
              class="a-jianpu-warn"
              title="Low confidence"
            >
              !
            </div>
            <div
              v-if="(i + 1) % 4 === 0 && i < detectedNotes.length - 1"
              class="a-jianpu-bar"
            />
          </div>
        </div>

        <div class="a-note-box">
          <b>Note.</b> Cells marked with <span class="a-note-warn">!</span> have
          low confidence. Guqin timbre is rich in overtones with soft onsets —
          these regions should be verified against the original audio.
        </div>
      </section>

      <!-- Pipeline trail -->
      <section class="a-panel">
        <header class="a-panel-head">
          <span class="academic-label">Analysis pipeline</span>
          <button
            class="academic-btn academic-btn-sm"
            @click="
              analysisDone = false;
              audioUrl = '';
              audioFile = null;
            "
          >
            Reset
          </button>
        </header>
        <div class="a-pipeline">
          <div class="a-pipeline-step is-done">Pitch estimation</div>
          <div class="a-pipeline-arrow">→</div>
          <div class="a-pipeline-step is-done">Onset / offset</div>
          <div class="a-pipeline-arrow">→</div>
          <div class="a-pipeline-step is-done">Beat tracking</div>
          <div class="a-pipeline-arrow">→</div>
          <div class="a-pipeline-step is-done">Score generation</div>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.audio-page {
  padding-bottom: 24px;
}

.a-page-header {
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.a-page-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
}
.a-page-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}

.a-input-panel {
  max-width: 640px;
  margin: 24px auto;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 20px;
}

.a-mode-row {
  margin-bottom: 14px;
}

.a-dropzone {
  border: 1px dashed var(--border-strong);
  border-radius: var(--r-md);
  background: var(--bg-subtle);
}
.a-dropzone-inner {
  padding: 40px 24px;
  text-align: center;
}
.a-dropzone-title {
  font-size: 13px;
  color: var(--text);
  margin-bottom: 4px;
}
.a-dropzone-hint {
  font-size: 11px;
  color: var(--text-faint);
  font-family: var(--font-mono);
}

.a-file-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.a-file-name {
  font-size: 13px;
  color: var(--text);
}
.a-file-meta {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
  margin-top: 2px;
}

.a-demo-row {
  margin-top: 12px;
}

.a-record-panel {
  text-align: center;
  padding: 24px 0;
}
.a-record-btn {
  padding: 10px 28px;
  font-size: 14px;
  border-radius: var(--r-sm);
  border: 1px solid var(--danger);
  background: var(--bg);
  color: var(--danger);
  cursor: pointer;
  font-family: var(--font-ui);
  font-weight: 500;
}
.a-record-btn.is-recording {
  background: var(--danger);
  color: #fff;
}
.a-record-status {
  margin-top: 12px;
  font-size: 12px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

.a-analyze-row {
  margin-top: 16px;
  text-align: center;
}

.a-pipeline {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  margin-top: 16px;
  padding: 10px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.a-pipeline-step {
  font-size: 12px;
  padding: 4px 10px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg);
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.a-pipeline-step.is-active {
  border-color: var(--accent);
  color: var(--accent);
  background: var(--accent-soft);
}
.a-pipeline-step.is-done {
  border-color: var(--success);
  color: var(--success);
}
.a-pipeline-arrow {
  color: var(--text-faint);
  font-size: 12px;
}

/* Results */
.a-panel {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 14px;
  margin-bottom: 16px;
  background: var(--bg);
}
.a-panel-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
  flex-wrap: wrap;
  gap: 8px;
}
.a-panel-meta {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}

.a-stats-row {
  display: flex;
  gap: 32px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
  flex-wrap: wrap;
}
.a-stat {
  min-width: 80px;
}
.a-stat-value {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin-top: 2px;
}

.a-playback {
  margin-bottom: 14px;
}
.a-playback-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.a-time {
  font-size: 12px;
  color: var(--text-muted);
  font-family: var(--font-mono);
  margin-left: auto;
}
.a-slider {
  margin: 0 4px;
}

.a-waveform {
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
  padding: 8px;
}
.a-waveform-svg {
  display: block;
}
.a-wave-bar {
  cursor: pointer;
}
.a-wave-bar.is-high {
  fill: #2f6b3a;
}
.a-wave-bar.is-mid {
  fill: #8a6a2f;
}
.a-wave-bar.is-low {
  fill: #8a2f2f;
}
.a-wave-bar.is-current {
  stroke: #1f3a5f;
  stroke-width: 2;
}

.a-legend {
  display: flex;
  gap: 16px;
  margin-top: 8px;
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
  flex-wrap: wrap;
}
.a-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.a-legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 2px;
  display: inline-block;
}
.a-legend-dot.is-high {
  background: #2f6b3a;
}
.a-legend-dot.is-mid {
  background: #8a6a2f;
}
.a-legend-dot.is-low {
  background: #8a2f2f;
}

/* Jianpu draft */
.a-jianpu-row {
  display: flex;
  flex-wrap: wrap;
  gap: 2px;
  justify-content: center;
  margin-bottom: 12px;
}
.a-jianpu-cell {
  position: relative;
  padding: 14px 10px 16px;
  min-width: 34px;
  text-align: center;
  border: 1px solid transparent;
  border-radius: var(--r-sm);
  cursor: pointer;
  transition: background-color 0.12s;
}
.a-jianpu-cell:hover {
  background: var(--bg-subtle);
}
.a-jianpu-cell.is-selected {
  background: var(--accent-soft);
  border-color: var(--accent-border);
}
.a-jianpu-cell.is-low-confidence {
  border-style: dashed;
  border-color: var(--warning);
}

.a-jianpu-num {
  font-family: "Songti SC", "SimSun", serif;
  font-size: 18px;
  font-weight: 600;
  line-height: 1;
  color: var(--text);
}
.a-jianpu-dur {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 2px;
}
.a-jianpu-warn {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 13px;
  height: 13px;
  border-radius: 50%;
  background: var(--warning);
  color: #fff;
  font-size: 9px;
  line-height: 13px;
  text-align: center;
}
.a-jianpu-bar {
  position: absolute;
  right: 0;
  top: 10px;
  bottom: 10px;
  width: 1px;
  background: var(--border-strong);
}

.a-note-box {
  font-size: 12px;
  color: var(--text-muted);
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 10px 12px;
  line-height: 1.6;
}
.a-note-warn {
  color: var(--warning);
  font-weight: 600;
}
</style>
