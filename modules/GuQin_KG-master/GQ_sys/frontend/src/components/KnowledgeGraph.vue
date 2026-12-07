<template>
  <div class="knowledge-graph">
    <div class="search-panel">
      <div class="search-controls">
        <div class="search-input-group">
          <input 
            v-model="searchKeyword" 
            type="text" 
            placeholder="请输入关键词搜索"
            @keyup.enter="handleSearch"
          >
          <div class="node-types-selection">
            <label>
              <input 
                type="checkbox" 
                v-model="selectAllSearchTypes" 
                @change="handleSelectAllTypes"
              >
              全选
            </label>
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
        <div class="search-options">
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
          <div class="limit-selector">
            <span>返回数量：</span>
            <select v-model="searchLimit">
              <option value="20">20</option>
              <option value="50">50</option>
              <option value="100">100</option>
              <option value="200">200</option>
              <option value="500">500</option>
            </select>
          </div>
        </div>
        <div class="button-group">
          <button @click="handleSearch" class="search-btn">搜索</button>
          <button @click="resetToDefault" class="reset-btn">热门搜索</button>
        </div>
      </div>
    </div>

    <div class="graph-container" ref="graphContainer"></div>

    <div v-if="selectedNode" class="node-info-panel">
      <div class="panel-header">
        <template v-if="!showRecommendations">
          <div class="header-content">
            <h3>节点信息</h3>
            <div class="header-buttons">
              <button @click="showRecommendationsPanel" class="recommend-btn">猜你喜欢</button>
              <button @click="closeNodeInfo" class="close-btn">&times;</button>
            </div>
          </div>
        </template>
        <template v-else>
          <div class="header-content">
            <div class="back-button-container">
              <button @click="backToNodeInfo" class="back-btn">&larr; 返回</button>
              <h3>猜你喜欢</h3>
            </div>
            <button @click="closeNodeInfo" class="close-btn">&times;</button>
          </div>
        </template>
      </div>
      
      <div class="node-info-content" v-if="!showRecommendations">
        <h4>{{ selectedNodeInfo.label }}</h4>
        <div class="node-properties">
          <div class="property-item">
            <span class="property-key">类型：</span>
            <span class="property-value">{{ selectedNodeInfo.nodeType }}</span>
          </div>
          <!-- 动态渲染属性 -->
          <div v-for="(value, key) in selectedNodeInfo.properties" 
              :key="key" 
              class="property-item">
            <span class="property-key">{{ key }}：</span>
            <span class="property-value">{{ value }}</span>
          </div>
        </div>
        <div class="node-actions">
          <div class="expansion-controls">
            <h5>扩展选项</h5>
            <div class="expansion-types">
              <label>
                <input type="checkbox" v-model="selectAllExpansionTypes" @change="handleSelectAllExpansionTypes">
                全选
              </label>
              <div class="type-checkboxes">
                <label v-for="type in nodeTypes" :key="type">
                  <input 
                    type="checkbox" 
                    v-model="selectedExpansionTypes" 
                    :value="type"
                    @change="handleExpansionTypeSelection"
                  >
                  {{ type }}
                </label>
              </div>
            </div>
            <div class="expansion-mode">
              <label>
                <input 
                  type="radio" 
                  v-model="expansionMode" 
                  value="single" 
                  name="expansionMode"
                > 单独扩展
              </label>
              <label>
                <input 
                  type="radio" 
                  v-model="expansionMode" 
                  value="preserve" 
                  name="expansionMode"
                > 保留扩展
              </label>
            </div>
            <button 
              @click="expandNode" 
              :disabled="!selectedNode || (!selectAllExpansionTypes && selectedExpansionTypes.length === 0)"
              class="expand-btn"
            >
              扩展节点
            </button>
          </div>
        </div>
      </div>
      
      <!-- 猜你喜欢内容 -->
      <div class="recommendations-content" v-else>
        <!-- 未登录状态显示登录提示 -->
        <div v-if="!isUserLoggedIn" class="login-required">
          <div class="login-message">
            <h4>不好意思，该功能需要登录使用</h4>
            <p>请登录后体验个性化推荐功能</p>
            <div class="login-buttons">
              <button @click="handleLogin" class="login-btn">登录</button>
              <button @click="handleRegister" class="register-btn">注册</button>
            </div>
            <p class="register-hint">没有账户？点击注册</p>
          </div>
        </div>
        
        <!-- 已登录状态显示推荐内容 -->
        <div v-else class="recommendation-list">
          <h4>基于"{{ selectedNodeInfo.label }}"的推荐</h4>
          
          <!-- 加载中状态 -->
          <div v-if="isLoadingRecommendations" class="loading-placeholder">
            <p>正在为您计算推荐内容...</p>
          </div>
          
          <!-- 推荐结果为空 -->
          <div v-else-if="allRecommendedNodes.length === 0" class="empty-recommendations">
            <p>暂无相关推荐，请尝试选择其他节点</p>
          </div>
          
          <!-- 推荐结果 -->
          <template v-else>
            <div class="recommendation-navigation">
              <button 
                class="nav-btn prev-btn" 
                @click="showPreviousBatch"
                :disabled="allRecommendedNodes.length <= 3"
              >
                上一批
              </button>
              <button 
                class="nav-btn next-btn" 
                @click="showNextBatch"
                :disabled="allRecommendedNodes.length <= 3"
              >
                换一批
              </button>
            </div>
            
            <ul class="recommendation-items">
              <li v-for="item in currentBatchNodes" 
                  :key="item.node.id" 
                  class="recommendation-item"
                  @click="confirmAndHandleRecommendation(item.node)"
                  @mouseenter="startNodeBlink(item.node)"
                  @mouseleave="stopNodeBlink(item.node)">
                <div class="recommendation-icon" :style="{backgroundColor: nodeColors[item.node.type] || '#999'}"></div>
                <div class="recommendation-info">
                  <div class="recommendation-title">{{ item.node.label }}</div>
                  <div class="recommendation-type">{{ item.node.type }}</div>
                  <div class="recommendation-desc">
                    推荐指数: {{ Math.round(item.score * 100) / 100 }}
                  </div>
                </div>
              </li>
            </ul>
          </template>
        </div>
      </div>
    </div>

    <div class="legend-panel">
      <h4>节点类型图例</h4>
      <div class="legend-items">
        <div v-for="(color, type) in nodeColors" :key="type" class="legend-item">
          <span class="color-dot" :style="{ backgroundColor: color }"></span>
          <span class="type-label">{{ type }}</span>
        </div>
      </div>
    </div>

    <!-- 添加确认对话框 -->
    <div v-if="showConfirmDialog" class="confirm-dialog" @click="handleCancel">
      <div class="confirm-dialog-content" @click.stop>
        <h3>将前往探索节点"{{ confirmDialogNode?.label }}"</h3>
        <p>你确定吗？</p>
        <div class="confirm-dialog-buttons">
          <button class="confirm-btn" @click="handleConfirm">确定</button>
          <button class="cancel-btn" @click="handleCancel">取消</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed, onUnmounted } from 'vue'
import { Network } from 'vis-network'
import { DataSet } from 'vis-data'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user' // 引入用户状态管理
import {ElLoading} from 'element-plus'

// 获取 router 实例
const router = useRouter()
const userStore = useUserStore(); // 使用用户状态管理

// 状态变量
const searchKeyword = ref('')
const selectedNodeTypes = ref([])
const searchMode = ref('exact')
const expansionMode = ref('single')
const selectedNode = ref(null)
const selectedExpansionTypes = ref([])
const selectAllSearchTypes = ref(true)
const selectAllExpansionTypes = ref(true)
const graphContainer = ref(null)
const showRecommendations = ref(false)
const lastRecommendationNodeId = ref(null) // 添加新的状态来跟踪最后一个请求推荐的节点ID
const isUserLoggedIn = ref(false)
const userData = ref(null)
const allRecommendedNodes = ref([])
const currentBatchIndex = ref(0)
const isLoadingRecommendations = ref(false)
const isSearching = ref(false)
const searchLimit = ref(100)

// 添加闪烁动画相关的变量
const blinkInterval = ref(null);
const originalNodeColor = ref(null);

// 添加新的响应式状态
const showConfirmDialog = ref(false);
const confirmDialogNode = ref(null);

// 图实例
let network = null
let nodes = new DataSet([])
let edges = new DataSet([])


// 节点类型列表（从后端获取或配置）
const nodeTypes = ref([])

// 统一的配置管理
const graphConfig = {
  nodeSize: 18,
  colors: {
    nodes: {
      '历史人物': '#f07c82',
      '发行物': '#C5D068',
      '古琴乐器': '#F3A2AD',
      '古琴技法': '#9b1e64',
      '古琴琴家': '#82111f',
      '古琴音乐作品': '#fb8b05',
      '古琴音乐作品合集': '#162955',
      '琴曲谱集': '#805315',
      '相关团体': '#2e317c',
      '相关记载': '#f1ca17'
    },
    edges: {
      default: '#666',
      highlight: '#000'
    }
  },
  network: {
    autoResize: true, // 自动调整大小
    height: '100%',   // 设置高度为100%
    width: '100%',    // 设置宽度为100%
    nodes: {
      shape: 'dot',
      font: {
        size: 20,
        color: '#333'
      },
      borderWidth: 2,
      shadow: true,
      scaling: {
        min: 18,
        max: 30
      }
    },
    edges: {
      width: 1,
      arrows: {
        to: { enabled: true, scaleFactor: 0.5 }
      },
      font: {
        size: 20,
        align: 'middle',
        color: '#333',
        strokeWidth: 2,
        strokeColor: '#ffffff',
        background: 'rgba(255,255,255,0.7)'
      }
    },
    physics: {
      stabilization: {
        enabled: true,
        iterations: 100
      },
      barnesHut: {
        gravitationalConstant: -10000,
        springConstant: 0.01,
        springLength: 25
      }
    },
    interaction: {
      hover: true,
      hoverConnectedEdges: true,
      tooltipDelay: 500,
      zoomView: true,    // 允许缩放
      dragView: true     // 允许拖动
    }
  }
}

// 工具函数
const utils = {
  // 处理节点数据
  processNode(node) {
    if (!node) {
      console.warn('无效的节点数据:', node);
      return null;
    }

    const nodeType = node.type;
    const properties = node.properties || {};
    const tooltipText = this.buildTooltip(nodeType, properties);

    return {
      id: node.id,
      type: nodeType,
      label: properties.主名称 || nodeType,
      properties: properties,
      color: this.getNodeColors(nodeType),
      size: graphConfig.nodeSize,
      title: tooltipText
    };
  },

  // 处理边数据
  processEdge(edge) {
    if (!edge) {
      console.warn('无效的边数据');
      return null;
    }

    const fromId = edge.from || (edge.start_node && edge.start_node.id);
    const toId = edge.to || (edge.end_node && edge.end_node.id);

    if (!fromId || !toId) {
      console.warn('边数据不完整:', edge);
      return null;
    }
    
    // 改进ID生成逻辑，添加边类型和随机数防止冲突
    const edgeId = edge.id || 
                   `${fromId}-${edge.label || 'relation'}-${toId}-${Math.floor(Math.random() * 10000)}`;

    return {
      id: edgeId,
      from: fromId,
      to: toId,
      label: edge.label,
      arrows: {
        to: { enabled: true, scaleFactor: 0.5 }
      },
      color: {
        color: graphConfig.colors.edges.default,
        highlight: graphConfig.colors.edges.highlight
      },
      font: {
        size: 20,  // 调整为更合理的值
        align: 'middle',
        color: '#333',
        strokeWidth: 2,  // 添加描边使文字更清晰
        strokeColor: '#ffffff',
        background: 'rgba(255,255,255,0.7)'
      }
    };
  },

  // 构建节点提示信息
  buildTooltip(nodeType, properties) {
    const tooltipParts = [`类型：${nodeType}`];
    const fields = ['主名称', '别名', '简介'];
    

    fields.forEach(field => {
      if (properties[field]) {
        tooltipParts.push(field === '主名称' 
          ? `名称：${properties[field]}` 
          : `${field}：${properties[field]}`);
      }
    });

    return tooltipParts.join('\n');
  },

  // 获取节点颜色配置
  getNodeColors(nodeType) {
    const color = graphConfig.colors.nodes[nodeType] || '#999999';
    return {
      background: color,
      border: color,
      highlight: {
        background: color,
        border: '#000000'
      },
      hover: {
        background: color,
        border: '#000000'
      }
    };
  },

  // 错误处理
  handleError(error, context) {
    console.error(`${context}出错:`, error);
  }
};

// 删除重复的定义部分，保留下面正确的一段
const nodeColors = {
  '历史人物': '#f07c82',    // 香叶红
  '发行物': '#C5D068',      // 毛绿
  '古琴乐器': '#F3A2AD',    // 青灰
  '古琴技法': '#9b1e64',    // 苋菜紫
  '古琴琴家': '#82111f',    // 殷红
  '古琴音乐作品': '#fb8b05', // 万寿菊黄
  '古琴音乐作品合集': '#162955', // 橄榄黄绿
  '琴曲谱集': '#805315',    // 茄皮紫
  '相关团体': '#2e317c',    // 满天星紫
  '相关记载': '#f1ca17'     // 柚黄
}

// 节点大小配置
const nodeSizes = {
  exact: 30,      // 完全匹配
  high: 24,       // 高度相关
  medium: 18      // 中度相关
}

// 网络图配置
const options = {
  nodes: {
    shape: 'dot',
    font: {
      size: 20,
      color: '#333'
    },
    borderWidth: 2,
    shadow: true,
    scaling: {
      min: 18,
      max: 30
    }
  },
  edges: {
    width: 1,
    color: { color: '#666', highlight: '#000' },
    arrows: {
      to: { enabled: true, scaleFactor: 0.5 }
    },
    font: {
      size: 20,  // 调整为更合理的值
      align: 'middle',
      color: '#333',
      strokeWidth: 2,  // 添加描边使文字更清晰
      strokeColor: '#ffffff',
      background: 'rgba(255,255,255,0.7)'
    }
  },
  physics: {
    stabilization: false,
    barnesHut: {
      gravitationalConstant: -10000,
      springConstant: 0.01,
      springLength: 25
    }
  },
  interaction: {
    hover: true,
    hoverConnectedEdges: true,
    tooltipDelay: 1000
  }
}

// 添加恢复默认的方法和初始状态记录
onMounted(async () => {
  // 初始化网络图谱
  initNetwork();
  
  // 从后端获取节点类型
  await fetchNodeTypes();
  
  // 尝试获取默认图谱数据
  await fetchDefaultGraph();
  
  // 检查用户登录状态
  await checkUserLogin();
  
  // 记录初始状态
  initialState.selectAllSearchTypes = selectAllSearchTypes.value;
  initialState.searchMode = searchMode.value;
  initialState.searchLimit = searchLimit.value;
  
  // 添加窗口大小变化监听
  window.addEventListener('resize', handleResize);
})

// 在 onUnmounted 中移除事件监听
onUnmounted(() => {
  window.removeEventListener('resize', handleResize);
})

// 添加窗口大小变化处理函数
const handleResize = () => {
  if (network && graphContainer.value) {
    network.redraw();
    network.fit();
  }
}

// 添加初始状态对象
const initialState = {
  selectAllSearchTypes: true,
  searchMode: 'exact',
  searchLimit: '100'
}

// 添加获取默认图谱的方法
const fetchDefaultGraph = async () => {
  try {
    const loadingInstance = ElLoading.service({
      target: graphContainer.value,
      text: '加载默认图谱...'
    });
    
    const response = await fetch('http://localhost:5000/api/knowledge-graph/default-graph');
    
    if (!response.ok) {
      throw new Error(`获取默认图谱失败: ${response.status}`);
    }
    
    const data = await response.json();
    
    if (data && data.nodes && data.nodes.length > 0) {
      updateGraph(data.nodes, data.edges || []);
      
      // 优化布局
      if (network) {
        network.stabilize(100);
      }
    }
    
    loadingInstance.close();
  } catch (error) {
    console.error('获取默认图谱出错:', error);
  }
}

// 添加恢复默认图谱的方法
const resetToDefault = async () => {
  // 重置搜索参数
  selectAllSearchTypes.value = initialState.selectAllSearchTypes;
  searchMode.value = initialState.searchMode;
  searchLimit.value = initialState.searchLimit;
  
  // 清空搜索关键词
  searchKeyword.value = '';
  
  // 清除选中的节点
  selectedNode.value = null;
  
  // 获取默认图谱数据
  await fetchDefaultGraph();
}

// 初始化网络图
onMounted(async () => {
  const container = graphContainer.value
  const data = { nodes, edges }
  
  // 创建网络图实例
  network = new Network(container, data, graphConfig.network)
  
  // 调整大小函数
  const resizeNetwork = () => {
    if (network && container) {
      const rect = container.getBoundingClientRect()
      network.setSize(rect.width, rect.height)
      network.redraw()
      network.fit() // 适应视图
    }
  }
  
  // 初始调整大小
  setTimeout(resizeNetwork, 100)
  
  // 监听窗口大小变化
  window.addEventListener('resize', resizeNetwork)
  
  // 节点点击事件
  network.on('click', (params) => {
    if (params.nodes.length > 0) {
      const nodeId = params.nodes[0]
      const node = nodes.get(nodeId)
      
      // 如果点击了新的节点，并且不是之前请求推荐的节点，则重置推荐状态
      if (nodeId !== lastRecommendationNodeId.value) {
        showRecommendations.value = false
        allRecommendedNodes.value = []
      }
      
      selectedNode.value = node
      
      // 重置扩展选项为全选状态
      selectAllExpansionTypes.value = true
      selectedExpansionTypes.value = []
      
      // 高亮显示选中的节点
      nodes.update({
        id: nodeId,
        color: {
          ...node.color,
          border: '#000000',
          highlight: {
            background: nodeColors[node.type] || '#999999',
            border: '#000000'
          }
        }
      })
    } else {
      // 点击空白处时取消节点选择
      if (selectedNode.value) {
        const prevNode = nodes.get(selectedNode.value.id)
        if (prevNode) {
          nodes.update({
            id: prevNode.id,
            color: {
              ...prevNode.color,
              border: nodeColors[prevNode.type] || '#666666'
            }
          })
        }
      }
      selectedNode.value = null
      showRecommendations.value = false
      allRecommendedNodes.value = []
      lastRecommendationNodeId.value = null
    }
  })
  
  // 在组件销毁时移除事件监听器
  onUnmounted(() => {
    window.removeEventListener('resize', resizeNetwork)
  })

  // 加载节点类型
  await loadNodeTypes()
  
  // 检查用户登录状态
  await checkUserLogin()
  console.log("组件挂载时的登录状态:", isUserLoggedIn.value)
})

// 加载节点类型
const loadNodeTypes = async () => {
  try {
    const response = await fetch('http://localhost:5000/api/knowledge-graph/node-types')
    if (!response.ok) {
      throw new Error('获取节点类型失败')
    }
    const data = await response.json()
    nodeTypes.value = data.types
  } catch (error) {
    console.error('获取节点类型出错:', error)
  }
}

// 修改处理搜索全选变化的函数
const handleSelectAllTypes = (event) => {
  // 强制保持全选状态为选中
  selectAllSearchTypes.value = true
  // 清空其他选择
  selectedNodeTypes.value = []
}

// 修改处理单个节点类型选择变化的函数
const handleNodeTypeChange = () => {
  if (selectedNodeTypes.value.length === 0) {
    // 当没有选中任何类型时，自动选中全选
    selectAllSearchTypes.value = true
  } else {
    // 当选中任何其他类型时，取消全选
    selectAllSearchTypes.value = false
  }
}

// 关闭节点信息面板
const closeNodeInfo = () => {
  if (selectedNode.value) {
    const node = nodes.get(selectedNode.value.id)
    if (node) {
      nodes.update({
        id: node.id,
        color: {
          ...node.color,
          border: nodeColors[node.type] || '#666666'
        }
      })
    }
  }
  selectedNode.value = null
  showRecommendations.value = false
  allRecommendedNodes.value = []
  lastRecommendationNodeId.value = null
}

// 点击猜你喜欢按钮
const showRecommendationsPanel = async () => {
  if (!selectedNode.value) return;
  
  // 记录当前请求推荐的节点ID
  lastRecommendationNodeId.value = selectedNode.value.id;
  
  // 设置显示推荐面板
  showRecommendations.value = true;
  isLoadingRecommendations.value = true;
  
  try {
    // 检查用户是否登录
    const loggedIn = await checkUserLogin();
    console.log(`checkUserLogin 返回: ${loggedIn}, 当前 isUserLoggedIn 状态: ${isUserLoggedIn.value}`);
    
    // 如果用户已登录且有选中节点，获取推荐
    if (loggedIn && selectedNode.value) {
      console.log("用户已登录，开始获取推荐...");
      
      // 检查userData是否存在必要的偏好数据
      if (userData.value?.preferences) {
        // 获取当前选中节点的类型，并计算对应的偏好系数
        const nodeType = selectedNode.value.type;
        const preferenceField = getPreferenceField(nodeType);
        const preferenceValue = getUserPreference(nodeType);
        
        // 获取推荐
        await getRecommendations();
      } else {
        console.warn("用户数据中缺少preferences对象，将使用默认偏好值");
        await getRecommendations();
      }
    } else {
      console.log("用户未登录或未选择节点，不获取推荐");
      allRecommendedNodes.value = [];
    }
  } catch (error) {
    console.error("获取推荐出错:", error);
    allRecommendedNodes.value = [];
  } finally {
    isLoadingRecommendations.value = false;
  }
}

// 返回节点信息
const backToNodeInfo = () => {
  showRecommendations.value = false;
}

// 修改搜索处理函数
const handleSearch = async () => {
  try {
    const loadingInstance = ElLoading.service({
      target: '.knowledge-graph',
      text: '正在搜索...',
      background: 'rgba(255, 255, 255, 0.8)'
    })
    const searchTypes = selectAllSearchTypes.value ? 
      nodeTypes.value :  // 如果是全选状态，使用所有类型
      selectedNodeTypes.value  // 否则使用选中的类型

    const response = await fetch('http://localhost:5000/api/knowledge-graph/search', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${userStore.token}`
      },
      body: JSON.stringify({
        keywords: searchKeyword.value,
        node_types: searchTypes,
        search_mode: searchMode.value,
        is_all_selected: selectedNodeTypes.value.length === nodeTypes.value.length,
        limit: parseInt(searchLimit.value)
      })
    });

    if (!response.ok) {
      throw new Error('搜索请求失败');
    }

    const data = await response.json();
    
    // 预处理节点数据，添加清晰的类型标记
    if (data.nodes && Array.isArray(data.nodes)) {
      data.nodes = data.nodes.map(node => {
        return node;
      });
    }
    
    updateGraph(data.nodes, data.edges);
    loadingInstance.close();
  } catch (error) {
    console.error('搜索出错:', error);
  }
}

// 修改扩展选项的全选处理函数
const handleExpansionTypeSelection = () => {
  if (selectedExpansionTypes.value.length === 0) {
    // 当没有选中任何类型时，自动选中全选
    selectAllExpansionTypes.value = true
  } else {
    // 当选中任何其他类型时，取消全选
    selectAllExpansionTypes.value = false
  }
}

// 修改扩展选项的全选变化处理函数
const handleSelectAllExpansionTypes = (event) => {
  // 强制保持全选状态为选中
  selectAllExpansionTypes.value = true
  // 清空其他选择
  selectedExpansionTypes.value = []
}

// 修改扩展节点函数
const expandNode = async () => {
  if (!selectedNode.value) return

  try {
    // 获取要扩展的节点类型
    const expansionTypes = selectAllExpansionTypes.value ? 
      nodeTypes.value :  // 如果是全选状态，使用所有类型
      selectedExpansionTypes.value  // 否则使用选中的类型

    const nodeType = selectedNode.value.type;

    const response = await fetch('http://localhost:5000/api/knowledge-graph/expand', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${userStore.token}`
      },
      body: JSON.stringify({
        node_id: selectedNode.value.id,
        node_types: expansionTypes,
        expansion_mode: 'single',
        is_all_selected: expansionTypes.length === nodeTypes.value.length,
        target_node_type: nodeType
      })
    });

    if (!response.ok) {
      throw new Error(`扩展节点请求失败: ${response.status} ${response.statusText}`);
    }

    const data = await response.json();

    // 验证返回的数据格式
    if (!data || typeof data !== 'object') {
      throw new Error('返回的数据格式无效');
    }

    // 获取节点和边数据
    const newNodes = Array.isArray(data.nodes) ? data.nodes : [];
    const newEdges = Array.isArray(data.edges) ? data.edges : [];


    // 检查节点数据的完整性并处理
    const validNodes = newNodes.map(node => {
      try {
        // 使用API返回的id和label
        const nodeId = node.id;
        const nodeType = node.type;
        const properties = node.properties || {};

        const tooltipText = utils.buildTooltip(nodeType, properties);

        return {
          id: nodeId,
          type: nodeType,
          label: properties.主名称 || nodeType,
          properties: properties,
          color: {
            background: nodeColors[nodeType] || '#999999',
            border: nodeColors[nodeType] || '#666666',
            highlight: {
              background: nodeColors[nodeType] || '#999999',
              border: '#000000'
            },
            hover: {
              background: nodeColors[nodeType] || '#999999',
              border: '#000000'
            }
          },
          size: nodeSizes.medium,
          title: tooltipText.trim()
        };
      } catch (error) {
        console.error('处理节点数据时出错:', error, node);
        return null;
      }
    }).filter(node => node !== null);

    // 检查边数据的完整性并处理
    const validEdges = newEdges.map(edge => {
      try {
        // 获取边的起点和终点ID
        const fromId = edge.from || (edge.start_node && edge.start_node.id);
        const toId = edge.to || (edge.end_node && edge.end_node.id);

        if (!fromId || !toId) {
          console.warn('边数据不完整:', edge);
          return null;
        }
        return {
          id: edge.id || `${fromId}-${toId}`,
          from: fromId,
          to: toId,
          label: edge.label,
          arrows: {
            to: { enabled: true, scaleFactor: 0.5 }
          },
          color: {
            color: '#666',
            highlight: '#000'
          },
          font: {
            size: 20,  // 调整为更合理的值
            align: 'middle',
            color: '#333',
            strokeWidth: 2,  // 添加描边使文字更清晰
            strokeColor: '#ffffff',
            background: 'rgba(255,255,255,0.7)'
          }
        };
      } catch (error) {
        console.error('处理边数据时出错:', error, edge);
        return null;
      }
    }).filter(edge => edge !== null);


    // 如果没有有效数据，提前返回
    if (validNodes.length === 0 && validEdges.length === 0) {
      console.log('没有找到相关的节点和关系');
      return;
    }

    // 根据扩展模式处理数据
    if (expansionMode.value === 'single') {
      // 单独扩展模式：清除现有图形，只显示扩展结果
      // 检查当前选中的节点是否已经在validNodes中
      const currentNodeId = selectedNode.value.id;
      const nodeExists = validNodes.some(node => node.id === currentNodeId);
      
      if (!nodeExists) {
        // 只有当节点不存在于validNodes中时才添加
        const currentNode = nodes.get(currentNodeId);
        if (currentNode) {
          validNodes.unshift(currentNode);
        }
      }
      updateGraph(validNodes, validEdges);
    } else {
      // 保留扩展模式：将新节点和边添加到现有图形
      appendToGraph(validNodes, validEdges);
    }

    // 更新选中节点的视觉效果
    if (selectedNode.value) {
      const selectedNodeData = nodes.get(selectedNode.value.id);
      if (selectedNodeData) {
        nodes.update({
          id: selectedNodeData.id,
          color: {
            ...selectedNodeData.color,
            background: nodeColors[selectedNodeData.type] || '#999999',
            border: '#000000',
            highlight: {
              background: nodeColors[selectedNodeData.type] || '#999999',
              border: '#000000'
            }
          }
        });
      }
    }

    // 自动布局优化
    network.stabilize(100);
  } catch (error) {
    console.error('扩展节点出错:', error);
  }
}

// 修改updateGraph函数
const updateGraph = (newNodes, newEdges) => {
  if (!Array.isArray(newNodes) || !Array.isArray(newEdges)) {
    console.error('收到无效的图数据格式:', { newNodes, newEdges });
    return;
  }

  if (newNodes.length === 0) {
    console.log('搜索结果为空');
    nodes.clear();
    edges.clear();
    return;
  }

  try {
    // 先清空现有数据
    nodes.clear();
    edges.clear();
    
    // 确保清空操作完成后再添加新数据
    setTimeout(() => {
      try {
        const processedNodes = newNodes.map(node => utils.processNode(node)).filter(Boolean);
        const processedEdges = newEdges.map(edge => utils.processEdge(edge)).filter(Boolean);
        
        // 检查是否有重复ID
        const nodeIds = new Set();
        const uniqueProcessedNodes = [];
        
        processedNodes.forEach(node => {
          if (!nodeIds.has(node.id)) {
            nodeIds.add(node.id);
            uniqueProcessedNodes.push(node);
          } else {
            console.warn(`跳过重复节点ID: ${node.id}`);
          }
        });
        
        // 检查是否有重复的边ID
        const edgeIds = new Set();
        const uniqueProcessedEdges = [];
        
        processedEdges.forEach(edge => {
          if (!edgeIds.has(edge.id)) {
            edgeIds.add(edge.id);
            uniqueProcessedEdges.push(edge);
          } else {
            console.warn(`跳过重复边ID: ${edge.id}`);
          }
        });
        
        // 添加唯一节点和边
        nodes.add(uniqueProcessedNodes);
        edges.add(uniqueProcessedEdges);
        
        console.log(`已添加 ${uniqueProcessedNodes.length} 个节点和 ${uniqueProcessedEdges.length} 条边`);
        
        // 调整视图
        if (network) {
          setTimeout(() => {
            network.fit({
              animation: true
            });
          }, 200);
        }
      } catch (error) {
        console.error('处理和添加图形数据时出错:', error);
      }
    }, 100); // 给予100ms确保清空操作完成
  } catch (error) {
    utils.handleError(error, '添加数据到图形时');
  }
}

// 修改appendToGraph函数
const appendToGraph = (newNodes, newEdges) => {
  if (!Array.isArray(newNodes) || !Array.isArray(newEdges)) {
    console.error('收到无效的图数据格式:', { newNodes, newEdges });
    return;
  }

  if (newNodes.length === 0 && newEdges.length === 0) {
    console.log('没有新的节点或关系可添加');
    return;
  }

  try {
    const processedNodes = newNodes.map(node => utils.processNode(node)).filter(Boolean);
    const processedEdges = newEdges.map(edge => utils.processEdge(edge)).filter(Boolean);

    let addedNodes = 0;
    let addedEdges = 0;

    // 添加节点时检查是否已存在
    processedNodes.forEach(node => {
      try {
        if (!nodes.get(node.id)) {
          nodes.add(node);
          addedNodes++;
        } else {
          console.log(`节点已存在，跳过: ${node.id}`);
        }
      } catch (error) {
        console.warn(`添加节点时出错 (${node.id}):`, error);
      }
    });

    // 添加边时检查是否已存在
    processedEdges.forEach(edge => {
      try {
        if (!edges.get(edge.id)) {
          edges.add(edge);
          addedEdges++;
        } else {
          console.log(`边已存在，跳过: ${edge.id}`);
        }
      } catch (error) {
        console.warn(`添加边时出错 (${edge.id}):`, error);
      }
    });

    console.log(`已添加 ${addedNodes} 个新节点和 ${addedEdges} 条新边`);
    
    // 调整视图
    if (network) {
      setTimeout(() => {
        network.fit({
          animation: true
        });
      }, 200);
    }
  } catch (error) {
    utils.handleError(error, '追加数据到图形时');
  }
}

// 修改节点信息面板的显示
const selectedNodeInfo = computed(() => {
  if (!selectedNode.value) return null
  
  const properties = selectedNode.value.properties || {}
  const nodeType = selectedNode.value.type || '未知'
  
  // 创建一个新对象来存储要显示的属性
  const displayInfo = {}
  
  // 遍历所有属性，排除主名称和编号
  Object.entries(properties).forEach(([key, value]) => {
    if (key !== '主名称' && key !== '编号' && value) {
      displayInfo[key] = value
    }
  })
  
  return {
    nodeType,  // 用于显示类型
    label: properties.主名称 || '未命名',  // 用于显示标题
    properties: displayInfo  // 用于显示其他属性
  }
})

// 用于生成随机颜色，仅做演示用
const getRandomColor = () => {
  const colors = Object.values(nodeColors);
  return colors[Math.floor(Math.random() * colors.length)];
}

// 重写检查用户是否登录的函数
const checkUserLogin = async () => {
  console.log("开始检查用户登录状态...");
  try {
    // 使用Pinia store的isLoggedIn getter或state来获取登录状态
    const loggedIn = userStore.isLoggedIn;
    console.log("从Store获取用户登录状态:", loggedIn);
    
    if (!loggedIn) {
      console.log("用户未登录，设置未登录状态");
      isUserLoggedIn.value = false;
      userData.value = null;
      return false;
    }

    // 用户已登录，获取用户数据
    const currentUser = userStore.currentUser;
    console.log("从Store获取用户数据:", currentUser);
    
    if (!currentUser) {
      console.log("用户数据不存在，设置未登录状态");
      isUserLoggedIn.value = false;
      userData.value = null;
      return false;
    }
    
    // 设置为已登录状态
    isUserLoggedIn.value = true;
    userData.value = currentUser;
    
    // 检查用户偏好数据是否存在
    if (!userData.value.preferences) {
      console.warn("警告：用户数据中缺少preferences对象！将使用默认偏好值。");
    } else {
      console.log("用户偏好数据:", userData.value.preferences);
    }
    
    return true;
  } catch (error) {
    console.error('检查登录状态出错:', error);
    isUserLoggedIn.value = false;
    userData.value = null; 
    return false;
  }
}

// 转换节点类型到偏好字段
const getPreferenceField = (nodeType) => {
  const typeMap = {
    '古琴乐器': 'yueqi',
    '琴曲谱集': 'qinpu',
    '古琴技法': 'jifa',
    '古琴音乐作品': 'zuopin',
    '古琴音乐作品合集': 'heji',
    '相关记载': 'jizai',
    '古琴琴家': 'qinjia',
    '历史人物': 'renwu',
    '相关团体': 'tuanti',
    '发行物': 'faxingwu'
  };
  
  return typeMap[nodeType]; // 默认返回历史人物
}

// 更新获取用户对某类型节点的偏好系数的函数
const getUserPreference = (nodeType) => {
  // 如果未登录或没有用户数据，返回默认值
  if (!isUserLoggedIn.value || !userData.value) return 1.0;
  
  // 检查用户数据中是否有preferences对象
  if (!userData.value.preferences) {
    console.log(`用户数据中缺少preferences对象，使用默认值1.0`);
    return 1.0;
  }
  
  const preferenceField = getPreferenceField(nodeType);
  
  // 从preferences对象中获取偏好系数
  if (userData.value.preferences[preferenceField] === undefined) {
    console.log(`用户偏好中缺少 ${preferenceField} 字段，使用默认值1.0`);
    return 1.0;
  }
  
  // 返回用户对该类型的偏好系数
  const preferenceValue = parseFloat(userData.value.preferences[preferenceField]);
  console.log(`用户对${nodeType}的偏好系数: ${preferenceValue}`);
  return isNaN(preferenceValue) ? 1.0 : preferenceValue;
}

// 计算节点推荐评分
const calculateRecommendationScore = async (sourceNodeId, targetNodeId) => {
  try {
    // 获取目标节点
    const targetNode = nodes.get(targetNodeId);
    if (!targetNode) return 0;
    
    // 获取用户对目标节点类型的偏好系数
    const preferenceValue = getUserPreference(targetNode.type);
    
    // 从后端获取关系数量
    const response = await fetch('http://localhost:5000/api/knowledge-graph/relationships-count', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        source_id: sourceNodeId,
        target_id: targetNodeId
      })
    });

    if (!response.ok) {
      throw new Error('获取关系数量失败');
    }

    const data = await response.json();
    const directConnections = data.direct_count;
    const indirectConnections = data.indirect_count;
    
    // 计算最终评分
    const score = directConnections * preferenceValue + 
                  indirectConnections * preferenceValue * 0.5;
                  
    return score;
  } catch (error) {
    console.error('计算推荐评分出错:', error);
    return 0;
  }
}

// 获取推荐节点
const getRecommendations = async () => {
  if (!selectedNode.value) return;
  
  const sourceNodeId = selectedNode.value.id;
  
  try {
    const candidateNodes = new Set();
    
    // 获取所有直接相连的节点
    edges.forEach(edge => {
      if (edge.from === sourceNodeId) {
        candidateNodes.add(edge.to);
      } else if (edge.to === sourceNodeId) {
        candidateNodes.add(edge.from);
      }
    });
    
    // 计算所有候选节点的评分
    const scoredNodes = await Promise.all(
      Array.from(candidateNodes).map(async nodeId => {
        const node = nodes.get(nodeId);
        if (!node) return null;
        
        const score = await calculateRecommendationScore(sourceNodeId, nodeId);
        return {
          node: node,
          score: score
        };
      })
    );
    
    // 过滤掉null值并按评分降序排序
    const validScoredNodes = scoredNodes.filter(Boolean)
      .sort((a, b) => b.score - a.score);
    
    console.log('获取到的推荐节点数量:', validScoredNodes.length);
    
    // 存储所有推荐节点
    allRecommendedNodes.value = validScoredNodes;
    
    // 重置当前批次索引
    currentBatchIndex.value = 0;
    
  } catch (error) {
    console.error('获取推荐出错:', error);
    allRecommendedNodes.value = [];
  }
}

// 修改登录处理函数
const handleLogin = () => {
  try {
    // 使用 router.push 跳转到登录页面
    router.push('/login'); // 假设登录页面的路由是 /login
  } catch (error) {
    console.error('跳转到登录页面出错:', error);
  }
}

// 修改注册处理函数
const handleRegister = () => {
  try {
    // 跳转到登录页面，并附带查询参数以显示注册表单
    router.push({ path: '/login', query: { mode: 'register' } }); 
  } catch (error) {
    console.error('跳转到注册页面出错:', error);
  }
}

// 添加处理推荐点击的函数
const handleRecommendationClick = async (node) => {
  try {
    // 设置选中的节点
    selectedNode.value = node;
    
    // 设置为全选状态
    selectAllExpansionTypes.value = true;
    selectedExpansionTypes.value = [];
    
    // 设置为保留扩展模式
    expansionMode.value = 'preserve';
    
    // 关闭推荐面板，返回到节点信息面板
    showRecommendations.value = false;
    
    // 执行扩展节点操作
    await expandNode();
    
  } catch (error) {
    console.error('处理推荐点击出错:', error);
  }
}

// 添加节点闪烁效果的函数
const startNodeBlink = (node) => {
  if (!node || !node.id) return;
  
  // 保存原始颜色
  const targetNode = nodes.get(node.id);
  if (!targetNode) return;
  
  originalNodeColor.value = {...targetNode.color};
  
  // 设置闪烁间隔
  let isHighlight = false;
  blinkInterval.value = setInterval(() => {
    isHighlight = !isHighlight;
    nodes.update({
      id: node.id,
      color: {
        ...targetNode.color,
        background: isHighlight ? '#FFE082' : originalNodeColor.value.background,
        border: isHighlight ? '#FFA000' : originalNodeColor.value.border
      }
    });
  }, 800); // 每800毫秒切换一次颜色
}

const stopNodeBlink = (node) => {
  if (!node || !node.id) return;
  
  // 清除闪烁定时器
  if (blinkInterval.value) {
    clearInterval(blinkInterval.value);
    blinkInterval.value = null;
  }
  
  // 恢复原始颜色
  if (originalNodeColor.value) {
    nodes.update({
      id: node.id,
      color: originalNodeColor.value
    });
    originalNodeColor.value = null;
  }
}

// 修改确认对话框处理函数
const confirmAndHandleRecommendation = (node) => {
  confirmDialogNode.value = node;
  showConfirmDialog.value = true;
}

// 添加确认和取消处理函数
const handleConfirm = async () => {
  showConfirmDialog.value = false;
  if (confirmDialogNode.value) {
    await handleRecommendationClick(confirmDialogNode.value);
  }
}

const handleCancel = () => {
  showConfirmDialog.value = false;
  confirmDialogNode.value = null;
}

// 添加计算属性获取当前批次的节点
const currentBatchNodes = computed(() => {
  const start = currentBatchIndex.value * 3;
  const currentBatch = allRecommendedNodes.value.slice(start, start + 3);
  
  // 如果当前批次不足3个，从头开始补充
  if (currentBatch.length < 3 && allRecommendedNodes.value.length > 0) {
    const remaining = 3 - currentBatch.length;
    const supplementNodes = allRecommendedNodes.value.slice(0, remaining);
    return [...currentBatch, ...supplementNodes];
  }
  
  return currentBatch;
});

// 添加批次切换函数
const showNextBatch = () => {
  if (allRecommendedNodes.value.length <= 3) return;
  
  currentBatchIndex.value = (currentBatchIndex.value + 1) % Math.ceil(allRecommendedNodes.value.length / 3);
};

const showPreviousBatch = () => {
  if (allRecommendedNodes.value.length <= 3) return;
  
  currentBatchIndex.value = currentBatchIndex.value === 0 
    ? Math.ceil(allRecommendedNodes.value.length / 3) - 1 
    : currentBatchIndex.value - 1;
};
</script>

<style scoped>
.knowledge-graph {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  position: relative;
  overflow: hidden;
  border-radius: 4px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.07);
  background: #fff;
}

.search-panel {
  padding: 0.5rem;
  background: #fff;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.search-controls {
  display: flex;
  gap: 0.5rem;
  align-items: center;
  flex-wrap: wrap;
}

.search-input-group {
  display: flex;
  gap: 0.5rem;
  flex: 1;
  min-width: 250px;
}

.search-input-group input {
  flex: 1;
  padding: 0.4rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  font-size: 1rem;
}

.node-types-selection {
  display: flex;
  gap: 0.3rem;
  flex-wrap: wrap;
  font-size: 0.9rem;
}

.search-options {
  display: flex;
  gap: 1rem;
  align-items: center;
}

.search-mode {
  display: flex;
  gap: 0.5rem;
  font-size: 0.9rem;
}

.search-btn {
  padding: 0.4rem 0.8rem;
  background: #4CAF50;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.search-btn:hover {
  background: #45a049;
}

.graph-container {
  flex: 1;
  background: #f9f9f9;
  border: 1px solid #eee;
  border-top: none;
  min-height: 500px; /* 减小最小高度 */
  height: calc(88vh - 100px); /* 调整高度以适应外部容器 */
  width: 100%;
  overflow: hidden;
  position: relative;
  display: flex;
  justify-content: center;
  align-items: center;
}

/* 确保canvas充满容器 */
.graph-container .vis-network {
  width: 100% !important;
  height: 100% !important;
  position: absolute !important;
  top: 0 !important;
  left: 0 !important;
}

/* 确保canvas元素本身也有正确的尺寸 */
.graph-container canvas {
  width: 100% !important;
  height: 100% !important;
}

.node-info-panel {
  position: absolute;
  right: 1rem;
  top: 4rem;
  width: 280px; /* 稍微减少宽度 */
  background: white;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  border-radius: 4px;
  z-index: 1000;
  max-height: calc(100vh - 180px); /* 调整最大高度 */
  overflow-y: auto;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem;
  border-bottom: 1px solid #eee;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.header-buttons {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.recommend-btn {
  background: #2196F3;
  color: white;
  border: none;
  border-radius: 4px;
  padding: 0.3rem 0.6rem;
  font-size: 0.9rem;
  cursor: pointer;
}

.recommend-btn:hover {
  background: #1976D2;
}

.back-btn {
  background: none;
  border: none;
  color: #2196F3;
  font-size: 0.9rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  padding: 0.3rem;
}

.back-btn:hover {
  text-decoration: underline;
}

.back-button-container {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.close-btn {
  background: none;
  border: none;
  font-size: 1.5rem;
  cursor: pointer;
  color: #666;
}

.node-info-content {
  padding: 1rem;
}

.property-item {
  margin: 0.5rem 0;
}

.property-key {
  font-weight: bold;
  margin-right: 0.5rem;
}

.expansion-controls {
  margin-top: 1rem;
  padding-top: 1rem;
  border-top: 1px solid #eee;
}

.expansion-types {
  margin: 1rem 0;
}

.type-checkboxes {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.expansion-mode {
  margin: 1rem 0;
  display: flex;
  gap: 1rem;
}

.expand-btn {
  width: 100%;
  padding: 0.5rem;
  background: #2196F3;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.expand-btn:hover {
  background: #1976D2;
}

.expand-btn:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.legend-panel {
  position: absolute;
  left: 1rem;
  bottom: 7rem;
  background: rgba(255, 255, 255, 0.95);
  padding: 0.25rem;
  border-radius: 4px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  z-index: 1000;
}

.legend-panel h4 {
  margin: 0 0 0.25rem 0;
  font-size: 14px;
  color: #333;
}

.legend-items {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.5rem;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 12px;
}

.color-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  display: inline-block;
}

.type-label {
  color: #666;
}

/* 添加提示框样式 */
:deep(.vis-tooltip) {
  position: absolute;
  background-color: white;
  border: 1px solid #ddd;
  border-radius: 4px;
  padding: 8px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  max-width: 300px;
  z-index: 1000;
}

:deep(.tooltip-header) {
  font-size: 14px;
  font-weight: bold;
  margin-bottom: 8px;
  padding-bottom: 8px;
  border-bottom: 1px solid #eee;
}

:deep(.tooltip-content) {
  font-size: 12px;
}

:deep(.tooltip-content p) {
  margin: 4px 0;
}

:deep(.tooltip-content strong) {
  color: #666;
}

.recommendations-content {
  padding: 1rem;
}

.recommendation-list h4 {
  margin-top: 0;
  margin-bottom: 0.25rem;
  font-size: 1.1rem;
}

.recommendation-items {
  list-style: none;
  padding: 0;
  margin: 0.25rem 0;
}

.recommendation-item {
  display: flex;
  padding: 0.8rem;
  border-bottom: 1px solid #eee;
  cursor: pointer;
}

.recommendation-item:hover {
  background-color: #f5f5f5;
}

.recommendation-icon {
  width: 2.5rem;
  height: 2.5rem;
  border-radius: 50%;
  margin-right: 0.8rem;
  flex-shrink: 0;
}

.recommendation-info {
  display: flex;
  flex-direction: column;
}

.recommendation-title {
  font-weight: bold;
  margin-bottom: 0.3rem;
}

.recommendation-desc {
  font-size: 0.9rem;
  color: #666;
}

.login-required {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2rem 1rem;
  text-align: center;
}

.login-message {
  max-width: 90%;
}

.login-message h4 {
  margin-top: 0;
  margin-bottom: 1rem;
}

.login-buttons {
  display: flex;
  gap: 1rem;
  margin-top: 1.5rem;
  justify-content: center;
}

.login-btn, .register-btn {
  padding: 0.5rem 1.5rem;
  border: none;
  border-radius: 4px;
  font-weight: bold;
  cursor: pointer;
  transition: background-color 0.2s;
}

.login-btn {
  background-color: #2196F3;
  color: white;
}

.login-btn:hover {
  background-color: #1976D2;
}

.register-btn {
  background-color: white;
  color: #2196F3;
  border: 1px solid #2196F3;
}

.register-btn:hover {
  background-color: #f0f8ff;
}

.register-hint {
  margin-top: 1rem;
  font-size: 0.9rem;
  color: #666;
}

.recommendation-type {
  font-size: 0.8rem;
  color: #888;
  margin-bottom: 0.3rem;
}

.empty-recommendations {
  text-align: center;
  padding: 2rem 0;
  color: #666;
}

.loading-placeholder {
  text-align: center;
  padding: 1rem 0;
}

.confirm-dialog {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 2000;
}

.confirm-dialog-content {
  background: white;
  padding: 2rem;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
  text-align: center;
  max-width: 90%;
  width: 400px;
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(-20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.confirm-dialog-content h3 {
  margin: 0 0 1rem;
  color: #333;
  font-size: 1.2rem;
}

.confirm-dialog-buttons {
  display: flex;
  justify-content: center;
  gap: 1rem;
  margin-top: 1.5rem;
}

.confirm-btn, .cancel-btn {
  padding: 0.6rem 2rem;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  font-weight: bold;
  transition: all 0.2s;
}

.confirm-btn {
  background: #2196F3;
  color: white;
}

.confirm-btn:hover {
  background: #1976D2;
  transform: translateY(-1px);
}

.cancel-btn {
  background: #f5f5f5;
  color: #666;
}

.cancel-btn:hover {
  background: #e0e0e0;
  transform: translateY(-1px);
}

.recommendation-navigation {
  display: flex;
  justify-content: space-between;
  margin: 0 0;
  padding: 0 0;
}

.nav-btn {
  padding: 0.5rem 1rem;
  border: 1px solid #2196F3;
  border-radius: 4px;
  background: white;
  color: #2196F3;
  cursor: pointer;
  transition: all 0.2s;
  font-size: 0.9rem;
}

.nav-btn:hover:not(:disabled) {
  background: #f0f8ff;
  transform: translateY(-1px);
}

.nav-btn:disabled {
  border-color: #ccc;
  color: #ccc;
  cursor: not-allowed;
}

.prev-btn::before {
  content: "←";
  margin-right: 0.3rem;
}

.next-btn::after {
  content: "→";
  margin-left: 0.3rem;
}

.limit-selector {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.9rem;
}

.limit-selector select {
  padding: 0.3rem;
  border: 1px solid #ddd;
  border-radius: 4px;
  background: white;
}

/* 按钮组样式 */
.button-group {
  display: flex;
  gap: 10px;
}

/* 恢复默认按钮样式 */
.reset-btn {
  background-color: #6c757d;
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.reset-btn:hover {
  background-color: #5a6268;
}

/* 搜索按钮样式 */
.search-btn {
  background-color: #409EFF;
  color: white;
  border: none;
  padding: 8px 16px;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.3s;
}

.search-btn:hover {
  background-color: #66b1ff;
}
</style> 