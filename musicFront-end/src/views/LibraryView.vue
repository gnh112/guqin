<script setup>
import { ref, reactive, computed, onMounted } from "vue";
import { useRouter } from "vue-router";
import { ElMessage } from "element-plus";
import { fetchAllPieces } from "@/api/piece.js";
import request from "@/api/request";

const router = useRouter();

const CATEGORIES = [
  { key: "all", label: "All" },
  { key: "山水", label: "Landscape" },
  { key: "花木", label: "Flora" },
  { key: "送别", label: "Farewell" },
  { key: "自然", label: "Nature" },
  { key: "人物", label: "Figures" },
  { key: "边塞", label: "Frontier" },
  { key: "叙事", label: "Narrative" },
  { key: "修身", label: "Self-cultivation" },
];

const DIFFICULTY_OPTIONS = [
  { value: 1, label: "Beginner" },
  { value: 2, label: "Elementary" },
  { value: 3, label: "Intermediate" },
  { value: 4, label: "Advanced" },
  { value: 5, label: "Expert" },
];

const searchQuery = ref("");
const activeCategory = ref("all");
const sortBy = ref("title");
const viewMode = ref("grid");
const selectedPiece = ref(null);
const detailVisible = ref(false);
const PIECES = ref([]);
const loading = ref(false);

const favorites = ref(new Set());

function loadFavoritesFromStorage() {
  try {
    const stored = localStorage.getItem("guqin_favorites");
    if (stored) {
      const arr = JSON.parse(stored);
      if (Array.isArray(arr)) favorites.value = new Set(arr);
    }
  } catch (e) {
    console.error("Failed to load favorites:", e);
  }
}

function saveFavoritesToStorage() {
  try {
    const arr = Array.from(favorites.value);
    localStorage.setItem("guqin_favorites", JSON.stringify(arr));
  } catch (e) {
    console.error("Failed to save favorites:", e);
  }
}

const uploadDialogVisible = ref(false);
const uploadSubmitting = ref(false);
const uploadFormRef = ref(null);
const uploadForm = reactive({
  title: "",
  author: "",
  dynasty: "",
  category: "",
  difficulty: 3,
  tags: "",
  description: "",
  audioFile: null,
});

const uploadRules = {
  title: [{ required: true, message: "Please enter title", trigger: "blur" }],
  author: [{ required: true, message: "Please enter author", trigger: "blur" }],
  category: [
    { required: true, message: "Please select category", trigger: "change" },
  ],
  difficulty: [
    { required: true, message: "Please select difficulty", trigger: "change" },
  ],
};

onMounted(async () => {
  loadFavoritesFromStorage();
  loading.value = true;
  try {
    const res = await fetchAllPieces();
    if (res.code === 200 && res.data) {
      PIECES.value = res.data.map((p) => ({
        ...p,
        id: p.pieceId,
        tags: p.tags ? p.tags.split(",") : [],
        versions: p.versions || [],
      }));
    }
  } catch (e) {
    console.error("Failed to load pieces:", e);
  } finally {
    loading.value = false;
  }
});

const filteredPieces = computed(() => {
  let list = [...PIECES.value];
  if (activeCategory.value !== "all")
    list = list.filter((p) => p.category === activeCategory.value);
  if (searchQuery.value) {
    const q = searchQuery.value.toLowerCase();
    list = list.filter(
      (p) =>
        (p.title || "").includes(q) ||
        (p.author || "").includes(q) ||
        (p.dynasty || "").includes(q) ||
        (p.tags || []).some((t) => t.includes(q)) ||
        (p.description || "").includes(q),
    );
  }
  if (sortBy.value === "title")
    list.sort((a, b) => a.title.localeCompare(b.title, "zh"));
  else if (sortBy.value === "difficulty")
    list.sort((a, b) => a.difficulty - b.difficulty);
  else if (sortBy.value === "dynasty") {
    const order = ["先秦", "汉", "魏晋", "唐", "宋", "明", "清", "近代"];
    list.sort((a, b) => order.indexOf(a.dynasty) - order.indexOf(b.dynasty));
  }
  return list;
});

function toggleFavorite(id) {
  if (favorites.value.has(id)) favorites.value.delete(id);
  else favorites.value.add(id);
  favorites.value = new Set(favorites.value);
  saveFavoritesToStorage();
}

function openDetail(piece) {
  selectedPiece.value = piece;
  detailVisible.value = true;
}

function openInEditor(piece) {
  const editorData = {
    pieceId: piece.id,
    title: piece.title,
    tuning: piece.tuning,
    dynasty: piece.dynasty,
    author: piece.author,
  };
  sessionStorage.setItem("editorPieceData", JSON.stringify(editorData));
  detailVisible.value = false;
  router.push("/editor?from=library");
}

function playDemo(piece) {
  if (piece.audioUrl) {
    const audio = new Audio(piece.audioUrl);
    audio.play().catch(() => {
      ElMessage.warning(
        "Audio playback failed. Check browser autoplay policies.",
      );
    });
    ElMessage.success("Playing: " + piece.title);
  } else {
    ElMessage.info("No demo audio available.");
  }
}

function getDifficultyLabel(level) {
  const labels = [
    "",
    "Beginner",
    "Elementary",
    "Intermediate",
    "Advanced",
    "Expert",
  ];
  return labels[level] || "";
}

function showUploadDialog() {
  uploadForm.title = "";
  uploadForm.author = "";
  uploadForm.dynasty = "";
  uploadForm.category = "";
  uploadForm.difficulty = 3;
  uploadForm.tags = "";
  uploadForm.description = "";
  uploadForm.audioFile = null;
  uploadDialogVisible.value = true;
}

function handleAudioChange(file) {
  uploadForm.audioFile = file.raw;
}
function handleAudioRemove() {
  uploadForm.audioFile = null;
}

async function submitUpload() {
  if (uploadFormRef.value) {
    try {
      await uploadFormRef.value.validate();
    } catch (e) {
      return;
    }
  }
  uploadSubmitting.value = true;
  try {
    const payload = {
      title: uploadForm.title,
      author: uploadForm.author,
      dynasty: uploadForm.dynasty,
      category: uploadForm.category,
      difficulty: uploadForm.difficulty,
      tags: uploadForm.tags,
      description: uploadForm.description,
    };
    const res = await request("/piece", { method: "POST", data: payload });
    if (res.code === 200) {
      ElMessage.success("Upload successful");
      uploadDialogVisible.value = false;
      if (res.data) {
        PIECES.value.push({
          ...res.data,
          id: res.data.pieceId,
          tags: res.data.tags
            ? res.data.tags.split(",")
            : uploadForm.tags
                .split(",")
                .map((t) => t.trim())
                .filter(Boolean),
          versions: res.data.versions || [],
        });
      }
    } else {
      ElMessage.error(res.message || "Upload failed");
    }
  } catch (e) {
    console.error("Upload error:", e);
    ElMessage.error("Upload failed. Please check your network connection.");
  } finally {
    uploadSubmitting.value = false;
  }
}
</script>

<template>
  <div class="library-page">
    <header class="l-page-header">
      <div>
        <h1 class="l-page-title">Piece Library</h1>
        <p class="l-page-sub">
          Searchable corpus with versions, difficulty, and linked audio
        </p>
      </div>
    </header>

    <section class="l-toolbar">
      <el-input
        v-model="searchQuery"
        placeholder="Search title, author, dynasty…"
        clearable
        size="small"
        style="max-width: 280px"
      />

      <el-select v-model="sortBy" size="small" style="width: 140px">
        <el-option label="Sort by title" value="title" />
        <el-option label="Sort by difficulty" value="difficulty" />
        <el-option label="Sort by dynasty" value="dynasty" />
      </el-select>

      <div class="l-toolbar-spacer" />

      <el-radio-group v-model="viewMode" size="small">
        <el-radio-button value="grid">Grid</el-radio-button>
        <el-radio-button value="list">List</el-radio-button>
      </el-radio-group>

      <button
        class="academic-btn academic-btn-primary academic-btn-sm"
        @click="showUploadDialog"
      >
        + Upload
      </button>
    </section>

    <div class="l-body">
      <aside class="l-sidebar">
        <div class="academic-label l-sidebar-label">Categories</div>
        <nav class="l-cat-list">
          <button
            v-for="cat in CATEGORIES"
            :key="cat.key"
            class="l-cat-item"
            :class="{ active: activeCategory === cat.key }"
            @click="activeCategory = cat.key"
          >
            {{ cat.label }}
          </button>
        </nav>
        <div class="l-sidebar-stat">
          <div class="l-sidebar-stat-value">{{ PIECES.length }}</div>
          <div class="l-sidebar-stat-label">Pieces total</div>
        </div>
      </aside>

      <div class="l-content">
        <div class="l-count">
          Showing <b>{{ filteredPieces.length }}</b> pieces
        </div>

        <!-- Loading skeleton -->
        <div v-if="loading" class="l-grid">
          <div v-for="i in 6" :key="i" class="l-skeleton-card">
            <div class="l-skeleton-cover" />
            <div class="l-skeleton-body">
              <div class="l-skeleton-line" style="width: 60%" />
              <div class="l-skeleton-line" style="width: 40%" />
            </div>
          </div>
        </div>

        <!-- Empty -->
        <div v-else-if="filteredPieces.length === 0" class="l-empty">
          No pieces match the current filter. Try a different keyword or
          category.
        </div>

        <!-- Grid -->
        <div v-else-if="viewMode === 'grid'" class="l-grid">
          <article
            v-for="piece in filteredPieces"
            :key="piece.id"
            class="l-card"
            @click="openDetail(piece)"
          >
            <div class="l-card-cover">
              <div class="l-card-cover-glyph guqin-glyph">
                {{ piece.title.slice(0, 2) }}
              </div>
              <button
                class="l-fav"
                :class="{ 'is-fav': favorites.has(piece.id) }"
                @click.stop="toggleFavorite(piece.id)"
                :aria-label="
                  favorites.has(piece.id)
                    ? 'Remove from favorites'
                    : 'Add to favorites'
                "
              >
                {{ favorites.has(piece.id) ? "★" : "☆" }}
              </button>
            </div>
            <div class="l-card-body">
              <div class="l-card-title">{{ piece.title }}</div>
              <div class="l-card-meta">
                {{ piece.dynasty }} · {{ piece.author }}
              </div>
              <div class="l-card-foot">
                <span class="l-difficulty">{{
                  getDifficultyLabel(piece.difficulty)
                }}</span>
                <span class="l-card-duration">{{ piece.duration }}</span>
              </div>
            </div>
          </article>
        </div>

        <!-- List -->
        <div v-else class="l-list">
          <div
            v-for="piece in filteredPieces"
            :key="piece.id"
            class="l-row"
            @click="openDetail(piece)"
          >
            <div class="l-row-cover guqin-glyph">{{ piece.title[0] }}</div>
            <div class="l-row-main">
              <div class="l-row-title">{{ piece.title }}</div>
              <div class="l-row-meta">
                {{ piece.dynasty }} · {{ piece.author }} · {{ piece.tuning }}
              </div>
            </div>
            <div class="l-row-right">
              <span class="l-difficulty">{{
                getDifficultyLabel(piece.difficulty)
              }}</span>
              <span class="l-row-duration">{{ piece.duration }}</span>
              <span class="l-row-versions"
                >{{ piece.versions.length }} versions</span
              >
            </div>
            <button
              class="l-fav l-fav-row"
              :class="{ 'is-fav': favorites.has(piece.id) }"
              @click.stop="toggleFavorite(piece.id)"
              :aria-label="
                favorites.has(piece.id)
                  ? 'Remove from favorites'
                  : 'Add to favorites'
              "
            >
              {{ favorites.has(piece.id) ? "★" : "☆" }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Detail drawer -->
    <el-drawer
      v-model="detailVisible"
      :title="selectedPiece?.title"
      size="480px"
      direction="rtl"
    >
      <template v-if="selectedPiece">
        <div class="l-detail-cover">
          <div class="l-detail-cover-glyph guqin-glyph">
            {{ selectedPiece.title }}
          </div>
        </div>

        <dl class="k-kv">
          <div class="k-kv-row">
            <dt>Dynasty</dt>
            <dd>{{ selectedPiece.dynasty }}</dd>
          </div>
          <div class="k-kv-row">
            <dt>Author</dt>
            <dd>{{ selectedPiece.author }}</dd>
          </div>
          <div class="k-kv-row">
            <dt>Tuning</dt>
            <dd>{{ selectedPiece.tuning }}</dd>
          </div>
          <div class="k-kv-row">
            <dt>Duration</dt>
            <dd>{{ selectedPiece.duration }}</dd>
          </div>
          <div class="k-kv-row">
            <dt>Category</dt>
            <dd>{{ selectedPiece.category }}</dd>
          </div>
          <div class="k-kv-row">
            <dt>Tags</dt>
            <dd>
              <el-tag
                v-for="tag in selectedPiece.tags"
                :key="tag"
                size="small"
                class="l-tag"
                >{{ tag }}</el-tag
              >
            </dd>
          </div>
          <div class="k-kv-row">
            <dt>Difficulty</dt>
            <dd>{{ getDifficultyLabel(selectedPiece.difficulty) }}</dd>
          </div>
        </dl>

        <div class="l-detail-section">
          <div class="academic-label">Description</div>
          <p class="l-detail-desc">{{ selectedPiece.description }}</p>
        </div>

        <div class="l-detail-section">
          <div class="academic-label">Versions</div>
          <div class="l-versions">
            <div
              v-for="ver in selectedPiece.versions"
              :key="ver.versionName || ver.name"
              class="l-version-row"
            >
              <div>
                <div class="l-version-name">
                  {{ ver.versionName || ver.name }}
                </div>
                <div class="l-version-meta">
                  {{ ver.school && ver.school !== "—" ? ver.school : "" }}
                  {{
                    (ver.publishYear || ver.year) &&
                    (ver.publishYear || ver.year) !== "—"
                      ? " · " + (ver.publishYear || ver.year)
                      : ""
                  }}
                </div>
              </div>
              <button class="academic-btn academic-btn-sm">View</button>
            </div>
          </div>
        </div>

        <div class="l-detail-actions">
          <button
            class="academic-btn academic-btn-primary"
            @click="openInEditor(selectedPiece)"
          >
            Open in Editor
          </button>
          <button class="academic-btn" @click="playDemo(selectedPiece)">
            Play demo
          </button>
          <button
            class="academic-btn"
            :class="{ 'is-danger': favorites.has(selectedPiece.id) }"
            @click="toggleFavorite(selectedPiece.id)"
          >
            {{ favorites.has(selectedPiece.id) ? "★ Favorited" : "☆ Favorite" }}
          </button>
        </div>
      </template>
    </el-drawer>

    <!-- Upload dialog -->
    <el-dialog
      v-model="uploadDialogVisible"
      title="Upload piece"
      width="520px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form
        ref="uploadFormRef"
        :model="uploadForm"
        :rules="uploadRules"
        label-width="90px"
      >
        <el-form-item label="Title" prop="title">
          <el-input v-model="uploadForm.title" maxlength="50" show-word-limit />
        </el-form-item>
        <el-form-item label="Author" prop="author">
          <el-input v-model="uploadForm.author" maxlength="30" />
        </el-form-item>
        <el-form-item label="Dynasty">
          <el-select
            v-model="uploadForm.dynasty"
            placeholder="Select"
            style="width: 100%"
          >
            <el-option
              v-for="d in [
                '先秦',
                '汉',
                '魏晋',
                '唐',
                '宋',
                '明',
                '清',
                '近代',
                '当代',
              ]"
              :key="d"
              :label="d"
              :value="d"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="Category" prop="category">
          <el-select
            v-model="uploadForm.category"
            placeholder="Select"
            style="width: 100%"
          >
            <el-option
              v-for="c in CATEGORIES.filter((x) => x.key !== 'all')"
              :key="c.key"
              :label="c.label"
              :value="c.key"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="Difficulty" prop="difficulty">
          <el-select v-model="uploadForm.difficulty" style="width: 200px">
            <el-option
              v-for="o in DIFFICULTY_OPTIONS"
              :key="o.value"
              :label="o.label"
              :value="o.value"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="Tags">
          <el-input v-model="uploadForm.tags" placeholder="Comma-separated" />
        </el-form-item>
        <el-form-item label="Description">
          <el-input
            v-model="uploadForm.description"
            type="textarea"
            :rows="3"
            maxlength="500"
            show-word-limit
          />
        </el-form-item>
        <el-form-item label="Audio">
          <el-upload
            action="#"
            :auto-upload="false"
            :limit="1"
            accept="audio/*"
            :on-change="handleAudioChange"
            :on-remove="handleAudioRemove"
          >
            <button class="academic-btn academic-btn-sm">Choose file</button>
            <template #tip>
              <div class="l-upload-tip">mp3 / wav / flac, ≤ 50 MB</div>
            </template>
          </el-upload>
        </el-form-item>
      </el-form>

      <template #footer>
        <div class="l-dialog-footer">
          <button class="academic-btn" @click="uploadDialogVisible = false">
            Cancel
          </button>
          <button
            class="academic-btn academic-btn-primary"
            :disabled="uploadSubmitting"
            @click="submitUpload"
          >
            {{ uploadSubmitting ? "Uploading…" : "Submit" }}
          </button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.library-page {
  padding-bottom: 24px;
}

.l-page-header {
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.l-page-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
}
.l-page-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}

.l-toolbar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg-subtle);
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.l-toolbar-spacer {
  flex: 1;
}

.l-body {
  display: flex;
  gap: 16px;
}

.l-sidebar {
  width: 160px;
  flex-shrink: 0;
}
.l-sidebar-label {
  margin-bottom: 8px;
}
.l-cat-list {
  display: flex;
  flex-direction: column;
  gap: 1px;
}
.l-cat-item {
  display: block;
  width: 100%;
  text-align: left;
  padding: 6px 10px;
  font-size: 13px;
  color: var(--text-muted);
  background: none;
  border: none;
  border-radius: var(--r-sm);
  cursor: pointer;
  font-family: var(--font-ui);
  transition:
    background-color 0.12s,
    color 0.12s;
}
.l-cat-item:hover {
  background: var(--bg-subtle);
  color: var(--text);
}
.l-cat-item.active {
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 600;
}

.l-sidebar-stat {
  margin-top: 20px;
  padding: 10px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  text-align: center;
  background: var(--bg-subtle);
}
.l-sidebar-stat-value {
  font-family: var(--font-serif);
  font-size: 22px;
  font-weight: 600;
  line-height: 1;
}
.l-sidebar-stat-label {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
  font-family: var(--font-mono);
}

.l-content {
  flex: 1;
  min-width: 0;
}
.l-count {
  font-size: 12px;
  color: var(--text-muted);
  margin-bottom: 12px;
  font-family: var(--font-mono);
}

/* Grid */
.l-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 12px;
}

.l-card {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  cursor: pointer;
  overflow: hidden;
  transition: border-color 0.12s;
}
.l-card:hover {
  border-color: var(--border-strong);
}

.l-card-cover {
  position: relative;
  height: 80px;
  background: var(--bg-subtle);
  display: flex;
  align-items: center;
  justify-content: center;
  border-bottom: 1px solid var(--border);
}
.l-card-cover-glyph {
  font-size: 30px;
  opacity: 0.4;
}

.l-fav {
  position: absolute;
  top: 6px;
  right: 6px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bg);
  border: 1px solid var(--border);
  color: var(--text-muted);
  cursor: pointer;
  font-size: 13px;
  line-height: 1;
  display: flex;
  align-items: center;
  justify-content: center;
}
.l-fav.is-fav {
  color: var(--warning);
  border-color: var(--warning);
}

.l-card-body {
  padding: 10px 12px;
}
.l-card-title {
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 3px;
}
.l-card-meta {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
  margin-bottom: 8px;
}
.l-card-foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 11px;
  font-family: var(--font-mono);
}
.l-difficulty {
  color: var(--text-muted);
  border: 1px solid var(--border);
  border-radius: 2px;
  padding: 1px 6px;
  font-size: 10px;
}
.l-card-duration {
  color: var(--text-muted);
}

/* List */
.l-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.l-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  cursor: pointer;
  background: var(--bg);
  transition: border-color 0.12s;
}
.l-row:hover {
  border-color: var(--border-strong);
}
.l-row-cover {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  font-size: 16px;
}
.l-row-main {
  flex: 1;
  min-width: 0;
}
.l-row-title {
  font-size: 13px;
  font-weight: 600;
  margin-bottom: 2px;
}
.l-row-meta {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.l-row-right {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
}
.l-fav-row {
  position: static;
}

/* Skeleton / empty */
.l-skeleton-card {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  overflow: hidden;
  background: var(--bg);
}
.l-skeleton-cover {
  height: 80px;
  background: var(--bg-subtle);
  animation: l-pulse 1.4s ease-in-out infinite;
}
.l-skeleton-body {
  padding: 12px;
}
.l-skeleton-line {
  height: 10px;
  background: var(--bg-subtle);
  border-radius: 2px;
  margin-bottom: 8px;
  animation: l-pulse 1.4s ease-in-out infinite;
}
@keyframes l-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.l-empty {
  text-align: center;
  padding: 40px 20px;
  color: var(--text-muted);
  font-size: 13px;
  border: 1px dashed var(--border);
  border-radius: var(--r-md);
  font-family: var(--font-mono);
}

/* Detail */
.l-detail-cover {
  height: 80px;
  background: var(--bg-subtle);
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  margin-bottom: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.l-detail-cover-glyph {
  font-size: 30px;
  opacity: 0.4;
}

.k-kv {
  margin: 0 0 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.k-kv-row {
  display: grid;
  grid-template-columns: 90px 1fr;
  gap: 8px;
  align-items: baseline;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
  font-size: 13px;
}
.k-kv-row:last-child {
  border-bottom: none;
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

.l-tag {
  margin-right: 4px;
}

.l-detail-section {
  margin-bottom: 16px;
}
.l-detail-desc {
  font-size: 13px;
  color: var(--text);
  line-height: 1.65;
  margin: 6px 0 0;
}

.l-versions {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 6px;
}
.l-version-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  background: var(--bg-subtle);
}
.l-version-name {
  font-size: 13px;
  font-weight: 600;
}
.l-version-meta {
  font-size: 11px;
  color: var(--text-muted);
  font-family: var(--font-mono);
  margin-top: 2px;
}

.l-detail-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
}

.l-upload-tip {
  font-size: 11px;
  color: var(--text-muted);
  margin-top: 4px;
  font-family: var(--font-mono);
}

.l-dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 900px) {
  .l-sidebar {
    display: none;
  }
}
</style>
