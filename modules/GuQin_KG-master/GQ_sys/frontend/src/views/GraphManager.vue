<template>
  <div class="graph-manager">
    <h1>图谱管理</h1>
    
    <div class="tabs">
      <button 
        @click="activeTab = 'entities'" 
        :class="['tab-btn', { active: activeTab === 'entities' }]"
      >
        实体管理
      </button>
      <button 
        @click="activeTab = 'relations'" 
        :class="['tab-btn', { active: activeTab === 'relations' }]"
      >
        关系管理
      </button>
    </div>
    
    <div class="tab-content">
      <GraphEntityManager v-if="activeTab === 'entities'" />
      <GraphRelationManager v-else-if="activeTab === 'relations'" />
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import GraphEntityManager from './GraphEntityManager.vue'
import GraphRelationManager from './GraphRelationManager.vue'

const activeTab = ref('entities')
</script>

<style scoped>
.graph-manager {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem;
}

h1 {
  margin-bottom: 1.5rem;
}

.tabs {
  display: flex;
  border-bottom: 2px solid #eee;
  margin-bottom: 2rem;
}

.tab-btn {
  padding: 0.75rem 1.5rem;
  border: none;
  background: none;
  cursor: pointer;
  font-size: 1.1rem;
  color: #666;
  border-bottom: 3px solid transparent;
  margin-bottom: -2px;
}

.tab-btn:hover {
  color: #333;
}

.tab-btn.active {
  color: #2196F3;
  border-bottom-color: #2196F3;
  font-weight: bold;
}

.tab-content {
  min-height: 500px;
}
</style> 