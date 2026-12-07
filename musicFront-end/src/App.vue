<script setup>
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

const route = useRoute();
const router = useRouter();

const menuItems = [
  { path: "/", name: "Overview" },
  { path: "/recognition", name: "Recognition" },
  { path: "/editor", name: "Editor" },
  { path: "/audio", name: "Audio" },
  { path: "/knowledge", name: "Knowledge" },
  { path: "/library", name: "Library" },
  { path: "/kg-search", name: "KG Search" },
];

const activeMenu = computed(() => route.path);

function navigateTo(path) {
  router.push(path);
}
</script>

<template>
  <div class="app-shell">
    <header class="app-header">
      <div class="app-header-inner">
        <div class="brand" @click="navigateTo('/')">
          <span class="brand-mark guqin-glyph">琴</span>
          <div class="brand-text">
            <div class="brand-title">GuqinTab</div>
            <div class="brand-sub">ICDE 2026 Demo</div>
          </div>
        </div>

        <nav class="top-nav" aria-label="Primary">
          <button
            v-for="item in menuItems"
            :key="item.path"
            class="top-nav-item"
            :class="{ active: activeMenu === item.path }"
            @click="navigateTo(item.path)"
          >
            {{ item.name }}
          </button>
        </nav>

        <div class="header-links">
          <a class="text-link" href="#" aria-label="Paper PDF">Paper</a>
          <a class="text-link" href="#" aria-label="Source code">Code</a>
          <a class="text-link" href="#" aria-label="Demo video">Video</a>
        </div>
      </div>
    </header>

    <main class="app-main">
      <router-view v-slot="{ Component }">
        <transition name="page-fade" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  background: var(--bg);
  color: var(--text);
}

.app-header {
  border-bottom: 1px solid var(--border);
  background: var(--bg);
  position: sticky;
  top: 0;
  z-index: 50;
}

.app-header-inner {
  max-width: 1280px;
  margin: 0 auto;
  padding: 0 32px;
  height: 56px;
  display: flex;
  align-items: center;
  gap: 28px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  user-select: none;
}

.brand-mark {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--text);
  border-radius: var(--r-sm);
  font-family: var(--font-guqin);
  font-size: 15px;
  color: var(--guqin-ink);
}

.brand-title {
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 0.1px;
  color: var(--text);
  line-height: 1.1;
}

.brand-sub {
  font-size: 10px;
  color: var(--text-faint);
  font-family: var(--font-mono);
  line-height: 1.2;
  margin-top: 1px;
}

.top-nav {
  display: flex;
  gap: 1px;
}

.top-nav-item {
  padding: 5px 11px;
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
.top-nav-item:hover {
  color: var(--text);
  background: var(--bg-subtle);
}
.top-nav-item.active {
  color: var(--text);
  background: var(--bg-subtle);
  font-weight: 600;
}

.header-links {
  margin-left: auto;
  display: flex;
  gap: 16px;
}

.text-link {
  font-size: 12px;
  color: var(--text-muted);
  text-decoration: none;
}
.text-link:hover {
  color: var(--accent);
  text-decoration: underline;
}

.app-main {
  max-width: 1280px;
  margin: 0 auto;
  padding: 24px 32px 48px;
}

.page-fade-enter-active,
.page-fade-leave-active {
  transition: opacity 0.15s ease;
}
.page-fade-enter-from,
.page-fade-leave-to {
  opacity: 0;
}

@media (max-width: 900px) {
  .app-header-inner {
    padding: 0 16px;
    gap: 16px;
  }
  .top-nav {
    overflow-x: auto;
    flex-wrap: nowrap;
  }
  .header-links {
    display: none;
  }
  .app-main {
    padding: 16px;
  }
}
</style>
