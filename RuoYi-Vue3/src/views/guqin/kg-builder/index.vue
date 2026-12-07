<template>
  <div class="app-container">
    <el-card>
      <template #header>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span style="font-size:16px;font-weight:bold;">📝 管理知识图谱数据</span>
          <span style="font-size:12px;color:#909399;">用于查漏补缺，补充或删除单个实体/关系</span>
        </div>
      </template>

      <el-tabs v-model="activeTab" type="border-card">
        
        <!-- ===== Tab1: 添加实体 ===== -->
        <el-tab-pane label="➕ 添加实体" name="entity">
          <el-form :model="entityForm" label-width="110px" style="max-width:700px;padding-top:16px;">
            
            <el-form-item label="实体类型" required>
              <el-select v-model="entityForm.type" placeholder="请选择" @change="onTypeChange" style="width:200px;">
                <el-option v-for="t in types" :key="t" :label="t" :value="t" />
              </el-select>
              <span style="margin-left:12px;font-size:12px;color:#909399;">
                已有 {{ entityCount }} 条
              </span>
            </el-form-item>

            <el-form-item label="主名称" required>
              <el-input v-model="entityForm.name" placeholder="请输入实体名称" />
            </el-form-item>

            <el-form-item label="别名">
              <el-input v-model="entityForm.aliases" placeholder="多个别名用分号分隔" />
            </el-form-item>

            <el-form-item label="其他属性">
              <el-input
                v-model="entityForm.propertiesText"
                type="textarea"
                :rows="4"
                placeholder='{"活跃时期": "北宋", "简介": "..."}'
              />
              <div style="font-size:12px;color:#909399;margin-top:4px;">
                请输入合法的 JSON 格式
              </div>
            </el-form-item>

            <el-form-item label="参考链接">
              <div class="link-list">
                <el-tag
                  v-for="(url, idx) in entityForm.links"
                  :key="idx"
                  closable
                  @close="entityForm.links.splice(idx, 1)"
                  style="margin-right:8px;margin-bottom:8px;"
                >
                  <a :href="url" target="_blank" style="color:inherit;text-decoration:none;">
                    {{ getDomain(url) }}
                  </a>
                </el-tag>
              </div>
              <div style="display:flex;gap:8px;margin-top:8px;">
                <el-input
                  v-model="linkInput"
                  placeholder="输入链接 URL，按回车添加"
                  style="flex:1;"
                  @keyup.enter="addLink"
                />
                <el-button @click="addLink">添加</el-button>
              </div>
            </el-form-item>

            <el-form-item>
              <el-button type="primary" @click="submitEntity" :loading="submitting">
                {{ submitting ? '提交中...' : '添加实体' }}
              </el-button>
              <el-button @click="resetEntityForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- ===== Tab2: 添加关系 ===== -->
        <el-tab-pane label="🔗 添加关系" name="relation">
          <el-form :model="relationForm" label-width="100px" style="max-width:800px;padding-top:16px;">
            
            <el-form-item label="关系类型" required>
              <el-select v-model="relationForm.relationType" placeholder="请选择" style="width:200px;">
                <el-option v-for="r in relationTypes" :key="r" :label="r" :value="r" />
              </el-select>
            </el-form-item>

            <el-row :gutter="20">
              <!-- 主体 -->
              <el-col :span="12">
                <div style="text-align:center;color:#409EFF;font-weight:bold;margin-bottom:10px;">
                  ← 主体
                </div>
                <el-form-item label="类型" required>
                  <el-select v-model="relationForm.subjectType" placeholder="选择" @change="() => searchEntity('subject')" style="width:100%;">
                    <el-option v-for="t in types" :key="t" :label="t" :value="t" />
                  </el-select>
                </el-form-item>
                <el-form-item label="搜索">
                  <el-input
                    v-model="subjectKeyword"
                    placeholder="输入关键词搜索"
                    clearable
                    @input="() => searchEntity('subject')"
                  />
                  <div class="search-results">
                    <div
                      v-for="item in subjectResults"
                      :key="item.id"
                      class="result-item"
                      @click="selectEntity('subject', item)"
                    >
                      {{ item.name }}
                      <span class="result-id">(ID: {{ item.id }})</span>
                      <span v-if="item.aliases" class="result-alias">{{ item.aliases }}</span>
                    </div>
                    <div v-if="subjectResults.length === 0 && subjectKeyword" class="result-empty">
                      未找到匹配实体
                    </div>
                  </div>
                </el-form-item>
                <el-form-item v-if="relationForm.subjectId" label="已选">
                  <el-tag size="large" closable @close="clearSubject">
                    {{ relationForm.subjectName }} (ID: {{ relationForm.subjectId }})
                  </el-tag>
                </el-form-item>
              </el-col>

              <!-- 客体 -->
              <el-col :span="12">
                <div style="text-align:center;color:#67C23A;font-weight:bold;margin-bottom:10px;">
                  → 客体
                </div>
                <el-form-item label="类型" required>
                  <el-select v-model="relationForm.objectType" placeholder="选择" @change="() => searchEntity('object')" style="width:100%;">
                    <el-option v-for="t in types" :key="t" :label="t" :value="t" />
                  </el-select>
                </el-form-item>
                <el-form-item label="搜索">
                  <el-input
                    v-model="objectKeyword"
                    placeholder="输入关键词搜索"
                    clearable
                    @input="() => searchEntity('object')"
                  />
                  <div class="search-results">
                    <div
                      v-for="item in objectResults"
                      :key="item.id"
                      class="result-item"
                      @click="selectEntity('object', item)"
                    >
                      {{ item.name }}
                      <span class="result-id">(ID: {{ item.id }})</span>
                      <span v-if="item.aliases" class="result-alias">{{ item.aliases }}</span>
                    </div>
                    <div v-if="objectResults.length === 0 && objectKeyword" class="result-empty">
                      未找到匹配实体
                    </div>
                  </div>
                </el-form-item>
                <el-form-item v-if="relationForm.objectId" label="已选">
                  <el-tag size="large" closable @close="clearObject">
                    {{ relationForm.objectName }} (ID: {{ relationForm.objectId }})
                  </el-tag>
                </el-form-item>
              </el-col>
            </el-row>

            <el-form-item>
              <el-button type="primary" @click="submitRelation" :loading="submittingRelation">
                {{ submittingRelation ? '提交中...' : '添加关系' }}
              </el-button>
              <el-button @click="resetRelationForm">重置</el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- ===== Tab3: 删除数据 ===== -->
        <el-tab-pane label="🗑️ 删除数据" name="delete">
          <el-row :gutter="20" style="padding-top:16px;">
            
            <!-- 删除实体 -->
            <el-col :span="12">
              <el-card>
                <template #header>
                  <span style="font-weight:bold;color:#F56C6C;">删除实体</span>
                  <span style="font-size:12px;color:#909399;margin-left:12px;">将同时删除该实体的所有关联关系</span>
                </template>
                
                <el-form :model="deleteEntityForm" label-width="100px">
                  <el-form-item label="实体类型" required>
                    <el-select v-model="deleteEntityForm.type" placeholder="请选择" style="width:100%;">
                      <el-option v-for="t in types" :key="t" :label="t" :value="t" />
                    </el-select>
                  </el-form-item>
                  
                  <el-form-item label="搜索实体">
                    <el-input
                      v-model="deleteEntityKeyword"
                      placeholder="输入名称搜索"
                      clearable
                      @input="searchDeleteEntity"
                    />
                    <div class="search-results">
                      <div
                        v-for="item in deleteEntityResults"
                        :key="item.id"
                        class="result-item"
                        @click="selectDeleteEntity(item)"
                      >
                        {{ item.name }} <span class="result-id">(编号: {{ item.id }})</span>
                      </div>
                      <div v-if="deleteEntityResults.length === 0 && deleteEntityKeyword" class="result-empty">
                        未找到匹配实体
                      </div>
                    </div>
                  </el-form-item>
                  
                  <el-form-item v-if="deleteEntityForm.id" label="已选">
                    <el-tag size="large" closable @close="clearDeleteEntity">
                      {{ deleteEntityForm.name }} (编号: {{ deleteEntityForm.id }})
                    </el-tag>
                  </el-form-item>
                  
                  <el-form-item>
                    <el-button type="danger" @click="submitDeleteEntity" :loading="deletingEntity">
                      {{ deletingEntity ? '删除中...' : '删除实体' }}
                    </el-button>
                  </el-form-item>
                </el-form>
              </el-card>
            </el-col>
            
            <!-- 删除关系 -->
            <el-col :span="12">
              <el-card>
                <template #header>
                  <span style="font-weight:bold;color:#F56C6C;">删除关系</span>
                </template>
                
                <el-form :model="deleteRelationForm" label-width="100px">
                  <el-form-item label="关系类型" required>
                    <el-select v-model="deleteRelationForm.relationType" placeholder="请选择" style="width:100%;">
                      <el-option v-for="r in relationTypes" :key="r" :label="r" :value="r" />
                    </el-select>
                  </el-form-item>
                  
                  <el-form-item label="主体类型" required>
                    <el-select v-model="deleteRelationForm.subjectType" placeholder="请选择" style="width:100%;">
                      <el-option v-for="t in types" :key="t" :label="t" :value="t" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="搜索主体">
                    <el-input
                      v-model="deleteSubjectKeyword"
                      placeholder="输入名称搜索"
                      clearable
                      @input="searchDeleteSubject"
                    />
                    <div class="search-results">
                      <div
                        v-for="item in deleteSubjectResults"
                        :key="item.id"
                        class="result-item"
                        @click="selectDeleteSubject(item)"
                      >
                        {{ item.name }} <span class="result-id">(编号: {{ item.id }})</span>
                      </div>
                      <div v-if="deleteSubjectResults.length === 0 && deleteSubjectKeyword" class="result-empty">
                        未找到匹配实体
                      </div>
                    </div>
                  </el-form-item>
                  <el-form-item v-if="deleteRelationForm.subjectId" label="已选主体">
                    <el-tag size="large" closable @close="clearDeleteSubject">
                      {{ deleteRelationForm.subjectName }} (编号: {{ deleteRelationForm.subjectId }})
                    </el-tag>
                  </el-form-item>
                  
                  <el-form-item label="客体类型" required>
                    <el-select v-model="deleteRelationForm.objectType" placeholder="请选择" style="width:100%;">
                      <el-option v-for="t in types" :key="t" :label="t" :value="t" />
                    </el-select>
                  </el-form-item>
                  <el-form-item label="搜索客体">
                    <el-input
                      v-model="deleteObjectKeyword"
                      placeholder="输入名称搜索"
                      clearable
                      @input="searchDeleteObject"
                    />
                    <div class="search-results">
                      <div
                        v-for="item in deleteObjectResults"
                        :key="item.id"
                        class="result-item"
                        @click="selectDeleteObject(item)"
                      >
                        {{ item.name }} <span class="result-id">(编号: {{ item.id }})</span>
                      </div>
                      <div v-if="deleteObjectResults.length === 0 && deleteObjectKeyword" class="result-empty">
                        未找到匹配实体
                      </div>
                    </div>
                  </el-form-item>
                  <el-form-item v-if="deleteRelationForm.objectId" label="已选客体">
                    <el-tag size="large" closable @close="clearDeleteObject">
                      {{ deleteRelationForm.objectName }} (编号: {{ deleteRelationForm.objectId }})
                    </el-tag>
                  </el-form-item>
                  
                  <el-form-item>
                    <el-button type="danger" @click="submitDeleteRelation" :loading="deletingRelation">
                      {{ deletingRelation ? '删除中...' : '删除关系' }}
                    </el-button>
                  </el-form-item>
                </el-form>
              </el-card>
            </el-col>
            
          </el-row>
        </el-tab-pane>

      </el-tabs>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/utils/request'

// ===== 状态 =====
const activeTab = ref('entity')
const submitting = ref(false)
const submittingRelation = ref(false)
const entityCount = ref(0)

// 实体类型列表
const types = ref([
  '古琴琴家', '古琴音乐作品', '琴曲谱集', '古琴乐器',
  '古琴技法', '发行物', '历史人物', '相关团体', '相关记载'
])

// 关系类型列表
const relationTypes = ref([
  '创作', '演绎', '打谱', '收录', '师承', '编写', 
  '收藏', '制造', '代表人物', '代表曲目', '包含', '相关'
])

// 属性模板
const PROPERTY_TEMPLATES = {
  '古琴琴家': '{"活跃时期": "", "简介": ""}',
  '古琴音乐作品': '{"创作者": "", "创作年代": "", "简介": ""}',
  '琴曲谱集': '{"作者": "", "成书年代": "", "简介": ""}',
  '古琴乐器': '{"制作年代": "", "制造者": "", "现存地址": ""}',
  '古琴技法': '{"类别": "", "详细描述": ""}',
  '发行物': '{"类别": "", "发行日期": "", "发行公司": ""}',
  '历史人物': '{"活跃时期": "", "简介": ""}',
  '相关团体': '{"类别": "", "创始人": "", "简介": ""}',
  '相关记载': '{"内容": "", "作者": ""}'
}

// ===== 实体表单 =====
const entityForm = reactive({
  type: '',
  name: '',
  aliases: '',
  propertiesText: '{}',
  links: []
})
const linkInput = ref('')

// ===== 关系表单 =====
const relationForm = reactive({
  relationType: '',
  subjectType: '',
  subjectId: '',
  subjectName: '',
  objectType: '',
  objectId: '',
  objectName: ''
})
const subjectKeyword = ref('')
const objectKeyword = ref('')
const subjectResults = ref([])
const objectResults = ref([])
let searchTimer = null

// ===== 删除实体表单 =====
const deleteEntityForm = reactive({
  type: '',
  id: '',
  name: ''
})
const deleteEntityKeyword = ref('')
const deleteEntityResults = ref([])
const deletingEntity = ref(false)

// ===== 删除关系表单 =====
const deleteRelationForm = reactive({
  relationType: '',
  subjectType: '',
  subjectId: '',
  subjectName: '',
  objectType: '',
  objectId: '',
  objectName: ''
})
const deleteSubjectKeyword = ref('')
const deleteObjectKeyword = ref('')
const deleteSubjectResults = ref([])
const deleteObjectResults = ref([])
const deletingRelation = ref(false)

// ============================================================
// 实体相关方法
// ============================================================

const onTypeChange = (type) => {
  if (PROPERTY_TEMPLATES[type]) {
    entityForm.propertiesText = PROPERTY_TEMPLATES[type]
  }
  fetchEntityCount(type)
}

const fetchEntityCount = async (type) => {
  if (!type) return
  try {
    const res = await request.get('/api/admin/guqin/kg-builder/entity/count', {
      params: { type }
    })
    if (res.code === 200) {
      entityCount.value = res.data.count || 0
    }
  } catch (e) {
    console.error('获取数量失败', e)
  }
}

const addLink = () => {
  const url = linkInput.value.trim()
  if (!url) return
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    ElMessage.warning('请输入有效的 URL（以 http:// 或 https:// 开头）')
    return
  }
  if (!entityForm.links.includes(url)) {
    entityForm.links.push(url)
  }
  linkInput.value = ''
}

const getDomain = (url) => {
  try {
    const u = new URL(url)
    return u.hostname.replace('www.', '')
  } catch {
    return url.substring(0, 30)
  }
}

const resetEntityForm = () => {
  entityForm.name = ''
  entityForm.aliases = ''
  entityForm.propertiesText = PROPERTY_TEMPLATES[entityForm.type] || '{}'
  entityForm.links = []
  linkInput.value = ''
}

const submitEntity = async () => {
  if (!entityForm.type) {
    ElMessage.warning('请选择实体类型')
    return
  }
  if (!entityForm.name.trim()) {
    ElMessage.warning('请输入主名称')
    return
  }

  let properties = {}
  try {
    if (entityForm.propertiesText.trim()) {
      properties = JSON.parse(entityForm.propertiesText)
    }
  } catch {
    ElMessage.warning('其他属性格式错误，请输入有效的 JSON')
    return
  }

  submitting.value = true
  try {
    const res = await request.post('/api/admin/guqin/kg-builder/entity', {
      entity_type: entityForm.type,
      data: {
        name: entityForm.name.trim(),
        aliases: entityForm.aliases.trim() || undefined,
        properties: properties
      },
      links: entityForm.links
    })

    if (res.code === 200) {
      ElMessage.success(`✅ ${res.message || '添加成功'}，ID: ${res.data.entity_id}`)
      resetEntityForm()
      fetchEntityCount(entityForm.type)
    } else {
      ElMessage.error(res.message || '添加失败')
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '请求失败')
  } finally {
    submitting.value = false
  }
}

// ============================================================
// 关系相关方法
// ============================================================

const searchEntity = async (target) => {
  const type = target === 'subject' ? relationForm.subjectType : relationForm.objectType
  const keyword = target === 'subject' ? subjectKeyword.value : objectKeyword.value

  if (!type || !keyword || keyword.length < 1) {
    if (target === 'subject') subjectResults.value = []
    else objectResults.value = []
    return
  }

  clearTimeout(searchTimer)
  searchTimer = setTimeout(async () => {
    try {
      const res = await request.get('/api/admin/guqin/kg-builder/entity/search', {
        params: { type, q: keyword, limit: 10 }
      })
      if (res.code === 200) {
        if (target === 'subject') subjectResults.value = res.data.results || []
        else objectResults.value = res.data.results || []
      }
    } catch (e) {
      console.error('搜索失败', e)
    }
  }, 300)
}

const selectEntity = (target, item) => {
  if (target === 'subject') {
    relationForm.subjectId = item.id
    relationForm.subjectName = item.name
    subjectKeyword.value = `${item.name} (ID: ${item.id})`
    subjectResults.value = []
  } else {
    relationForm.objectId = item.id
    relationForm.objectName = item.name
    objectKeyword.value = `${item.name} (ID: ${item.id})`
    objectResults.value = []
  }
}

const clearSubject = () => {
  relationForm.subjectId = ''
  relationForm.subjectName = ''
  subjectKeyword.value = ''
  subjectResults.value = []
}

const clearObject = () => {
  relationForm.objectId = ''
  relationForm.objectName = ''
  objectKeyword.value = ''
  objectResults.value = []
}

const resetRelationForm = () => {
  relationForm.relationType = ''
  relationForm.subjectId = ''
  relationForm.subjectName = ''
  relationForm.objectId = ''
  relationForm.objectName = ''
  subjectKeyword.value = ''
  objectKeyword.value = ''
  subjectResults.value = []
  objectResults.value = []
}

const submitRelation = async () => {
  if (!relationForm.relationType) {
    ElMessage.warning('请选择关系类型')
    return
  }
  if (!relationForm.subjectType || !relationForm.subjectId) {
    ElMessage.warning('请选择主体实体')
    return
  }
  if (!relationForm.objectType || !relationForm.objectId) {
    ElMessage.warning('请选择客体实体')
    return
  }

  submittingRelation.value = true
  try {
    const res = await request.post('/api/admin/guqin/kg-builder/relation', {
      subject_type: relationForm.subjectType,
      subject_id: relationForm.subjectId,
      relation_type: relationForm.relationType,
      object_type: relationForm.objectType,
      object_id: relationForm.objectId
    })

    if (res.code === 200) {
      ElMessage.success(`✅ ${res.message || '关系添加成功'}`)
      relationForm.subjectId = ''
      relationForm.subjectName = ''
      relationForm.objectId = ''
      relationForm.objectName = ''
      subjectKeyword.value = ''
      objectKeyword.value = ''
      subjectResults.value = []
      objectResults.value = []
    } else {
      ElMessage.error(res.message || '添加失败')
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '请求失败')
  } finally {
    submittingRelation.value = false
  }
}

// ============================================================
// 删除实体相关
// ============================================================

const searchDeleteEntity = async () => {
  const keyword = deleteEntityKeyword.value.trim()
  if (!deleteEntityForm.type || !keyword) {
    deleteEntityResults.value = []
    return
  }
  try {
    const res = await request.get('/api/admin/guqin/kg-builder/entity/search', {
      params: { type: deleteEntityForm.type, q: keyword, limit: 10 }
    })
    if (res.code === 200) {
      deleteEntityResults.value = res.data.results || []
    }
  } catch (e) {
    console.error('搜索失败', e)
  }
}

const selectDeleteEntity = (item) => {
  deleteEntityForm.id = item.id
  deleteEntityForm.name = item.name
  deleteEntityKeyword.value = `${item.name} (编号: ${item.id})`
  deleteEntityResults.value = []
}

const clearDeleteEntity = () => {
  deleteEntityForm.id = ''
  deleteEntityForm.name = ''
  deleteEntityKeyword.value = ''
  deleteEntityResults.value = []
}

const submitDeleteEntity = async () => {
  if (!deleteEntityForm.type || !deleteEntityForm.id) {
    ElMessage.warning('请选择要删除的实体')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除实体「${deleteEntityForm.name}」吗？该实体的所有关系也将被删除！`,
      '警告',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return // 用户取消
  }
  
  deletingEntity.value = true
  try {
    const res = await request.delete('/api/admin/guqin/kg-builder/entity', {
      data: {
        entity_type: deleteEntityForm.type,
        entity_id: deleteEntityForm.id
      }
    })
    if (res.code === 200) {
      ElMessage.success(res.message)
      clearDeleteEntity()
      fetchEntityCount(entityForm.type)
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '请求失败')
  } finally {
    deletingEntity.value = false
  }
}

// ============================================================
// 删除关系相关
// ============================================================

const searchDeleteSubject = async () => {
  const keyword = deleteSubjectKeyword.value.trim()
  if (!deleteRelationForm.subjectType || !keyword) {
    deleteSubjectResults.value = []
    return
  }
  try {
    const res = await request.get('/api/admin/guqin/kg-builder/entity/search', {
      params: { type: deleteRelationForm.subjectType, q: keyword, limit: 10 }
    })
    if (res.code === 200) {
      deleteSubjectResults.value = res.data.results || []
    }
  } catch (e) {
    console.error('搜索失败', e)
  }
}

const searchDeleteObject = async () => {
  const keyword = deleteObjectKeyword.value.trim()
  if (!deleteRelationForm.objectType || !keyword) {
    deleteObjectResults.value = []
    return
  }
  try {
    const res = await request.get('/api/admin/guqin/kg-builder/entity/search', {
      params: { type: deleteRelationForm.objectType, q: keyword, limit: 10 }
    })
    if (res.code === 200) {
      deleteObjectResults.value = res.data.results || []
    }
  } catch (e) {
    console.error('搜索失败', e)
  }
}

const selectDeleteSubject = (item) => {
  deleteRelationForm.subjectId = item.id
  deleteRelationForm.subjectName = item.name
  deleteSubjectKeyword.value = `${item.name} (编号: ${item.id})`
  deleteSubjectResults.value = []
}

const selectDeleteObject = (item) => {
  deleteRelationForm.objectId = item.id
  deleteRelationForm.objectName = item.name
  deleteObjectKeyword.value = `${item.name} (编号: ${item.id})`
  deleteObjectResults.value = []
}

const clearDeleteSubject = () => {
  deleteRelationForm.subjectId = ''
  deleteRelationForm.subjectName = ''
  deleteSubjectKeyword.value = ''
  deleteSubjectResults.value = []
}

const clearDeleteObject = () => {
  deleteRelationForm.objectId = ''
  deleteRelationForm.objectName = ''
  deleteObjectKeyword.value = ''
  deleteObjectResults.value = []
}

const submitDeleteRelation = async () => {
  const { relationType, subjectType, subjectId, objectType, objectId } = deleteRelationForm
  if (!relationType || !subjectType || !subjectId || !objectType || !objectId) {
    ElMessage.warning('请完整填写所有字段')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除关系「${subjectType}:${subjectId} -[${relationType}]-> ${objectType}:${objectId}」吗？`,
      '警告',
      { confirmButtonText: '确定删除', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }
  
  deletingRelation.value = true
  try {
    const res = await request.delete('/api/admin/guqin/kg-builder/relation', {
      data: {
        subject_type: subjectType,
        subject_id: subjectId,
        relation_type: relationType,
        object_type: objectType,
        object_id: objectId
      }
    })
    if (res.code === 200) {
      ElMessage.success(res.message)
      clearDeleteSubject()
      clearDeleteObject()
    } else {
      ElMessage.error(res.message || '删除失败')
    }
  } catch (error) {
    ElMessage.error(error.response?.data?.message || '请求失败')
  } finally {
    deletingRelation.value = false
  }
}

// ============================================================
// 初始化
// ============================================================

onMounted(() => {
  // 添加实体默认类型
  if (types.value.length > 0) {
    entityForm.type = types.value[0]
    entityForm.propertiesText = PROPERTY_TEMPLATES[types.value[0]] || '{}'
    fetchEntityCount(types.value[0])
  }
  // 添加关系默认类型
  if (types.value.length > 0) {
    relationForm.subjectType = types.value[0]
    relationForm.objectType = types.value[0]
  }
  // 删除实体默认类型
  if (types.value.length > 0) {
    deleteEntityForm.type = types.value[0]
  }
  // 删除关系默认类型
  if (types.value.length > 0) {
    deleteRelationForm.subjectType = types.value[0]
    deleteRelationForm.objectType = types.value[0]
  }
})
</script>

<style scoped>
.link-list {
  min-height: 32px;
  padding: 4px 0;
}

.search-results {
  max-height: 200px;
  overflow-y: auto;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  margin-top: 4px;
  background: #fff;
}

.result-item {
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid #f0f0f0;
  transition: background 0.2s;
}

.result-item:hover {
  background: #ecf5ff;
}

.result-id {
  color: #909399;
  font-size: 12px;
}

.result-alias {
  color: #909399;
  font-size: 12px;
  background: #f4f4f5;
  padding: 1px 8px;
  border-radius: 10px;
  margin-left: 8px;
}

.result-empty {
  padding: 12px;
  text-align: center;
  color: #909399;
}

.el-tabs--border-card {
  border-radius: 8px;
}
</style>