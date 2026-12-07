<template>
  <div class="user-center">
    <div class="profile-header">
      <h2>用户中心</h2>
      <button v-if="!isEditing && isLoggedIn" @click="startEditing" class="btn btn-secondary">
        编辑资料
      </button>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    
    <div v-else-if="error" class="error-message">{{ error }}</div>
    
    <div v-else class="profile-content">
      <!-- 游客模式 -->
      <div v-if="!isLoggedIn" class="guest-profile card">
        <div class="guest-info">
          <h3>你好，游客</h3>
          <p class="guest-tip">您当前正在以游客身份浏览系统</p>
          <div class="guest-actions">
            <p>想要获得完整功能？</p>
            <div class="action-buttons">
              <router-link to="/login" class="btn btn-primary">登录账号</router-link>
              <router-link 
                to="/login" 
                @click="$router.push({ path: '/login', query: { mode: 'register' }})" 
                class="btn btn-secondary"
              >
                注册账号
              </router-link>
            </div>
          </div>
        </div>
      </div>

      <!-- 用户资料 -->
      <template v-else>
        <!-- 查看模式 -->
        <div v-if="!isEditing" class="profile-view card">
          <div class="info-section">
            <h3>基本信息</h3>
            <div class="info-grid">
              <div class="info-item">
                <label>账户</label>
                <span>{{ user.username }}</span>
              </div>
              <div class="info-item">
                <label>名字</label>
                <span>{{ user.nickname }}</span>
              </div>
              <div class="info-item">
                <label>邮箱</label>
                <span>{{ user.email }}</span>
              </div>
              <div class="info-item">
                <label>角色</label>
                <span>{{ user.role === 'admin' ? '管理员' : '普通用户' }}</span>
              </div>
              <div class="info-item">
                <label>注册时间</label>
                <span>{{ formatDate(user.created_at) }}</span>
              </div>
            </div>
          </div>

          <div v-if="user.role === 'admin'" class="preferences-section">
            <h3>偏好系数</h3>
            <div class="preferences-grid">
              <div class="preference-item" v-for="(value, key) in user.preferences" :key="key">
                <label>{{ getPreferenceName(key) }}</label>
                <div class="preference-value">
                  <div class="preference-bar" :style="{ width: (value - 0.5) * 100 + 'px', backgroundColor: getPreferenceColor(value) }"></div>
                  <span>{{ value.toFixed(2) }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 编辑模式 -->
        <div v-else class="profile-edit card">
          <form @submit.prevent="handleSubmit" class="edit-form">
            <div class="form-section">
              <h3>基本信息</h3>
              <div class="form-group">
                <label for="username">账户</label>
                <input
                  type="text"
                  id="username"
                  v-model="editForm.username"
                  class="form-control"
                  disabled
                />
              </div>
              <div class="form-group">
                <label for="nickname">名字</label>
                <input
                  type="text"
                  id="nickname"
                  v-model="editForm.nickname"
                  class="form-control"
                  required
                />
              </div>
              <div class="form-group">
                <label for="email">邮箱</label>
                <input
                  type="email"
                  id="email"
                  v-model="editForm.email"
                  class="form-control"
                  disabled
                />
              </div>
              <div class="form-group">
                <label for="currentPassword">当前密码</label>
                <input
                  type="password"
                  id="currentPassword"
                  v-model="editForm.currentPassword"
                  class="form-control"
                  placeholder="修改密码需要验证当前密码"
                />
              </div>
              <div class="form-group">
                <label for="newPassword">新密码</label>
                <input
                  type="password"
                  id="newPassword"
                  v-model="editForm.newPassword"
                  class="form-control"
                  placeholder="留空表示不修改密码"
                />
              </div>
              <div class="form-group">
                <label for="confirmPassword">确认新密码</label>
                <input
                  type="password"
                  id="confirmPassword"
                  v-model="editForm.confirmPassword"
                  class="form-control"
                  placeholder="请再次输入新密码"
                />
              </div>
            </div>

            <div v-if="user.role === 'admin'" class="form-section">
              <h3>偏好系数</h3>
              <div class="preferences-grid">
                <div class="form-group" v-for="(value, key) in editForm.preferences" :key="key">
                  <label :for="key">{{ getPreferenceName(key) }}</label>
                  <input
                    type="range"
                    :id="key"
                    v-model.number="editForm.preferences[key]"
                    :min="0.5"
                    :max="1.5"
                    step="0.01"
                    class="form-control"
                  />
                  <span class="range-value">{{ value.toFixed(2) }}</span>
                </div>
              </div>
            </div>

            <div class="form-actions">
              <button type="submit" class="btn" :disabled="saving">
                {{ saving ? '保存中...' : '保存' }}
              </button>
              <button type="button" class="btn btn-secondary" @click="cancelEdit">
                取消
              </button>
            </div>
          </form>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, computed } from 'vue'
import { useUserStore } from '../store/user'
import { storeToRefs } from 'pinia'
import http from '../api/http'
import { ElMessage } from 'element-plus'

const userStore = useUserStore()
const { user, isLoggedIn } = storeToRefs(userStore)
const loading = ref(false)
const error = ref('')
const isEditing = ref(false)
const saving = ref(false)

const editForm = reactive({
  username: '',
  nickname: '',
  email: '',
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
  preferences: {
    yueqi: 1.0,
    qinpu: 1.0,
    jifa: 1.0,
    zuopin: 1.0,
    heji: 1.0,
    jizai: 1.0,
    qinjia: 1.0,
    renwu: 1.0,
    tuanti: 1.0,
    faxingwu: 1.0
  }
})

const preferenceNames = {
  yueqi: '乐器',
  qinpu: '琴谱',
  jifa: '技法',
  zuopin: '作品',
  heji: '合集',
  jizai: '记载',
  qinjia: '琴家',
  renwu: '人物',
  tuanti: '团体',
  faxingwu: '发行物'
}

const formatDate = (dateString) => {
  if (!dateString) return ''
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

const getPreferenceName = (key) => {
  return preferenceNames[key] || key
}

const getPreferenceColor = (value) => {
  if (value < 0.8) return '#ff4444'
  if (value < 1.0) return '#ffbb33'
  if (value < 1.2) return '#00C851'
  return '#33b5e5'
}

const startEditing = () => {
  editForm.username = user.value.username
  editForm.nickname = user.value.nickname
  editForm.email = user.value.email
  editForm.currentPassword = ''
  editForm.newPassword = ''
  editForm.confirmPassword = ''
  
  if (user.value.preferences) {
    Object.keys(editForm.preferences).forEach(key => {
      editForm.preferences[key] = user.value.preferences[key]
    })
  }
  
  isEditing.value = true
}

const cancelEdit = () => {
  isEditing.value = false
  error.value = ''
}

const handleSubmit = async () => {
  try {
    saving.value = true
    error.value = ''
    
    const response = await http.put('/user/profile', {
      password: editForm.currentPassword,
      newPassword: editForm.newPassword,
      checkPassword: editForm.confirmPassword,
      preferences: editForm.preferences,
      nickname: editForm.nickname
    })
    if (response.data.status === 200) {
      userStore.user = response.data.user
      isEditing.value = false
      ElMessage.success('更新成功')
    } else {
      ElMessage.error(response.data.message || '更新失败')
    }
  } catch (e) {
    if (e.response && e.response.data) {
      ElMessage.error(e.response.data.message || '更新失败')
    } else {
      ElMessage.error(e.message || '更新失败')
    }
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  if (isLoggedIn.value) {
    try {
      loading.value = true
      const response = await http.get('/user/profile')
      if (response.data && response.data.user) {
        Object.assign(user.value, response.data.user)
      } else {
        throw new Error('返回数据格式错误')
      }
    } catch (e) {
      ElMessage.error('获取用户信息失败：' + (e.response?.data?.message || e.message || '未知错误'))
    } finally {
      loading.value = false
    }
  }
})
</script>

<style scoped>
.user-center {
  max-width: 800px;
  margin: 0 auto;
  padding: 2rem;
}

.profile-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 2rem;
}

.profile-header h2 {
  margin: 0;
  color: #2c3e50;
}

.card {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 2rem;
  margin-bottom: 1rem;
}

.info-section,
.preferences-section,
.form-section {
  margin-bottom: 2rem;
}

.info-section h3,
.preferences-section h3,
.form-section h3 {
  color: #2c3e50;
  margin-bottom: 1rem;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
}

.info-item {
  display: flex;
  flex-direction: column;
}

.info-item label {
  color: #666;
  font-size: 0.9rem;
  margin-bottom: 0.25rem;
}

.preferences-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1rem;
}

.preference-item {
  display: flex;
  flex-direction: column;
}

.preference-value {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.preference-bar {
  height: 8px;
  border-radius: 4px;
  transition: all 0.3s;
}

.form-group {
  margin-bottom: 1rem;
}

.form-group label {
  display: block;
  margin-bottom: 0.5rem;
  color: #666;
}

.form-control {
  width: 100%;
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 4px;
}

input[type="range"] {
  width: 100%;
}

.range-value {
  font-size: 0.9rem;
  color: #666;
}

.form-actions {
  display: flex;
  gap: 1rem;
  justify-content: flex-end;
  margin-top: 2rem;
}

.btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary {
  background-color: #2196F3;
  color: white;
}

.btn-secondary {
  background-color: #e0e0e0;
  color: #333;
}

.btn:hover:not(:disabled) {
  opacity: 0.9;
}

.btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.error-message {
  color: #dc3545;
  text-align: center;
  margin: 1rem 0;
}

.loading {
  text-align: center;
  padding: 2rem;
  color: #666;
}

.guest-profile {
  text-align: center;
}

.guest-tip {
  color: #666;
  margin: 1rem 0;
}

.guest-actions {
  margin-top: 2rem;
}

.action-buttons {
  display: flex;
  gap: 1rem;
  justify-content: center;
  margin-top: 1rem;
}
</style> 