<script setup>
import { useUserStore } from './store/user'
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import { computed, ref, onMounted } from 'vue'

const router = useRouter()
const userStore = useUserStore()
const { isLoggedIn, user } = storeToRefs(userStore)

const isGuest = computed(() => !isLoggedIn.value)
const isNavbarCollapsed = ref(false)

// 在组件挂载时初始化store
onMounted(async () => {
    await userStore.initializeStore()
})

const toggleNavbar = () => {
    isNavbarCollapsed.value = !isNavbarCollapsed.value
}

const handleLogout = async () => {
    await userStore.logout()
    router.push('/login')
}
</script>

<template>
  <div class="app" :class="{ 'navbar-collapsed': isNavbarCollapsed }">
    <nav class="navbar">
      <div class="container">
        <div class="navbar-left">
          <button class="toggle-btn" @click="toggleNavbar">
            <span class="toggle-icon" :class="{ 'collapsed': isNavbarCollapsed }"></span>
          </button>
          <router-link to="/" class="logo">GQ System</router-link>
        </div>
        <div class="nav-links" :class="{ 'collapsed': isNavbarCollapsed }">
          <router-link to="/" class="nav-link">首页</router-link>
          <router-link to="/user" class="nav-link">个人中心</router-link>
          <router-link to="/admin" class="nav-link" v-if="isLoggedIn && user?.isAdmin">后台管理</router-link>
          <router-link to="/graph-manager" class="nav-link" v-if="isLoggedIn && user?.isAdmin">图谱管理</router-link>
          <template v-if="!isLoggedIn">
            <router-link to="/login" class="nav-link">登录</router-link>
          </template>
          <a href="#" @click.prevent="handleLogout" v-else class="nav-link">登出</a>
        </div>
      </div>
    </nav>

    <div class="router-view-container">
      <main class="container" :class="{ 'graph-page': $route.name === 'KnowledgeGraph' }">
        <router-view></router-view>
      </main>
    </div>
  </div>
</template>

<style>
html, body {
  margin: 0;
  padding: 0;
  overflow-x: hidden; /* 防止水平滚动 */
  width: 100%;
  height: 100%;
}

body {
  font-family: 'Arial', sans-serif;
  background-color: #f5f7fa;
  overflow: hidden; /* 防止body出现滚动条 */
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  transition: padding 0.3s ease;
  overflow: hidden; /* 防止app出现滚动条 */
  position: relative; /* 为绝对定位的元素创建上下文 */
}

.navbar {
  background-color: #fff;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  padding: 1rem 0;
  margin-bottom: 2rem;
  position: sticky;
  top: 0;
  z-index: 100;
  width: 100%;
  transition: all 0.3s ease;
}

.navbar .container {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 1rem;
  max-width: 1200px;
  margin: 0 auto;
}

.navbar-left {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.toggle-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border: none;
  background: transparent;
  cursor: pointer;
  padding: 0;
}

.toggle-icon {
  position: relative;
  width: 22px;
  height: 2px;
  background-color: #333;
  transition: all 0.3s ease;
}

.toggle-icon:before,
.toggle-icon:after {
  content: '';
  position: absolute;
  width: 22px;
  height: 2px;
  background-color: #333;
  transition: all 0.3s ease;
}

.toggle-icon:before {
  transform: translateY(-7px);
}

.toggle-icon:after {
  transform: translateY(7px);
}

.toggle-icon.collapsed {
  background-color: transparent;
}

.toggle-icon.collapsed:before {
  transform: rotate(45deg);
}

.toggle-icon.collapsed:after {
  transform: rotate(-45deg);
}

.logo {
  font-size: 1.5rem;
  font-weight: bold;
  color: #333;
  text-decoration: none;
}

.nav-links {
  display: flex;
  gap: 1rem;
  transition: all 0.3s ease;
}

.nav-links.collapsed {
  transform: translateX(-100%);
  opacity: 0;
  pointer-events: none;
}

.nav-link {
  color: #666;
  text-decoration: none;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  transition: all 0.3s;
}

.nav-link:hover {
  background-color: #f5f5f5;
  color: #333;
}

.router-link-active {
  color: #333;
  background-color: #f5f5f5;
}

.app.navbar-collapsed .navbar {
  height: 60px;
}

main {
  flex: 1;
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 1rem;
  box-sizing: border-box;
  overflow-y: auto; /* 只允许主容器出现垂直滚动条 */
  overflow-x: hidden; /* 防止水平滚动 */
  height: calc(100vh - 120px); /* 减去navbar高度 */
}

.container {
  width: 100%;
  max-width: 1200px;
  margin: 0 auto;
}

/* 特殊页面处理 */
.router-view-container {
  position: relative;
  width: 100%;
  height: calc(100vh - 120px);
}

/* 在知识图谱页面时为整体应用特殊样式 */
.app:has(.graph-page) {
  background-color: #f0f2f5; /* 稍微暗一点的背景，让居中内容更加突出 */
}

/* 知识图谱页面特定样式 */
main.graph-page {
  max-width: 90% !important; /* 调整为原来的90%宽度 */
  width: 90% !important;
  padding: 0 !important;
  margin: 0 auto !important; /* 使用auto使其水平居中 */
  height: calc(90vh - 70px) !important; /* 调整为原来的90%高度 */
  box-sizing: border-box !important;
  position: absolute !important; /* 使用绝对定位实现完全居中 */
  left: 50% !important;
  top: 50% !important; /* 向下调整一点 */
  transform: translate(-50%, -50%) !important;
  z-index: 10 !important; /* 确保在正确的层级 */
}

main.graph-page > .knowledge-graph-view {
  height: 100%;
  width: 100%;
  border-radius: 4px; /* 添加圆角 */
  overflow: hidden;
  box-shadow: 0 4px 15px rgba(0,0,0,0.1); /* 添加阴影强调居中效果 */
}

@media (max-width: 768px) {
  .nav-links {
    position: absolute;
    top: 100%;
    left: 0;
    width: 100%;
    background-color: #fff;
    flex-direction: column;
    padding: 1rem;
    box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    z-index: 99;
  }
  
  .toggle-btn {
    display: flex;
  }
}
</style>
