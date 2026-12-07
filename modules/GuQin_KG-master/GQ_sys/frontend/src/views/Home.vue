<template>
  <div class="home">
    <h1 class="main-title">古琴知识系统</h1>
    
    <div class="feature-cards">
      <div class="feature-card knowledge-graph-card" @click="navigateToKnowledgeGraph">
        <div class="card-content">
          <h2>古琴知识图谱</h2>
          <p>探索古琴文化的关联网络，发现琴曲、流派、演奏技法等知识间的深层联系。通过可视化图谱，直观地了解古琴艺术的系统性知识。</p>
          <div class="card-footer">
            <el-button type="primary">开始探索 <el-icon><ArrowRight /></el-icon></el-button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ArrowRight } from '@element-plus/icons-vue'

const router = useRouter()

const navigateToKnowledgeGraph = () => {
  router.push('/knowledge-graph')
}
</script>

<style scoped>
.home {
  padding: 2rem;
  min-height: calc(100vh - 120px); /* 减去导航栏和页脚高度，防止滚动条引起的布局跳动 */
  background-color: #f5f7fa;
  overflow-x: hidden; /* 防止水平滚动 */
}

.main-title {
  text-align: center;
  color: #303133;
  margin-bottom: 3rem;
  font-size: 2.5rem;
  font-weight: 600;
}

.feature-cards {
  display: grid;
  grid-template-columns: 1fr; /* 固定为单列布局 */
  gap: 2rem;
  padding: 0 1rem;
  max-width: 600px;
  margin: 0 auto;
}

.feature-card {
  background: white;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  cursor: pointer;
  overflow: hidden;
  height: 100%; /* 确保两个卡片高度一致 */
}

.feature-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.15);
}

.card-content {
  padding: 2rem;
  display: flex;
  flex-direction: column;
  height: 100%;
}

.card-content h2 {
  color: #303133;
  margin-bottom: 1rem;
  font-size: 1.5rem;
  font-weight: 600;
}

.card-content p {
  color: #606266;
  line-height: 1.6;
  margin-bottom: 1.5rem;
  flex-grow: 1; /* 让段落占据剩余空间，使按钮对齐 */
}

.card-footer {
  display: flex;
  justify-content: flex-end;
  padding-top: 1rem;
}

.knowledge-graph-card {
  background: linear-gradient(135deg, #ffffff 0%, #f0f2f5 100%);
  border: 1px solid #ebeef5;
}

.qa-card {
  background: linear-gradient(135deg, #ffffff 0%, #f5f0f2 100%);
  border: 1px solid #ebeef5;
}

/* 响应式布局 */
@media (max-width: 768px) {
  .feature-cards {
    grid-template-columns: 1fr; /* 在小屏幕上变为单列 */
  }
}
</style> 