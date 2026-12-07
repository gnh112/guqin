<template>
  <div class="relation-manager">
    <h2>关系管理</h2>
    
    <div class="card">
      <div class="tabs">
        <button 
          @click="activeTab = 'search'" 
          :class="['tab-btn', { active: activeTab === 'search' }]"
        >
          关系查询
        </button>
        <button 
          @click="activeTab = 'create'" 
          :class="['tab-btn', { active: activeTab === 'create' }]"
        >
          新增关系
        </button>
      </div>
      
      <!-- 关系查询 -->
      <div v-if="activeTab === 'search'" class="tab-content">
        <div class="search-form">
          <div class="triple-search">
            <div class="form-group">
              <label>头实体(主名称)</label>
              <input type="text" v-model="searchSource" class="form-control" placeholder="输入头实体名称">
            </div>
            <div class="form-group">
              <label>关系类型</label>
              <select v-model="searchRelation" class="form-control">
                <option value="">所有类型</option>
                <option v-for="type in relationTypes" :key="type" :value="type">{{ type }}</option>
              </select>
            </div>
            <div class="form-group">
              <label>尾实体(主名称)</label>
              <input type="text" v-model="searchTarget" class="form-control" placeholder="输入尾实体名称">
            </div>
          </div>
          <button @click="searchRelations" class="btn btn-primary" :disabled="loading">
            {{ loading ? '搜索中...' : '搜索' }}
          </button>
        </div>
        
        <div v-if="loading" class="loading">加载中...</div>
        
        <div v-else-if="error" class="error-message">{{ error }}</div>
        
        <div v-else-if="relationships.length === 0 && hasSearched" class="empty-state">
          没有找到匹配的关系
        </div>
        
        <div v-else-if="relationships.length > 0" class="relation-table-container">
          <table class="relation-table">
            <thead>
              <tr>
                <th>头实体</th>
                <th>类型</th>
                <th>关系</th>
                <th>尾实体</th>
                <th>类型</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="rel in relationships" :key="rel.id">
                <td>{{ rel.source.properties.主名称 || '无名称' }}</td>
                <td>{{ rel.source.type }}</td>
                <td>{{ rel.type }}</td>
                <td>{{ rel.target.properties.主名称 || '无名称' }}</td>
                <td>{{ rel.target.type }}</td>
                <td>
                  <button @click="viewRelationDetails(rel)" class="btn btn-sm">查看详情</button>
                  <button @click="editRelation(rel)" class="btn btn-sm">编辑</button>
                  <button @click="confirmDelete(rel)" class="btn btn-sm btn-danger">删除</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
      
      <!-- 新增关系 -->
      <div v-else-if="activeTab === 'create'" class="tab-content">
        <div class="entity-search-section">
          <h4>步骤1: 搜索实体</h4>
          <div class="search-panel">
            <div class="form-row">
              <div class="form-group">
                <label>搜索类型</label>
                <select v-model="entitySearchType" class="form-control">
                  <option value="source">头实体</option>
                  <option value="target">尾实体</option>
                </select>
              </div>
              
              <div class="form-group">
                <label>关键词</label>
                <input type="text" v-model="entitySearchKeyword" class="form-control" placeholder="输入关键词" @keyup.enter="searchEntities">
              </div>
              
              <div class="form-group">
                <label>实体类型</label>
                <select v-model="entitySearchNodeType" class="form-control">
                  <option value="">所有类型</option>
                  <option v-for="type in nodeTypes" :key="type" :value="type">{{ type }}</option>
                </select>
              </div>
              
              <button @click="searchEntities" class="btn btn-primary" :disabled="searchEntityLoading">
                {{ searchEntityLoading ? '搜索中...' : '搜索' }}
              </button>
            </div>
          </div>
          
          <div v-if="searchEntityLoading" class="loading">加载中...</div>
          
          <div v-else-if="searchEntityError" class="error-message">{{ searchEntityError }}</div>
          
          <div v-else-if="searchedEntities.length > 0" class="entity-table-container">
            <table class="entity-table">
              <thead>
                <tr>
                  <th>主名称</th>
                  <th>类型</th>
                  <th>别名</th>
                  <th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="entity in searchedEntities" :key="entity.id">
                  <td>{{ entity.properties.主名称 || '无名称' }}</td>
                  <td>{{ entity.type }}</td>
                  <td>{{ entity.properties.别名 || '无' }}</td>
                  <td>
                    <button 
                      @click="selectEntity(entity)" 
                      class="btn btn-sm"
                      :disabled="
                        (entitySearchType === 'source' && selectedTargetEntity && entity.id === selectedTargetEntity.id) ||
                        (entitySearchType === 'target' && selectedSourceEntity && entity.id === selectedSourceEntity.id)
                      "
                    >
                      选择{{ entitySearchType === 'source' ? '头实体' : '尾实体' }}
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          
          <div v-else-if="hasSearchedEntity" class="empty-state">
            没有找到匹配的实体
          </div>
        </div>
        
        <div class="selected-entities">
          <h4>步骤2: 选择实体并创建关系</h4>
          <div class="form-row">
            <div class="form-group selected-entity">
              <label>头实体</label>
              <div v-if="selectedSourceEntity" class="selected-entity-card">
                <div class="entity-title">{{ selectedSourceEntity.properties.主名称 || '无名称' }}</div>
                <div class="entity-type">{{ selectedSourceEntity.type }}</div>
                <button @click="clearSelectedEntity('source')" class="btn-remove">×</button>
              </div>
              <div v-else class="entity-placeholder">
                <button @click="initSearch('source')" class="btn btn-sm">选择头实体</button>
              </div>
            </div>
            
            <div class="form-group">
              <label>关系类型</label>
              <select v-model="newRelationType" class="form-control" :disabled="!canCreateRelation">
                <option value="">-- 选择关系类型 --</option>
                <option v-for="type in relationTypes" :key="type" :value="type">{{ type }}</option>
              </select>
              <div class="add-new-relation">
                <input 
                  type="text" 
                  v-model="newCustomRelationType" 
                  placeholder="或输入新关系类型" 
                  class="form-control"
                  :disabled="!canCreateRelation"
                >
              </div>
            </div>
            
            <div class="form-group selected-entity">
              <label>尾实体</label>
              <div v-if="selectedTargetEntity" class="selected-entity-card">
                <div class="entity-title">{{ selectedTargetEntity.properties.主名称 || '无名称' }}</div>
                <div class="entity-type">{{ selectedTargetEntity.type }}</div>
                <button @click="clearSelectedEntity('target')" class="btn-remove">×</button>
              </div>
              <div v-else class="entity-placeholder">
                <button @click="initSearch('target')" class="btn btn-sm">选择尾实体</button>
              </div>
            </div>
          </div>
          
          <div class="create-relation-action">
            <button 
              @click="createRelation" 
              class="btn btn-success" 
              :disabled="!canCreateRelation || !isRelationTypeSelected || creating"
            >
              {{ creating ? '创建中...' : '创建关系' }}
            </button>
          </div>
          
          <div v-if="createError" class="error-message">{{ createError }}</div>
          <div v-if="createSuccess" class="success-message">{{ createSuccess }}</div>
        </div>
      </div>
    </div>
    
    <!-- 关系详情对话框 -->
    <div v-if="showDetailsDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>关系详情</h3>
        <div class="relation-detail">
          <div class="relation-triple">
            <div class="entity-card">
              <h4>头实体</h4>
              <div class="property-item">
                <span class="property-key">ID:</span>
                <span class="property-value">{{ currentRelation.source.id }}</span>
              </div>
              <div class="property-item">
                <span class="property-key">类型:</span>
                <span class="property-value">{{ currentRelation.source.type }}</span>
              </div>
              <div class="property-item">
                <span class="property-key">主名称:</span>
                <span class="property-value">{{ currentRelation.source.properties.主名称 || '无' }}</span>
              </div>
            </div>
            
            <div class="relation-arrow">
              <div class="relation-type">{{ currentRelation.type }}</div>
              <div class="arrow">→</div>
            </div>
            
            <div class="entity-card">
              <h4>尾实体</h4>
              <div class="property-item">
                <span class="property-key">ID:</span>
                <span class="property-value">{{ currentRelation.target.id }}</span>
              </div>
              <div class="property-item">
                <span class="property-key">类型:</span>
                <span class="property-value">{{ currentRelation.target.type }}</span>
              </div>
              <div class="property-item">
                <span class="property-key">主名称:</span>
                <span class="property-value">{{ currentRelation.target.properties.主名称 || '无' }}</span>
              </div>
            </div>
          </div>
          
          <div class="relation-properties" v-if="currentRelation.properties && Object.keys(currentRelation.properties).length > 0">
            <h4>关系属性</h4>
            <div v-for="(value, key) in currentRelation.properties" :key="key" class="property-item">
              <span class="property-key">{{ key }}:</span>
              <span class="property-value">{{ value }}</span>
            </div>
          </div>
        </div>
        <div class="modal-actions">
          <button type="button" class="btn" @click="closeDetailsDialog">关闭</button>
        </div>
      </div>
    </div>
    
    <!-- 编辑关系对话框 -->
    <div v-if="showEditDialog" class="modal-overlay">
      <div class="modal-content card">
        <h3>编辑关系</h3>
        <form @submit.prevent="handleSaveRelation">
          <div class="triple-display">
            <div class="entity-display">{{ editForm.source.properties.主名称 }}</div>
            <div class="relation-select">
              <select v-model="editForm.type" class="form-control">
                <option v-for="type in relationTypes" :key="type" :value="type">{{ type }}</option>
              </select>
            </div>
            <div class="entity-display">{{ editForm.target.properties.主名称 }}</div>
          </div>
          
          <!-- 关系属性编辑 -->
          <div class="relation-properties-edit">
            <h4>关系属性</h4>
            <div v-for="(value, key) in editForm.properties" :key="key" class="form-group">
              <label>{{ key }}</label>
              <div class="property-edit-row">
                <input type="text" v-model="editForm.properties[key]" class="form-control">
                <button type="button" class="btn-remove-property" @click="removeRelationProperty(key)">删除</button>
              </div>
            </div>
            
            <!-- 添加新属性 -->
            <div class="add-property">
              <div class="form-row">
                <input type="text" v-model="newPropertyKey" placeholder="属性名称" class="form-control">
                <input type="text" v-model="newPropertyValue" placeholder="属性值" class="form-control">
                <button type="button" @click="addNewRelationProperty" class="btn btn-sm" 
                      :disabled="!newPropertyKey.trim()">
                  添加属性
                </button>
              </div>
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
        <h3>确认删除关系</h3>
        <p class="delete-warning">
          <i class="warning-icon">⚠️</i>
          此操作将永久删除以下关系，不可恢复！
        </p>
        <div class="relation-confirm-delete">
          <div class="entity-name">{{ deleteRelation?.source.properties.主名称 }}</div>
          <div class="relation-name">{{ deleteRelation?.type }}</div>
          <div class="entity-name">{{ deleteRelation?.target.properties.主名称 }}</div>
        </div>
        <form @submit.prevent="handleDeleteRelation">
          <div class="form-group">
            <label>请输入"确认删除"以继续操作</label>
            <input 
              type="text" 
              v-model="deleteConfirm" 
              class="form-control"
              placeholder="确认删除"
              required
            >
          </div>
          
          <div class="modal-actions">
            <button 
              type="submit" 
              class="btn btn-danger" 
              :disabled="deleteConfirm !== '确认删除'"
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

// 标签页状态
const activeTab = ref('search')

// 关系查询状态
const relationships = ref([])
const loading = ref(false)
const error = ref('')
const hasSearched = ref(false)
const searchSource = ref('')
const searchTarget = ref('')
const searchRelation = ref('')

// 对话框状态
const showDetailsDialog = ref(false)
const showEditDialog = ref(false)
const showDeleteDialog = ref(false)
const currentRelation = ref(null)
const deleteRelation = ref(null)
const deleteConfirm = ref('')
const saving = ref(false)

// 编辑表单
const editForm = reactive({
  id: null,
  type: '',
  properties: {},
  source: { id: null, properties: { 主名称: '' } },
  target: { id: null, properties: { 主名称: '' } }
})

// 新属性表单
const newPropertyKey = ref('')
const newPropertyValue = ref('')

// 节点和关系类型
const nodeTypes = ref([])
const relationTypes = ref([])

// 实体搜索状态
const entitySearchType = ref('source')
const entitySearchKeyword = ref('')
const entitySearchNodeType = ref('')
const searchedEntities = ref([])
const searchEntityLoading = ref(false)
const searchEntityError = ref('')
const hasSearchedEntity = ref(false)

// 选中的实体
const selectedSourceEntity = ref(null)
const selectedTargetEntity = ref(null)
const newRelationType = ref('')
const newCustomRelationType = ref('')
const creating = ref(false)
const createError = ref('')
const createSuccess = ref('')

// 计算属性
const canCreateRelation = computed(() => {
  return selectedSourceEntity.value && selectedTargetEntity.value
})

const isRelationTypeSelected = computed(() => {
  return newRelationType.value || newCustomRelationType.value.trim()
})

// 加载节点和关系类型
const loadTypes = async () => {
  try {
    // 加载节点类型
    const nodeResponse = await http.get('/knowledge-graph/node-types')
    nodeTypes.value = nodeResponse.data.types
    
    // 加载关系类型
    const relationResponse = await http.get('/knowledge-graph/relation-types')
    relationTypes.value = relationResponse.data.types
  } catch (e) {
    error.value = '获取类型失败：' + (e.response?.data?.message || e.message || '未知错误')
  }
}

// 搜索关系
const searchRelations = async () => {
  try {
    loading.value = true
    error.value = ''
    hasSearched.value = true
    
    const params = {}
    if (searchSource.value) params.source_name = searchSource.value
    if (searchTarget.value) params.target_name = searchTarget.value
    if (searchRelation.value) params.relation_type = searchRelation.value
    
    const response = await http.post('/knowledge-graph/search-relations', params)
    relationships.value = response.data.relationships
  } catch (e) {
    error.value = '搜索关系失败：' + (e.response?.data?.message || e.message || '未知错误')
    relationships.value = []
  } finally {
    loading.value = false
  }
}

// 初始化实体搜索
const initSearch = (type) => {
  entitySearchType.value = type
  entitySearchKeyword.value = ''
  entitySearchNodeType.value = ''
  searchedEntities.value = []
  hasSearchedEntity.value = false
}

// 搜索实体
const searchEntities = async () => {
  try {
    searchEntityLoading.value = true
    searchEntityError.value = ''
    hasSearchedEntity.value = true
    
    const nodeTypes = entitySearchNodeType.value ? [entitySearchNodeType.value] : []
    
    const response = await http.post('/knowledge-graph/search', {
      keywords: entitySearchKeyword.value,
      node_types: nodeTypes,
      search_mode: 'no exact',
      is_all_selected: !entitySearchNodeType.value,
      limit: 50
    })
    
    searchedEntities.value = response.data.nodes
  } catch (e) {
    searchEntityError.value = '搜索实体失败：' + (e.response?.data?.message || e.message || '未知错误')
    searchedEntities.value = []
  } finally {
    searchEntityLoading.value = false
  }
}

// 选择实体
const selectEntity = (entity) => {
  if (entitySearchType.value === 'source') {
    selectedSourceEntity.value = entity
  } else {
    selectedTargetEntity.value = entity
  }
  
  // 清空搜索结果
  searchedEntities.value = []
  hasSearchedEntity.value = false
}

// 清除选中的实体
const clearSelectedEntity = (type) => {
  if (type === 'source') {
    selectedSourceEntity.value = null
  } else {
    selectedTargetEntity.value = null
  }
}

// 创建关系
const createRelation = async () => {
  if (!canCreateRelation.value || !isRelationTypeSelected.value) return
  
  try {
    creating.value = true
    createError.value = ''
    createSuccess.value = ''
    
    const relationType = newRelationType.value || newCustomRelationType.value.trim()
    
    const response = await http.post('/knowledge-graph/relation', {
      source_id: selectedSourceEntity.value.id,
      target_id: selectedTargetEntity.value.id,
      type: relationType,
      properties: {}
    })
    
    if (response.data.success) {
      createSuccess.value = '关系创建成功'
      
      // 清空表单
      selectedSourceEntity.value = null
      selectedTargetEntity.value = null
      newRelationType.value = ''
      newCustomRelationType.value = ''
      
      // 如果是新的关系类型，添加到列表中
      if (!relationTypes.value.includes(relationType)) {
        relationTypes.value.push(relationType)
      }
    }
  } catch (e) {
    createError.value = '创建关系失败：' + (e.response?.data?.message || e.message || '未知错误')
  } finally {
    creating.value = false
  }
}

// 查看关系详情
const viewRelationDetails = (relation) => {
  currentRelation.value = relation
  showDetailsDialog.value = true
}

// 关闭详情对话框
const closeDetailsDialog = () => {
  showDetailsDialog.value = false
  currentRelation.value = null
}

// 编辑关系
const editRelation = (relation) => {
  currentRelation.value = relation
  
  // 克隆关系到编辑表单
  editForm.id = relation.id
  editForm.type = relation.type
  editForm.properties = { ...relation.properties }
  editForm.source = { ...relation.source }
  editForm.target = { ...relation.target }
  
  showEditDialog.value = true
}

// 关闭编辑对话框
const closeEditDialog = () => {
  showEditDialog.value = false
  newPropertyKey.value = ''
  newPropertyValue.value = ''
}

// 删除关系属性
const removeRelationProperty = (key) => {
  delete editForm.properties[key]
}

// 添加新关系属性
const addNewRelationProperty = () => {
  if (newPropertyKey.value.trim()) {
    if (!editForm.properties[newPropertyKey.value]) {
      editForm.properties[newPropertyKey.value] = newPropertyValue.value
      newPropertyKey.value = ''
      newPropertyValue.value = ''
    } else {
      error.value = '属性已存在'
    }
  }
}

// 保存关系
const handleSaveRelation = async () => {
  try {
    saving.value = true
    
    const response = await http.put(`/knowledge-graph/relation/${editForm.id}`, {
      type: editForm.type,
      properties: editForm.properties
    })
    
    if (response.data.success) {
      // 更新关系列表中的关系
      const index = relationships.value.findIndex(r => r.id === editForm.id)
      if (index !== -1) {
        relationships.value[index] = response.data.relationship
      }
      
      // 如果是新的关系类型，添加到列表中
      if (!relationTypes.value.includes(editForm.type)) {
        relationTypes.value.push(editForm.type)
      }
      
      closeEditDialog()
    }
  } catch (e) {
    error.value = '更新关系失败：' + (e.response?.data?.message || e.message || '未知错误')
  } finally {
    saving.value = false
  }
}

// 确认删除
const confirmDelete = (relation) => {
  deleteRelation.value = relation
  deleteConfirm.value = ''
  showDeleteDialog.value = true
}

// 关闭删除对话框
const closeDeleteDialog = () => {
  showDeleteDialog.value = false
  deleteRelation.value = null
  deleteConfirm.value = ''
}

// 删除关系
const handleDeleteRelation = async () => {
  try {
    const response = await http.delete(`/knowledge-graph/relation/${deleteRelation.value.id}`)
    
    if (response.data.success) {
      // 从列表中移除
      relationships.value = relationships.value.filter(r => r.id !== deleteRelation.value.id)
      closeDeleteDialog()
    }
  } catch (e) {
    error.value = '删除关系失败：' + (e.response?.data?.message || e.message || '未知错误')
  }
}

// 组件挂载时加载类型
onMounted(loadTypes)
</script>

<style scoped>
.relation-manager {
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

.tabs {
  display: flex;
  border-bottom: 1px solid #eee;
  margin-bottom: 1.5rem;
}

.tab-btn {
  padding: 0.75rem 1.5rem;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 1rem;
  color: #666;
  border-bottom: 2px solid transparent;
}

.tab-btn:hover {
  color: #333;
}

.tab-btn.active {
  color: #2196F3;
  border-bottom-color: #2196F3;
}

.tab-content {
  padding-top: 1rem;
}

.search-form {
  margin-bottom: 1.5rem;
}

.triple-search {
  display: flex;
  gap: 1rem;
  margin-bottom: 1rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  flex: 1;
}

.form-row {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  align-items: flex-end;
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

.relation-table-container, .entity-table-container {
  overflow-x: auto;
  margin-top: 1rem;
}

.relation-table, .entity-table {
  width: 100%;
  border-collapse: collapse;
}

.relation-table th,
.relation-table td,
.entity-table th,
.entity-table td {
  padding: 0.75rem;
  text-align: left;
  border-bottom: 1px solid #eee;
}

.relation-table th,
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

.error-message {
  color: #f44336;
  padding: 1rem;
  background-color: #ffebee;
  border-radius: 4px;
  margin-bottom: 1rem;
}

.success-message {
  color: #4CAF50;
  padding: 1rem;
  background-color: #e8f5e9;
  border-radius: 4px;
  margin-bottom: 1rem;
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
  max-width: 700px;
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

.relation-detail {
  margin: 1rem 0;
}

.relation-triple {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.entity-card {
  flex: 1;
  padding: 1rem;
  border: 1px solid #eee;
  border-radius: 4px;
}

.entity-card h4 {
  margin-top: 0;
  margin-bottom: 0.5rem;
  color: #666;
}

.relation-arrow {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
}

.relation-type {
  font-weight: bold;
  color: #2196F3;
}

.arrow {
  font-size: 1.5rem;
  color: #2196F3;
}

.property-item {
  margin-bottom: 0.5rem;
}

.property-key {
  font-weight: bold;
  margin-right: 0.5rem;
}

.triple-display {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1.5rem;
}

.entity-display {
  flex: 1;
  padding: 0.75rem;
  border: 1px solid #eee;
  border-radius: 4px;
  background-color: #f9f9f9;
  text-align: center;
}

.relation-select {
  width: 150px;
}

.relation-properties-edit {
  margin-bottom: 1.5rem;
}

.relation-properties-edit h4 {
  margin-bottom: 1rem;
}

.property-edit-row {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}

.btn-remove-property {
  background: none;
  border: none;
  color: #f44336;
  cursor: pointer;
}

.relation-confirm-delete {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin: 1.5rem 0;
  padding: 1rem;
  background-color: #f5f5f5;
  border-radius: 4px;
}

.entity-name {
  font-weight: bold;
  flex: 1;
}

.relation-name {
  padding: 0.25rem 0.5rem;
  background-color: #2196F3;
  color: white;
  border-radius: 4px;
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

.add-new-relation {
  margin-top: 0.5rem;
}

.selected-entities {
  margin-top: 2rem;
  padding-top: 1.5rem;
  border-top: 1px solid #eee;
}

.selected-entity {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.selected-entity-card {
  padding: 0.75rem;
  border: 1px solid #eee;
  border-radius: 4px;
  background-color: #f9f9f9;
  position: relative;
}

.entity-title {
  font-weight: bold;
}

.entity-type {
  font-size: 0.9rem;
  color: #666;
}

.btn-remove {
  position: absolute;
  top: 0.25rem;
  right: 0.25rem;
  background: none;
  border: none;
  color: #f44336;
  font-size: 1.25rem;
  cursor: pointer;
}

.entity-placeholder {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 80px;
  border: 1px dashed #ddd;
  border-radius: 4px;
}

.create-relation-action {
  display: flex;
  justify-content: center;
  margin-top: 1.5rem;
}

.entity-search-section h4,
.selected-entities h4 {
  margin-bottom: 1rem;
  padding-bottom: 0.5rem;
  border-bottom: 1px solid #eee;
}

.search-panel {
  margin-bottom: 1.5rem;
}
</style> 