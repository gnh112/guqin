<template>
  <div class="kg-page">
    <header class="kg-page-header">
      <div>
        <h1 class="kg-page-title">Knowledge Graph Search</h1>
        <p class="kg-page-sub">Structured queries over the jianzipu knowledge graph</p>
      </div>
    </header>

    <!-- 搜索工具栏 -->
    <section class="kg-toolbar">
      <div class="kg-toolbar-row">
        <input
          v-model="searchKeyword"
          type="text"
          class="kg-search-input"
          placeholder="Enter keyword…"
          @keyup.enter="handleSearch"
        />

        <div class="kg-modes">
          <label class="kg-radio">
            <input type="radio" v-model="searchMode" value="exact" name="searchMode" />
            Exact match
          </label>
          <label class="kg-radio">
            <input type="radio" v-model="searchMode" value="extended" name="searchMode" />
            Related
          </label>
        </div>

        <label class="kg-limit">
          <span>Limit</span>
          <select v-model="searchLimit">
            <option value="20">20</option>
            <option value="50">50</option>
            <option value="100">100</option>
            <option value="200">200</option>
            <option value="500">500</option>
          </select>
        </label>

        <button class="academic-btn academic-btn-primary academic-btn-sm" @click="handleSearch">Search</button>
        <button class="academic-btn academic-btn-sm" @click="resetToDefault">Reset</button>
      </div>

      <div class="kg-toolbar-row kg-types-row">
        <span class="academic-label">Node types</span>
        <label class="kg-check">
          <input
            type="checkbox"
            v-model="selectAllSearchTypes"
            @change="handleSelectAllTypes"
          />
          All
        </label>
        <label v-for="type in nodeTypes" :key="type" class="kg-check">
          <input
            type="checkbox"
            v-model="selectedNodeTypes"
            :value="type"
            @change="handleNodeTypeChange"
          />
          {{ getTypeLabel(type) }}
        </label>
      </div>
    </section>

    <!-- 主区域：图 + 侧栏 -->
    <section class="kg-main">
      <div class="kg-canvas-wrap">
        <div ref="graphContainer" class="kg-canvas"></div>

        <div class="kg-legend">
          <div class="academic-label">Legend</div>
          <div class="kg-legend-items">
            <div v-for="(color, type) in nodeColors" :key="type" class="kg-legend-item">
              <span class="kg-legend-dot" :style="{ backgroundColor: color }"></span>
              <span class="kg-legend-label">{{ getTypeLabel(type) }}</span>
            </div>
          </div>
        </div>
      </div>

      <aside class="kg-sidebar">
        <div v-if="selectedNode" class="kg-sidebar-inner">
          <header class="kg-sidebar-head">
            <span class="academic-label">Selected node</span>
            <button class="academic-btn academic-btn-sm" @click="closeNodeInfo">Close</button>
          </header>

          <h3 class="kg-node-title">{{ selectedNodeInfo.label }}</h3>
          <div class="kg-node-type">{{ selectedNodeInfo.nodeType }}</div>

          <dl class="kg-kv">
            <div v-for="(value, key) in selectedNodeInfo.properties" :key="key" class="kg-kv-row">
              <dt>{{ getPropertyLabel(key) }}</dt>
              <dd>{{ value }}</dd>
            </div>
          </dl>

          <div class="kg-expansion">
            <div class="academic-label">Expand node</div>

            <div class="kg-expansion-modes">
              <label class="kg-radio">
                <input type="radio" v-model="expansionMode" value="single" name="expansionMode" />
                Replace
              </label>
              <label class="kg-radio">
                <input type="radio" v-model="expansionMode" value="preserve" name="expansionMode" />
                Preserve
              </label>
            </div>

            <div class="kg-expansion-types">
              <label class="kg-check">
                <input
                  type="checkbox"
                  v-model="selectAllExpansionTypes"
                  @change="handleSelectAllExpansionTypes"
                />
                All types
              </label>
              <div class="kg-expansion-type-grid">
                <label v-for="type in nodeTypes" :key="type" class="kg-check">
                  <input
                    type="checkbox"
                    v-model="selectedExpansionTypes"
                    :value="type"
                    @change="handleExpansionTypeSelection"
                  />
                  {{ getTypeLabel(type) }}
                </label>
              </div>
            </div>

            <button
              class="academic-btn academic-btn-primary kg-expand-btn"
              @click="expandNode"
              :disabled="!selectedNode || (!selectAllExpansionTypes && selectedExpansionTypes.length === 0)"
            >Expand</button>
          </div>
        </div>

        <div v-else class="kg-empty">
          Select a node to inspect its properties and expand its neighbors.
        </div>
      </aside>
    </section>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, onUnmounted } from 'vue'
import { Network } from 'vis-network'
import { DataSet } from 'vis-data'
import { ElLoading } from 'element-plus'

const searchKeyword = ref('')
const selectedNodeTypes = ref([])
const searchMode = ref('extended')
const expansionMode = ref('single')
const selectedNode = ref(null)
const selectedExpansionTypes = ref([])
const selectAllSearchTypes = ref(true)
const selectAllExpansionTypes = ref(true)
const graphContainer = ref(null)
const searchLimit = ref(100)

let network = null
let nodes = new DataSet([])
let edges = new DataSet([])

const nodeTypes = ref([])

const nodeColors = {
  '历史人物': '#c98b8b',
  '发行物': '#b5b96a',
  '古琴乐器': '#d9a3ab',
  '古琴技法': '#8a4f6e',
  '古琴琴家': '#8a4a4a',
  '古琴音乐作品': '#c47a3a',
  '古琴音乐作品合集': '#3a4a6e',
  '琴曲谱集': '#7a5a3a',
  '相关团体': '#4a4d7c',
  '相关记载': '#b9a24a'
}

const nodeSizes = {
  exact: 28,
  high: 22,
  medium: 16
}

// 节点类型中英映射
const typeNameMap = {
  '历史人物': 'Historical Figures',
  '发行物': 'Publications',
  '古琴乐器': 'Guqin Instruments',
  '古琴技法': 'Guqin Techniques',
  '古琴琴家': 'Guqin Musicians',
  '古琴音乐作品': 'Guqin Compositions',
  '古琴音乐作品合集': 'Guqin Compilations',
  '琴曲谱集': 'Score Collections',
  '相关团体': 'Organizations',
  '相关记载': 'Historical Records'
}

// 属性 key 中英映射
const propertyNameMap = {
  '主名称': 'Main Name',
  '别名': 'Alias',
  '简介': 'Description',
  '朝代': 'Dynasty',
  '作者': 'Author',
  '编号': 'ID'
}

const getTypeLabel = (type) => typeNameMap[type] || type
const getPropertyLabel = (key) => propertyNameMap[key] || key

const graphConfig = {
  nodeSize: 14,
  colors: {
    nodes: nodeColors,
    edges: {
      default: '#a1a1aa',
      highlight: '#1f3a5f'
    }
  },
  network: {
    autoResize: true,
    height: '100%',
    width: '100%',
    nodes: {
      shape: 'dot',
      font: {
        size: 13,
        color: '#18181b',
        face: 'Inter, -apple-system, sans-serif'
      },
      borderWidth: 1.5,
      scaling: {
        min: 12,
        max: 24
      }
    },
    edges: {
      width: 1,
      arrows: {
        to: { enabled: true, scaleFactor: 0.5 }
      },
      font: {
        size: 11,
        align: 'middle',
        color: '#52525b',
        strokeWidth: 2,
        strokeColor: '#ffffff',
        background: '#ffffff'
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
      zoomView: true,
      dragView: true
    }
  }
}

const utils = {
  processNode(node) {
    if (!node) return null
    const nodeType = node.type
    const properties = node.properties || {}
    const tooltipText = this.buildTooltip(nodeType, properties)

    return {
      id: node.id,
      type: nodeType,
      label: properties.主名称 || nodeType,
      properties: properties,
      color: this.getNodeColors(nodeType),
      size: graphConfig.nodeSize,
      title: tooltipText
    }
  },

  processEdge(edge) {
    if (!edge) return null
    const fromId = edge.from || (edge.start_node && edge.start_node.id)
    const toId = edge.to || (edge.end_node && edge.end_node.id)
    if (!fromId || !toId) return null

    const edgeId = edge.id || `${fromId}-${edge.label || 'relation'}-${toId}-${Math.floor(Math.random() * 10000)}`

    return {
      id: edgeId,
      from: fromId,
      to: toId,
      label: edge.label,
      arrows: { to: { enabled: true, scaleFactor: 0.5 } },
      color: {
        color: graphConfig.colors.edges.default,
        highlight: graphConfig.colors.edges.highlight
      },
      font: {
        size: 11,
        align: 'middle',
        color: '#52525b',
        strokeWidth: 2,
        strokeColor: '#ffffff',
        background: '#ffffff'
      }
    }
  },

  buildTooltip(nodeType, properties) {
    const typeLabel = typeNameMap[nodeType] || nodeType
    const tooltipParts = [`Type: ${typeLabel}`]
    const fields = ['主名称', '别名', '简介']
    fields.forEach(field => {
      if (properties[field]) {
        const fieldLabel = propertyNameMap[field] || field
        tooltipParts.push(`${fieldLabel}: ${properties[field]}`)
      }
    })
    return tooltipParts.join('\n')
  },

  getNodeColors(nodeType) {
    const color = graphConfig.colors.nodes[nodeType] || '#a1a1aa'
    return {
      background: color,
      border: color,
      highlight: {
        background: color,
        border: '#1f3a5f'
      },
      hover: {
        background: color,
        border: '#1f3a5f'
      }
    }
  },

  handleError(error, context) {
    console.error(`${context}:`, error)
  }
}

const initialState = {
  selectAllSearchTypes: true,
  searchMode: 'extended',
  searchLimit: '100'
}

onMounted(async () => {
  await initNetwork()
  await fetchNodeTypes()
  await fetchDefaultGraph()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
})

const initNetwork = () => {
  const container = graphContainer.value
  const data = { nodes, edges }
  network = new Network(container, data, graphConfig.network)

  const resizeNetwork = () => {
    if (network && container) {
      const rect = container.getBoundingClientRect()
      network.setSize(rect.width, rect.height)
      network.redraw()
      network.fit()
    }
  }

  setTimeout(resizeNetwork, 100)
  window.addEventListener('resize', resizeNetwork)

  network.on('click', (params) => {
    if (params.nodes.length > 0) {
      const nodeId = params.nodes[0]
      const node = nodes.get(nodeId)
      selectedNode.value = node
      selectAllExpansionTypes.value = true
      selectedExpansionTypes.value = []

      nodes.update({
        id: nodeId,
        color: {
          ...node.color,
          border: '#1f3a5f',
          highlight: {
            background: nodeColors[node.type] || '#a1a1aa',
            border: '#1f3a5f'
          }
        }
      })
    } else {
      if (selectedNode.value) {
        const prevNode = nodes.get(selectedNode.value.id)
        if (prevNode) {
          nodes.update({
            id: prevNode.id,
            color: {
              ...prevNode.color,
              border: nodeColors[prevNode.type] || '#a1a1aa'
            }
          })
        }
      }
      selectedNode.value = null
    }
  })
}

const fetchNodeTypes = async () => {
  try {
    const response = await fetch('http://localhost:5000/api/knowledge-graph/node-types')
    if (!response.ok) throw new Error('Failed to fetch node types')
    const data = await response.json()
    nodeTypes.value = data.types || Object.keys(nodeColors)
  } catch (error) {
    console.error('fetchNodeTypes:', error)
    nodeTypes.value = Object.keys(nodeColors)
  }
}

const fetchDefaultGraph = async () => {
  try {
    const loadingInstance = ElLoading.service({
      target: graphContainer.value,
      text: 'Loading default graph…'
    })

    const response = await fetch('http://localhost:5000/api/knowledge-graph/default-graph')
    if (!response.ok) throw new Error(`Default graph failed: ${response.status}`)

    const data = await response.json()
    if (data && data.nodes && data.nodes.length > 0) {
      updateGraph(data.nodes, data.edges || [])
      if (network) network.stabilize(100)
    }
    loadingInstance.close()
  } catch (error) {
    console.error('fetchDefaultGraph:', error)
  }
}

const updateGraph = (newNodes, newEdges) => {
  if (!Array.isArray(newNodes) || !Array.isArray(newEdges)) return
  if (newNodes.length === 0) {
    nodes.clear()
    edges.clear()
    return
  }

  try {
    nodes.clear()
    edges.clear()

    setTimeout(() => {
      try {
        const processedNodes = newNodes.map(node => utils.processNode(node)).filter(Boolean)
        const processedEdges = newEdges.map(edge => utils.processEdge(edge)).filter(Boolean)

        const nodeIds = new Set()
        const uniqueProcessedNodes = []
        processedNodes.forEach(node => {
          if (!nodeIds.has(node.id)) {
            nodeIds.add(node.id)
            uniqueProcessedNodes.push(node)
          }
        })

        const edgeIds = new Set()
        const uniqueProcessedEdges = []
        processedEdges.forEach(edge => {
          if (!edgeIds.has(edge.id)) {
            edgeIds.add(edge.id)
            uniqueProcessedEdges.push(edge)
          }
        })

        nodes.add(uniqueProcessedNodes)
        edges.add(uniqueProcessedEdges)

        if (network) {
          setTimeout(() => network.fit({ animation: true }), 200)
        }
      } catch (error) {
        console.error('updateGraph add:', error)
      }
    }, 100)
  } catch (error) {
    utils.handleError(error, 'updateGraph')
  }
}

const handleSearch = async () => {
  try {
    const loadingInstance = ElLoading.service({
      target: '.kg-canvas',
      text: 'Searching…',
      background: 'rgba(255, 255, 255, 0.85)'
    })

    const searchTypes = selectAllSearchTypes.value ? nodeTypes.value : selectedNodeTypes.value

    const response = await fetch('http://localhost:5000/api/knowledge-graph/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        keywords: searchKeyword.value,
        node_types: searchTypes,
        search_mode: searchMode.value,
        limit: parseInt(searchLimit.value)
      })
    })

    if (!response.ok) throw new Error('Search request failed')
    const data = await response.json()
    if (data && data.nodes && Array.isArray(data.nodes)) {
      updateGraph(data.nodes, data.edges || [])
    }
    loadingInstance.close()
  } catch (error) {
    console.error('handleSearch:', error)
    ElLoading.service({ target: '.kg-canvas' }).close()
  }
}

const expandNode = async () => {
  if (!selectedNode.value) return

  try {
    const expansionTypes = selectAllExpansionTypes.value ? nodeTypes.value : selectedExpansionTypes.value

    const response = await fetch('http://localhost:5000/api/knowledge-graph/expand', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        node_id: selectedNode.value.id,
        node_types: expansionTypes,
        expansion_mode: expansionMode.value
      })
    })

    if (!response.ok) throw new Error(`Expand failed: ${response.status}`)
    const data = await response.json()

    const newNodes = Array.isArray(data.nodes) ? data.nodes : []
    const newEdges = Array.isArray(data.edges) ? data.edges : []

    const validNodes = newNodes.map(node => {
      try {
        const nodeType = node.type
        const properties = node.properties || {}
        return {
          id: node.id,
          type: nodeType,
          label: properties.主名称 || nodeType,
          properties: properties,
          color: {
            background: nodeColors[nodeType] || '#a1a1aa',
            border: nodeColors[nodeType] || '#a1a1aa',
            highlight: { background: nodeColors[nodeType] || '#a1a1aa', border: '#1f3a5f' },
            hover: { background: nodeColors[nodeType] || '#a1a1aa', border: '#1f3a5f' }
          },
          size: nodeSizes.medium,
          title: utils.buildTooltip(nodeType, properties)
        }
      } catch (error) {
        return null
      }
    }).filter(node => node !== null)

    const validEdges = newEdges.map(edge => {
      try {
        const fromId = edge.from || (edge.start_node && edge.start_node.id)
        const toId = edge.to || (edge.end_node && edge.end_node.id)
        if (!fromId || !toId) return null
        return {
          id: edge.id || `${fromId}-${toId}`,
          from: fromId,
          to: toId,
          label: edge.label,
          arrows: { to: { enabled: true, scaleFactor: 0.5 } },
          color: { color: '#a1a1aa', highlight: '#1f3a5f' },
          font: {
            size: 11,
            align: 'middle',
            color: '#52525b',
            strokeWidth: 2,
            strokeColor: '#ffffff',
            background: '#ffffff'
          }
        }
      } catch (error) {
        return null
      }
    }).filter(edge => edge !== null)

    if (expansionMode.value === 'single') {
      const currentNodeId = selectedNode.value.id
      const nodeExists = validNodes.some(node => node.id === currentNodeId)
      if (!nodeExists) {
        const currentNode = nodes.get(currentNodeId)
        if (currentNode) validNodes.unshift(currentNode)
      }
      updateGraph(validNodes, validEdges)
    } else {
      appendToGraph(validNodes, validEdges)
    }

    if (selectedNode.value) {
      const selectedNodeData = nodes.get(selectedNode.value.id)
      if (selectedNodeData) {
        nodes.update({
          id: selectedNodeData.id,
          color: {
            ...selectedNodeData.color,
            background: nodeColors[selectedNodeData.type] || '#a1a1aa',
            border: '#1f3a5f',
            highlight: {
              background: nodeColors[selectedNodeData.type] || '#a1a1aa',
              border: '#1f3a5f'
            }
          }
        })
      }
    }

    network.stabilize(100)
  } catch (error) {
    console.error('expandNode:', error)
  }
}

const appendToGraph = (newNodes, newEdges) => {
  if (!Array.isArray(newNodes) || !Array.isArray(newEdges)) return
  try {
    newNodes.forEach(node => {
      if (!nodes.get(node.id)) nodes.add(node)
    })
    newEdges.forEach(edge => {
      if (!edges.get(edge.id)) edges.add(edge)
    })
    if (network) {
      setTimeout(() => network.fit({ animation: true }), 200)
    }
  } catch (error) {
    utils.handleError(error, 'appendToGraph')
  }
}

const handleSelectAllTypes = () => {
  selectAllSearchTypes.value = true
  selectedNodeTypes.value = []
}

const handleNodeTypeChange = () => {
  selectAllSearchTypes.value = selectedNodeTypes.value.length === 0
}

const handleExpansionTypeSelection = () => {
  selectAllExpansionTypes.value = selectedExpansionTypes.value.length === 0
}

const handleSelectAllExpansionTypes = () => {
  selectAllExpansionTypes.value = true
  selectedExpansionTypes.value = []
}

const closeNodeInfo = () => {
  if (selectedNode.value) {
    const node = nodes.get(selectedNode.value.id)
    if (node) {
      nodes.update({
        id: node.id,
        color: {
          ...node.color,
          border: nodeColors[node.type] || '#a1a1aa'
        }
      })
    }
  }
  selectedNode.value = null
}

const resetToDefault = async () => {
  selectAllSearchTypes.value = initialState.selectAllSearchTypes
  searchMode.value = initialState.searchMode
  searchLimit.value = initialState.searchLimit
  searchKeyword.value = ''
  selectedNode.value = null
  await fetchDefaultGraph()
}

const selectedNodeInfo = computed(() => {
  if (!selectedNode.value) return null
  const properties = selectedNode.value.properties || {}
  const rawType = selectedNode.value.type || 'Unknown'
  const nodeType = typeNameMap[rawType] || rawType
  
  const displayInfo = {}
  Object.entries(properties).forEach(([key, value]) => {
    if (key !== '主名称' && key !== '编号' && value) {
      displayInfo[key] = value
    }
  })
  return {
    nodeType,
    label: properties.主名称 || 'Unnamed',
    properties: displayInfo
  }
})

const handleResize = () => {
  if (network && graphContainer.value) {
    network.redraw()
    network.fit()
  }
}
</script>

<style scoped>
.kg-page {
  padding-bottom: 24px;
}

.kg-page-header {
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.kg-page-title {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
  color: var(--text);
}
.kg-page-sub {
  font-size: 12px;
  color: var(--text-muted);
  margin: 0;
  font-family: var(--font-mono);
}

/* 搜索工具栏 */
.kg-toolbar {
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  padding: 10px 12px;
  background: var(--bg-subtle);
  margin-bottom: 12px;
}
.kg-toolbar-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.kg-toolbar-row + .kg-toolbar-row {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

.kg-search-input {
  flex: 1;
  min-width: 220px;
  padding: 6px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--r-sm);
  font-family: var(--font-ui);
  font-size: 13px;
  color: var(--text);
  background: var(--bg);
  outline: none;
}
.kg-search-input:focus { border-color: var(--accent); }

.kg-modes { display: flex; gap: 12px; }
.kg-limit { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-muted); }
.kg-limit select {
  padding: 4px 8px;
  border: 1px solid var(--border-strong);
  border-radius: var(--r-sm);
  font-family: var(--font-ui);
  font-size: 12px;
  background: var(--bg);
  color: var(--text);
}

.kg-radio,
.kg-check {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: var(--text);
  cursor: pointer;
  user-select: none;
}
.kg-radio input,
.kg-check input { margin: 0; }

.kg-types-row { font-size: 12px; }
.kg-types-row .kg-check { margin-right: 4px; }

/* 主区域 */
.kg-main {
  display: flex;
  gap: 12px;
  min-height: 620px;
}

.kg-canvas-wrap {
  flex: 1;
  min-width: 0;
  position: relative;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  overflow: hidden;
}

.kg-canvas {
  width: 100%;
  height: 100%;
  min-height: 620px;
}

.kg-canvas :deep(.vis-network) {
  outline: none;
}
.kg-canvas :deep(.vis-tooltip) {
  background: var(--bg) !important;
  border: 1px solid var(--border-strong) !important;
  border-radius: var(--r-sm) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
  padding: 8px 10px !important;
  font-family: var(--font-ui) !important;
  font-size: 12px !important;
  color: var(--text) !important;
  max-width: 280px;
}

/* 图例 */
.kg-legend {
  position: absolute;
  top: 10px;
  left: 10px;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid var(--border);
  border-radius: var(--r-sm);
  padding: 8px 10px;
  z-index: 10;
  max-width: 260px;
}
.kg-legend-items {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin-top: 6px;
}
.kg-legend-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: var(--text-muted);
}
.kg-legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}
.kg-legend-label { white-space: nowrap; }

/* 侧栏 */
.kg-sidebar {
  width: 320px;
  flex-shrink: 0;
  border: 1px solid var(--border);
  border-radius: var(--r-md);
  background: var(--bg);
  padding: 14px;
  overflow-y: auto;
  max-height: 720px;
}

.kg-sidebar-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 12px;
}

.kg-node-title {
  font-family: var(--font-serif);
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 4px;
  color: var(--text);
  word-break: break-word;
}
.kg-node-type {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-muted);
  margin-bottom: 12px;
}

.kg-kv {
  margin: 0 0 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.kg-kv-row {
  display: grid;
  grid-template-columns: 80px 1fr;
  gap: 8px;
  align-items: baseline;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
  font-size: 12px;
}
.kg-kv-row:last-child { border-bottom: none; }
.kg-kv-row dt {
  font-family: var(--font-mono);
  font-size: 10px;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.3px;
}
.kg-kv-row dd {
  margin: 0;
  color: var(--text);
  word-break: break-word;
}

.kg-expansion {
  border-top: 1px solid var(--border);
  padding-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.kg-expansion-modes { display: flex; gap: 12px; }
.kg-expansion-types { display: flex; flex-direction: column; gap: 6px; }
.kg-expansion-type-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px 10px;
  max-height: 160px;
  overflow-y: auto;
  padding: 6px 0;
  border-top: 1px solid var(--border);
}
.kg-expand-btn { width: 100%; }

.kg-empty {
  text-align: center;
  padding: 32px 12px;
  color: var(--text-faint);
  font-size: 12px;
  font-family: var(--font-mono);
  line-height: 1.6;
}

@media (max-width: 900px) {
  .kg-main { flex-direction: column; }
  .kg-sidebar { width: 100%; max-height: none; }
  .kg-canvas { min-height: 420px; }
}
</style>