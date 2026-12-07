<template>
  <div class="entity-manager">
    <h2>实体管理</h2>
    
    <div class="card">
      <div class="entity-search">
        <div class="search-form">
          <div class="form-row">
            <div class="form-group">
              <label>关键词</label>
              <input type="text" v-model="searchKeyword" placeholder="输入关键词搜索" class="form-control" @keyup.enter="handleSearch">
            </div>
            <div class="form-group">
              <label>实体类型</label>
              <div class="node-types-selection">
                <label>
                  <input 
                    type="checkbox" 
                    v-model="selectAllSearchTypes" 
                    @change="handleSelectAllTypes"
                  >
                  全选
                </label>
                <div class="type-checkboxes">
                  <label v-for="type in nodeTypes" :key="type">
                    <input 
                      type="checkbox" 
                      v-model="selectedNodeTypes" 
                      :value="type"
                      @change="handleNodeTypeChange"
                    >
                    {{ type }}
                  </label>
                </div>
              </div>
            </div>
            <div class="form-group">
              <label>搜索模式</label>
              <div class="search-mode">
                <label>
                  <input 
                    type="radio" 
                    v-model="searchMode" 
                    value="exact" 
                    name="searchMode"
                  > 精确匹配
                </label>
                <label>
                  <input 
                    type="radio" 
                    v-model="searchMode" 
                    value="extended" 
                    name="searchMode"
                  > 关联匹配
                </label>
              </div>
            </div>
            <div class="form-group">
              <label>返回数量</label>
              <select v-model="searchLimit" class="form-control">
                <option value="20">20</option>
                <option value="50">50</option>
                <option value="100">100</option>
                <option value="200">200</option>
                <option value="500">500</option>
              </select>
            </div>
          </div>
          <div class="form-row">
            <button @click="handleSearch" class="btn btn-primary" :disabled="loading">
              {{ loading ? '搜索中...' : '搜索' }}
            </button>
            <button @click="showCreateEntityDialog" class="btn btn-success">
              新增实体
            </button>
          </div>
        </div>
      </div>
      
      <div v-if="loading" class="loading">加载中...</div>
      
      <div v-else-if="entities.length === 0 && hasSearched" class="empty-state">
        没有找到匹配的实体
      </div>
      
      <div v-else-if="entities.length > 0" class="entity-table-container">
        <table class="entity-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>主名称</th>
              <th>类型</th>
              <th>别名</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="entity in entities" :key="entity.id">
              <td>{{ entity.id }}</td>
              <td>{{ entity.properties.主名称 || '无' }}</td>
              <td>{{ entity.type }}</td>
              <td>{{ entity.properties.别名 || '无' }}</td>
              <td>
                <button @click="viewEntityDetails(entity)" class="btn btn-sm">查看详情</button>
                <button @click="editEntity(entity)" class="btn btn-sm">编辑</button>
                <button @click="confirmDelete(entity)" class="btn btn-sm btn-danger">删除</button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    
    <!-- 实体详情对话框 -->
    <div v-if="showDetailsDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>实体详情</h3>
        <div class="entity-properties">
          <div class="property-item">
            <span class="property-key">ID:</span>
            <span class="property-value">{{ currentEntity.id }}</span>
          </div>
          <div class="property-item">
            <span class="property-key">类型:</span>
            <span class="property-value">{{ currentEntity.type }}</span>
          </div>
          <div v-for="(value, key) in currentEntity.properties" :key="key" class="property-item">
            <span class="property-key">{{ key }}:</span>
            <span class="property-value">{{ value }}</span>
          </div>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn" @click="closeDetailsDialog">关闭</button>
        </div>
      </div>
    </div>
    
    <!-- 编辑实体对话框 -->
    <div v-if="showEditDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>{{ isCreating ? '新增实体' : '编辑实体' }}</h3>
        <form @submit.prevent="handleSaveEntity">
          <div class="form-group" v-if="isCreating">
            <label>实体类型 <span class="required">*</span></label>
            <select v-model="editForm.type" class="form-control" required>
              <option value="">-- 选择类型 --</option>
              <option v-for="type in nodeTypes" :key="type" :value="type">{{ type }}</option>
            </select>
          </div>
          
          <div class="form-group">
            <label>主名称 <span class="required">*</span></label>
            <input type="text" v-model="editForm.properties.主名称" class="form-control" required>
          </div>
          
          <div class="form-group">
            <label>别名</label>
            <input type="text" v-model="editForm.properties.别名" class="form-control" 
                  placeholder="多个别名请用分号(;)分隔">
          </div>
          
          <div v-for="[key, value] in filteredProperties" :key="key" class="form-group">
            <label>{{ key }}</label>
            <input type="text" v-model="editForm.properties[key]" class="form-control">
            <button type="button" class="btn-remove-property" @click="removeProperty(key)">删除</button>
          </div>
          
          <!-- 添加新属性 -->
          <div class="add-property">
            <div class="form-row">
              <input type="text" v-model="newPropertyKey" placeholder="属性名称" class="form-control">
              <input type="text" v-model="newPropertyValue" placeholder="属性值" class="form-control">
              <button type="button" @click="addNewProperty" class="btn btn-sm" 
                     :disabled="!newPropertyKey.trim()">
                添加属性
              </button>
            </div>
          </div>
          
          <div class="form-actions">
            <button type="submit" class="btn" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
            <button type="button" class="btn btn-secondary" @click="closeEditDialog">取消</button>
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
          此操作将永久删除实体 "{{ deleteEntity?.properties.主名称 }}"，不可恢复！
        </p>
        <p>所有与该实体相关的关系也将被删除。</p>
        <form @submit.prevent="handleDeleteEntity">
          <div class="form-group">
            <label>请输入实体主名称进行确认</label>
            <input 
              type="text" 
              v-model="deleteConfirmName" 
              class="form-control"
              :placeholder="deleteEntity?.properties.主名称"
              required
            >
          </div>
          
          <div class="modal-actions">
            <button 
              type="submit" 
              class="btn btn-danger" 
              :disabled="deleteConfirmName !== deleteEntity?.properties.主名称"
            >
              确认删除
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
import { ref, reactive, computed, onMounted } from 'vue'
import http from '../api/http'
import { ElMessage } from 'element-plus'

// 状态变量
const entities = ref([])
const nodeTypes = ref([])
const loading = ref(false)
const hasSearched = ref(false)
const searchKeyword = ref('')
const selectedNodeTypes = ref([])
const searchMode = ref('exact')
const searchLimit = ref('100')
const selectAllSearchTypes = ref(true)

// 对话框状态
const showDetailsDialog = ref(false)
const showEditDialog = ref(false)
const showDeleteDialog = ref(false)
const currentEntity = ref(null)
const deleteEntity = ref(null)
const deleteConfirmName = ref('')
const isCreating = ref(false)
const saving = ref(false)

// 编辑表单
const editForm = reactive({
  id: null,
  type: '',
  properties: {
    主名称: '',
    别名: ''
  }
})

// 新属性表单
const newPropertyKey = ref('')
const newPropertyValue = ref('')

// 加载节点类型
const loadNodeTypes = async () => {
  try {
    const response = await http.get('/knowledge-graph/node-types')
    nodeTypes.value = response.data.types
  } catch (e) {
    ElMessage.error('获取节点类型失败：' + (e.response?.data?.message || e.message || '未知错误'))
  }
}

// 搜索实体
const handleSearch = async () => {
  try {
    loading.value = true
    hasSearched.value = true
    
    const searchTypes = selectAllSearchTypes.value ? 
      nodeTypes.value :  // 如果是全选状态，使用所有类型
      selectedNodeTypes.value  // 否则使用选中的类型

    const response = await http.post('/knowledge-graph/search', {
      keywords: searchKeyword.value,
      node_types: searchTypes,
      search_mode: searchMode.value,
      is_all_selected: selectAllSearchTypes.value,
      limit: parseInt(searchLimit.value)
    })

    entities.value = response.data.nodes
  } catch (e) {
    ElMessage.error('搜索失败：' + (e.response?.data?.message || e.message || '未知错误'))
    entities.value = []
  } finally {
    loading.value = false
  }
}

// 处理全选
const handleSelectAllTypes = () => {
  selectAllSearchTypes.value = true
  selectedNodeTypes.value = []
}

// 处理节点类型变更
const handleNodeTypeChange = () => {
  if (selectedNodeTypes.value.length === 0) {
    selectAllSearchTypes.value = true
  } else {
    selectAllSearchTypes.value = false
  }
}

// 查看实体详情
const viewEntityDetails = (entity) => {
  currentEntity.value = entity
  showDetailsDialog.value = true
}

// 关闭详情对话框
const closeDetailsDialog = () => {
  showDetailsDialog.value = false
  currentEntity.value = null
}

// 编辑实体
const editEntity = (entity) => {
  isCreating.value = false
  currentEntity.value = entity
  
  // 克隆实体属性到编辑表单
  editForm.id = entity.id
  editForm.type = entity.type
  editForm.properties = { ...entity.properties }
  showEditDialog.value = true
}

// 新增实体
const showCreateEntityDialog = () => {
  isCreating.value = true
  currentEntity.value = null
  
  // 重置编辑表单
  editForm.id = null
  editForm.type = ''
  editForm.properties = {
    主名称: '',
    别名: ''
  }
  
  showEditDialog.value = true
}

// 关闭编辑对话框
const closeEditDialog = () => {
  showEditDialog.value = false
  newPropertyKey.value = ''
  newPropertyValue.value = ''
}

// 删除属性
const removeProperty = (key) => {
  if (key !== '主名称' && key !== '别名') {
    delete editForm.properties[key]
  }
}

// 添加新属性
const addNewProperty = () => {
  if (newPropertyKey.value.trim()) {
    if (!editForm.properties[newPropertyKey.value]) {
      editForm.properties[newPropertyKey.value] = newPropertyValue.value
      newPropertyKey.value = ''
      newPropertyValue.value = ''
    } else {
      ElMessage.warning('属性已存在')
    }
  }
}
//过滤主名称和别名
const filteredProperties = computed(() => {
  return Object.entries(editForm.properties).filter(
    ([key]) => key !== '主名称' && key !== '别名'
  )
})
// 保存实体
const handleSaveEntity = async () => {
  if (!editForm.properties.主名称.trim()) {
    ElMessage.error('主名称不能为空')
    return
  }
  
  try {
    saving.value = true
    
    if (isCreating.value) {
      // 创建新实体
      const response = await http.post('/knowledge-graph/entity', {
        type: editForm.type,
        properties: editForm.properties
      })
      
      if (response.data.success) {
        // 更新实体列表
        entities.value.push(response.data.entity)
        ElMessage.success('创建实体成功')
      }
    } else {
      // 更新现有实体
      const response = await http.put(`/knowledge-graph/entity/${editForm.id}`, {
        properties: editForm.properties
      })
      
      if (response.data.success) {
        // 更新实体列表中的实体
        const index = entities.value.findIndex(e => e.id === editForm.id)
        if (index !== -1) {
          entities.value[index] = response.data.entity
        }
        ElMessage.success('更新实体成功')
      }
    }
    
    closeEditDialog()
  } catch (e) {
    ElMessage.error((isCreating.value ? '创建' : '更新') + '实体失败：' + 
                 (e.response?.data?.message || e.message || '未知错误'))
  } finally {
    saving.value = false
  }
}

// 确认删除
const confirmDelete = (entity) => {
  deleteEntity.value = entity
  deleteConfirmName.value = ''
  showDeleteDialog.value = true
}

// 关闭删除对话框
const closeDeleteDialog = () => {
  showDeleteDialog.value = false
  deleteEntity.value = null
  deleteConfirmName.value = ''
}

// 删除实体
const handleDeleteEntity = async () => {
  try {
    const response = await http.delete(`/knowledge-graph/entity/${deleteEntity.value.id}`)
    
    if (response.data.success) {
      // 从列表中移除
      entities.value = entities.value.filter(e => e.id !== deleteEntity.value.id)
      closeDeleteDialog()
      ElMessage.success('删除实体成功')
    }
  } catch (e) {
    ElMessage.error('删除实体失败：' + (e.response?.data?.message || e.message || '未知错误'))
  }
}

// 组件挂载时加载节点类型
onMounted(loadNodeTypes)
</script>

<style scoped>
.entity-manager {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem;
}

.card {
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 1.5rem;
  margin-bottom: 1rem;
}

.entity-search {
  margin-bottom: 1.5rem;
}

.search-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-row {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  min-width: 200px;
  flex: 1;
}

.search-mode, .node-types-selection {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.type-checkboxes {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.type-checkboxes label {
  margin-right: 1rem;
  white-space: nowrap;
}

.btn {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  background-color: #4CAF50;
  color: white;
}

.btn:hover {
  background-color: #45a049;
}

.btn:disabled {
  background-color: #cccccc;
  cursor: not-allowed;
}

.btn-primary {
  background-color: #2196F3;
}

.btn-primary:hover {
  background-color: #0b7dda;
}

.btn-success {
  background-color: #4CAF50;
}

.btn-success:hover {
  background-color: #45a049;
}

.btn-secondary {
  background-color: #f5f5f5;
  color: #333;
}

.btn-secondary:hover {
  background-color: #e0e0e0;
}

.btn-danger {
  background-color: #f44336;
}

.btn-danger:hover {
  background-color: #d32f2f;
}

.btn-sm {
  padding: 0.25rem 0.5rem;
  font-size: 0.875rem;
}

.entity-table-container {
  overflow-x: auto;
}

.entity-table {
  width: 100%;
  border-collapse: collapse;
}

.entity-table th,
.entity-table td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #eee;
}

.entity-table th {
  font-weight: 600;
  color: #666;
}

.form-control {
  padding: 0.5rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
}

.loading, .empty-state {
  text-align: center;
  padding: 2rem;
  color: #666;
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
  max-width: 600px;
  max-height: 90vh;
  overflow-y: auto;
  margin: 1rem;
}

.modal-actions {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  margin-top: 1.5rem;
}

.entity-properties {
  margin: 1rem 0;
}

.property-item {
  margin-bottom: 0.5rem;
  padding: 0.5rem;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
}

.property-key {
  font-weight: bold;
  width: 120px;
  min-width: 120px;
  flex-shrink: 0;
}

.property-value {
  flex: 1;
  word-break: break-word;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 1rem;
  margin-top: 1.5rem;
}

.add-property {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px dashed #ddd;
}

.btn-remove-property {
  background: none;
  border: none;
  color: #f44336;
  cursor: pointer;
  margin-left: 0.5rem;
}

.required {
  color: #f44336;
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
</style> 