import axios from 'axios'

// 后端地址（你的 Flask 服务）
const BASE_URL = 'http://localhost:5000/api'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 搜索
export const searchGraph = (keywords, nodeTypes, searchMode, limit) => {
  return api.post('/knowledge-graph/search', {
    keywords: keywords,
    node_types: nodeTypes,
    search_mode: searchMode,
    limit: limit
  })
}

// 获取默认图谱
export const getDefaultGraph = () => {
  return api.get('/knowledge-graph/default-graph')
}

// 展开节点
export const expandNode = (nodeId, nodeTypes, expansionMode) => {
  return api.post('/knowledge-graph/expand', {
    node_id: nodeId,
    node_types: nodeTypes,
    expansion_mode: expansionMode
  })
}

// 获取节点类型
export const getNodeTypes = () => {
  return api.get('/knowledge-graph/node-types')
}

export default api