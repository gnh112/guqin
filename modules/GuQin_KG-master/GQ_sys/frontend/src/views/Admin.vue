<template>
  <div class="admin-dashboard">
    <h2>后台管理</h2>
    
    <div class="dashboard-nav card">
      <button 
        v-for="tab in tabs" 
        :key="tab.id"
        :class="['nav-btn', { active: currentTab === tab.id }]"
        @click="currentTab = tab.id"
      >
        {{ tab.name }}
      </button>
    </div>

    <!-- 用户管理 -->
    <div v-if="currentTab === 'users'" class="users-management">
      <div class="card">
        <div class="table-header">
          <h3>用户列表</h3>
          <div class="actions">
            <button class="btn btn-primary" @click="showCreateDialog = true">
              创建用户
            </button>
            <div class="search-box">
              <input 
                type="text" 
                v-model="searchQuery" 
                placeholder="搜索用户..." 
                class="form-control"
              >
            </div>
          </div>
        </div>

        <div v-if="loading" class="loading">加载中...</div>
        
        <div v-else-if="error" class="error-message">{{ error }}</div>
        
        <div v-else>
          <table class="users-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>账户</th>
                <th>用户名</th>
                <th>邮箱</th>
                <th>角色</th>
                <th>注册时间</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in filteredUsers" :key="user.id">
                <td>{{ user.id }}</td>
                <td>{{ user.username }}</td>
                <td>{{ user.nickname }}</td>
                <td>{{ user.email }}</td>
                <td>
                  <span :class="['role-badge', user.role]">
                    {{ user.role === 'admin' ? '管理员' : '普通用户' }}
                  </span>
                </td>
                <td>{{ formatDate(user.created_at) }}</td>
                <td>
                  <button 
                    class="btn btn-sm" 
                    @click="editUser(user)"
                  >编辑角色</button>
                  <button 
                    v-if="user.role !== 'admin'"
                    class="btn btn-sm btn-danger" 
                    @click="confirmDelete(user)"
                  >删除</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- 用户偏好系数 -->
    <div v-else-if="currentTab === 'preferences'" class="preferences-management">
      <div class="card">
        <div class="table-header">
          <h3>用户偏好系数</h3>
          <div class="filter-box">
            <select v-model="selectedPreference" class="form-control">
              <option value="">选择偏好系数</option>
              <option v-for="(name, key) in preferenceNames" :key="key" :value="key">
                {{ name }}
              </option>
            </select>
            <div v-if="selectedPreference" class="range-filter">
              <input 
                type="number" 
                v-model.number="preferenceRange.min" 
                class="form-control" 
                step="0.01"
                min="0.5"
                max="1.5"
                placeholder="最小值"
              >
              <span>-</span>
              <input 
                type="number" 
                v-model.number="preferenceRange.max" 
                class="form-control" 
                step="0.01"
                min="0.5"
                max="1.5"
                placeholder="最大值"
              >
            </div>
          </div>
        </div>

        <div v-if="loading" class="loading">加载中...</div>
        
        <div v-else-if="error" class="error-message">{{ error }}</div>
        
        <div v-else class="preferences-content">
          <table class="preferences-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>账户</th>
                <th>用户名</th>
                <th v-for="(name, key) in preferenceNames" :key="key" class="preference-header">
                  {{ name }}
                  <div class="preference-range">0.5 - 1.5</div>
                </th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="user in filteredPreferenceUsers" :key="user.id">
                <td>{{ user.id }}</td>
                <td>{{ user.username }}</td>
                <td>{{ user.nickname }}</td>
                <td 
                  v-for="(name, key) in preferenceNames" 
                  :key="key"
                  :class="{ highlighted: key === selectedPreference }"
                  class="preference-cell"
                >
                  <div class="preference-bar-container">
                    <div 
                      class="preference-bar" 
                      :style="{ 
                        width: ((user.preferences[key] - 0.5) / 1) * 100 + '%',
                        backgroundColor: getPreferenceColor(user.preferences[key])
                      }"
                    ></div>
                  </div>
                  <span class="preference-value">{{ user.preferences[key].toFixed(2) }}</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>


    <!-- 创建用户对话框 -->
    <div v-if="showCreateDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>创建用户</h3>
        <form @submit.prevent="handleCreateSubmit">
          <div class="form-group">
            <label>账户</label>
            <input type="text" v-model="createForm.username" class="form-control" required>
          </div>

          <div class="form-group">
            <label>用户名</label>
            <input type="text" v-model="createForm.nickname" class="form-control" required>
          </div>
          
          <div class="form-group">
            <label>邮箱</label>
            <input type="email" v-model="createForm.email" class="form-control" required>
          </div>
          
          <div class="form-group">
            <label>角色</label>
            <select v-model="createForm.role" class="form-control">
              <option value="user">普通用户</option>
              <option value="admin">管理员</option>
            </select>
          </div>
          
          <div class="form-group">
            <label>密码</label>
            <input type="password" v-model="createForm.password" class="form-control" required>
          </div>

          <div class="form-group">
            <label>确认密码</label>
            <input type="password" v-model="createForm.confirmPassword" class="form-control" required>
            <div class="error-tip" v-if="createPasswordMismatch">
              两次输入的密码不一致
            </div>
          </div>

          <div class="form-group">
            <label>管理员密码验证</label>
            <input type="password" v-model="createForm.adminPassword" class="form-control" required>
          </div>

          <div class="modal-actions">
            <button type="submit" class="btn" :disabled="saving || createPasswordMismatch">
              {{ saving ? '创建中...' : '创建' }}
            </button>
            <button type="button" class="btn btn-secondary" @click="closeCreateDialog">
              取消
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 编辑用户对话框 -->
    <div v-if="showEditDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>编辑用户角色</h3>
        <form @submit.prevent="handleEditSubmit">
          <div class="form-group">
            <label>用户名</label>
            <input type="text" v-model="editingUser.username" class="form-control" disabled>
          </div>
          
          <div class="form-group">
            <label>角色</label>
            <select v-model="editingUser.role" class="form-control">
              <option value="user">普通用户</option>
              <option value="admin">管理员</option>
            </select>
          </div>

          <div class="modal-actions">
            <button type="submit" class="btn" :disabled="saving">
              {{ saving ? '保存中...' : '保存' }}
            </button>
            <button type="button" class="btn btn-secondary" @click="closeEditDialog">
              取消
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 删除确认对话框 -->
    <div v-if="showDeleteDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>确认删除</h3>
        <p class="delete-warning">
          <i class="warning-icon">⚠️</i>
          此操作将永久删除用户 "{{ deletingUser?.username }}"，不可恢复！
        </p>
        <form @submit.prevent="handleDelete">
          <div class="form-group">
            <label>请输入要删除的账户进行确认</label>
            <input 
              type="text" 
              v-model="deleteConfirmUsername" 
              class="form-control"
              :placeholder="deletingUser?.username"
              required
            >
          </div>

          <div class="form-group">
            <label>管理员密码验证</label>
            <input 
              type="password" 
              v-model="deleteAdminPassword" 
              class="form-control"
              required
            >
          </div>

          <div class="modal-actions">
            <button 
              type="submit" 
              class="btn btn-danger" 
              :disabled="deleting || deleteConfirmUsername !== deletingUser?.username"
            >
              {{ deleting ? '删除中...' : '确认删除' }}
            </button>
            <button type="button" class="btn btn-secondary" @click="closeDeleteDialog">
              取消
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useUserStore } from '../store/user'
import http from '../api/http'

const userStore = useUserStore()
const currentUserId = computed(() => userStore.user?.id)

const tabs = [
  { id: 'users', name: '用户管理' },
  { id: 'preferences', name: '偏好查询' },
]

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

const currentTab = ref('users')
const users = ref([])
const loading = ref(false)
const error = ref('')
const searchQuery = ref('')
const showCreateDialog = ref(false)
const showEditDialog = ref(false)
const showDeleteDialog = ref(false)
const editingUser = ref(null)
const deletingUser = ref(null)
const saving = ref(false)
const deleting = ref(false)

const createForm = ref({
  username: '',
  nickname: '',
  email: '',
  password: '',
  confirmPassword: '',
  adminPassword: '',
  role: 'user'
})

const selectedPreference = ref('')
const preferenceRange = ref({
  min: null,
  max: null
})

const filteredUsers = computed(() => {
  if (!searchQuery.value) return users.value
  const query = searchQuery.value.toLowerCase()
  return users.value.filter(user => 
    user.username.toLowerCase().includes(query) ||
    user.email.toLowerCase().includes(query)
  )
})

const filteredPreferenceUsers = computed(() => {
  let filtered = users.value.filter(user => user.role !== 'admin')
  
  if (selectedPreference.value && preferenceRange.value.min != null && preferenceRange.value.max != null) {
    filtered = filtered.filter(user => {
      const value = user.preferences[selectedPreference.value]
      return value >= preferenceRange.value.min && value <= preferenceRange.value.max
    })
  }
  
  return filtered
})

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

const fetchUsers = async () => {
  try {
    loading.value = true
    const response = await http.get('/admin/users')
    if (response.data && response.data.users) {
      users.value = response.data.users
    } else {
      throw new Error('返回数据格式错误')
    }
  } catch (e) {
    error.value = '获取用户列表失败：' + (e.response?.data?.message || e.message || '未知错误')
    users.value = []
  } finally {
    loading.value = false
  }
}

const createPasswordMismatch = computed(() => {
  return createForm.value.password && createForm.value.password !== createForm.value.confirmPassword
})

const deleteConfirmUsername = ref('')
const deleteAdminPassword = ref('')

const closeCreateDialog = () => {
  showCreateDialog.value = false
  createForm.value = {
    username: '',
    nickname: '',
    email: '',
    password: '',
    confirmPassword: '',
    adminPassword: '',
    role: 'user'
  }
}

const handleCreateSubmit = async () => {
  if (createPasswordMismatch.value) {
    error.value = '两次输入的密码不一致'
    return
  }

  try {
    saving.value = true
    const response = await http.post('/admin/users', {
      username: createForm.value.username,
      nickname: createForm.value.nickname,
      email: createForm.value.email,
      password: createForm.value.password,
      role: createForm.value.role,
      adminPassword: createForm.value.adminPassword
    })
    if (response.user) {
      users.value.push(response.user)
      closeCreateDialog()
    } else {
      throw new Error('返回数据格式错误')
    }
  } catch (e) {
    error.value = '创建用户失败：' + (e.response?.data?.message || e.message || '未知错误')
  } finally {
    saving.value = false
  }
}

const editUser = (user) => {
  editingUser.value = { ...user }
  showEditDialog.value = true
}

const closeEditDialog = () => {
  showEditDialog.value = false
  editingUser.value = null
}

const handleEditSubmit = async () => {
  try {
    saving.value = true
    const response = await http.put(`/admin/users/${editingUser.value.id}`, {
      role: editingUser.value.role
    })
    if (response.user) {
      const index = users.value.findIndex(u => u.id === editingUser.value.id)
      if (index !== -1) {
        users.value[index] = response.user
      }
      closeEditDialog()
    } else {
      throw new Error('返回数据格式错误')
    }
  } catch (e) {
    error.value = '更新用户失败：' + (e.response?.data?.message || e.message || '未知错误')
  } finally {
    saving.value = false
  }
}

const confirmDelete = (user) => {
  if (user.role === 'admin') {
    error.value = '不能删除管理员账号'
    return
  }
  deletingUser.value = user
  showDeleteDialog.value = true
}

const closeDeleteDialog = () => {
  showDeleteDialog.value = false
  deletingUser.value = null
  deleteConfirmUsername.value = ''
  deleteAdminPassword.value = ''
}

const handleDelete = async () => {
  try {
    deleting.value = true
    await http.delete(`/admin/users/${deletingUser.value.id}`, {
      data: {
        adminPassword: deleteAdminPassword.value
      }
    })
    users.value = users.value.filter(u => u.id !== deletingUser.value.id)
    closeDeleteDialog()
  } catch (e) {
    error.value = '删除用户失败：' + (e.response?.data?.message || e.message || '未知错误')
  } finally {
    deleting.value = false
  }
}

const getPreferenceColor = (value) => {
  if (value < 0.8) return '#ff4444'
  if (value < 1.0) return '#ffbb33'
  if (value < 1.2) return '#00C851'
  return '#33b5e5'
}

onMounted(fetchUsers)
</script>

<style scoped>
.admin-dashboard {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem;
}

.dashboard-nav {
  display: flex;
  gap: 1rem;
  margin-bottom: 2rem;
  padding: 1rem;
}

.nav-btn {
  padding: 0.5rem 1rem;
  border: none;
  background: none;
  cursor: pointer;
  border-radius: 4px;
  color: #666;
}

.nav-btn:hover {
  background-color: #f5f5f5;
}

.nav-btn.active {
  background-color: #e3f2fd;
  color: #1976d2;
}

.card {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 1.5rem;
  margin-bottom: 1rem;
}

.table-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.actions {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.search-box {
  width: 300px;
}

.users-table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 1rem;
}

.users-table th,
.users-table td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #eee;
}

.users-table th {
  font-weight: 600;
  color: #666;
}

.role-badge {
  padding: 0.25rem 0.5rem;
  border-radius: 4px;
  font-size: 0.875rem;
}

.role-badge.admin {
  background-color: #e3f2fd;
  color: #1976d2;
}

.role-badge.user {
  background-color: #f5f5f5;
  color: #666;
}

.btn-sm {
  padding: 0.25rem 0.5rem;
  font-size: 0.875rem;
}

.btn-danger {
  background-color: #dc3545;
}

.btn-danger:hover {
  background-color: #c82333;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background-color: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  width: 100%;
  max-width: 500px;
  margin: 1rem;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  margin-top: 1.5rem;
}

.loading {
  text-align: center;
  padding: 2rem;
  color: #666;
}

.error-message {
  color: #dc3545;
  padding: 1rem;
  background-color: #fff;
  border-radius: 4px;
  margin-bottom: 1rem;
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
  font-size: 1rem;
}

.form-control:disabled {
  background-color: #f5f5f5;
}

.filter-box {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.range-filter {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.range-filter input[type="number"] {
  width: 100px;
}

.preferences-content {
  overflow-x: auto;
}

.preferences-table {
  width: 100%;
  border-collapse: collapse;
  margin-top: 1rem;
}

.preferences-table th,
.preferences-table td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #eee;
  white-space: nowrap;
}

.preference-header {
  text-align: center;
}

.preference-range {
  font-size: 0.75rem;
  color: #666;
  margin-top: 0.25rem;
}

.preference-cell {
  padding: 1rem 0.75rem;
}

.preference-bar-container {
  width: 100px;
  height: 8px;
  background-color: #f5f5f5;
  border-radius: 4px;
  overflow: hidden;
  margin: 0 auto;
}

.preference-bar {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.preference-value {
  display: block;
  text-align: center;
  margin-top: 0.25rem;
  font-size: 0.875rem;
}

.preferences-table td.highlighted {
  background-color: #e3f2fd;
}

.delete-warning {
  color: #dc3545;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  margin: 1rem 0;
  padding: 1rem;
  background-color: #fff3f3;
  border-radius: 4px;
}

.warning-icon {
  font-size: 1.5rem;
}

.error-tip {
  color: #dc3545;
  font-size: 0.875rem;
  margin-top: 0.25rem;
}
</style> 