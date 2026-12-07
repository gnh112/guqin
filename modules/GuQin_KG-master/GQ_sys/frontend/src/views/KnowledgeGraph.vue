<template>
  <div class="knowledge-graph-view full-page-graph">
    <KnowledgeGraph />
  </div>
</template>

<script setup>
import KnowledgeGraph from '../components/KnowledgeGraph.vue'
</script>

<style>
/* 使用非scoped样式，确保能覆盖App.vue中的样式 */
.full-page-graph {
  padding: 0 !important;
  margin: 0 !important;
  max-width: 100% !important;
  width: 100% !important;
  height: 100vh !important;
  overflow: hidden !important;
}

/* 让父级的main元素也扩展为全宽 */
.full-page-graph ~ main,
.full-page-graph ~ .container,
main:has(.full-page-graph),
.container:has(.full-page-graph) {
  max-width: 90% !important;
  width: 90% !important;
  padding: 0 !important;
  margin: 0 !important;
  height: calc(95vh - 60px) !important;
  overflow: hidden !important;
}
</style>

<style scoped>
.knowledge-graph-view {
  padding: 0;
  margin: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  width: 100%;
  height: 100%;
}
</style> 