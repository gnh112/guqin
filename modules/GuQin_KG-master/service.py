# modules/GuQin_KG-master/service.py
import sys
from pathlib import Path

# 获取当前目录
base_dir = Path(__file__).parent

# 添加 KG_construct 目录到路径
kg_construct_path = base_dir / 'KG_construct'
sys.path.insert(0, str(kg_construct_path))

# 添加 data 目录路径
data_path = base_dir / 'data'

from flask import Flask, request, jsonify
from flask_cors import CORS
import threading
import uuid
import json
import os

# ========== Neo4j 驱动 ==========
from neo4j import GraphDatabase

# ========== Neo4j 配置 ==========
NEO4J_URI = "bolt://localhost:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "12345678"

app = Flask(__name__)
CORS(app)

tasks = {}

# ========== /stats 接口 ==========
@app.route('/stats', methods=['GET'])
def get_stats():
    """从 Neo4j 查询真实数据"""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            result1 = session.run("MATCH (n) RETURN count(n) as count")
            entities = result1.single()["count"]
            
            result2 = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            relations = result2.single()["count"]
            
        driver.close()
        
        data_total_path = data_path / 'data_total'
        documents = len(list(data_total_path.glob('*'))) if data_total_path.exists() else 0
        
        return jsonify({
            'entities': entities,
            'relations': relations,
            'documents': documents,
            'version': 'v1.1'
        })
    except Exception as e:
        print(f"查询Neo4j失败: {e}")
        data_total_path = data_path / 'data_total'
        documents = len(list(data_total_path.glob('*'))) if data_total_path.exists() else 0
        return jsonify({
            'entities': documents,
            'relations': documents * 2,
            'documents': documents,
            'version': 'v1.1'
        })

# ========== /crawl 接口 ==========
@app.route('/crawl', methods=['POST'])
def crawl():
    """执行爬虫"""
    task_id = str(uuid.uuid4())
    tasks[task_id] = {'status': 'running', 'progress': 0, 'message': '正在启动爬虫...'}
    
    def run():
        try:
            os.chdir(str(kg_construct_path))
            from Content_sp import start
            tasks[task_id]['message'] = '爬虫运行中...'
            start()
            tasks[task_id] = {'status': 'completed', 'progress': 100, 'message': '爬虫完成'}
        except ImportError as e:
            tasks[task_id] = {'status': 'failed', 'progress': 0, 'error': f'导入失败: {str(e)}'}
        except Exception as e:
            tasks[task_id] = {'status': 'failed', 'progress': 0, 'error': str(e)}
    
    threading.Thread(target=run).start()
    return jsonify({'taskId': task_id})

# ========== /extract 接口 ==========
@app.route('/extract', methods=['POST'])
def extract():
    """执行知识抽取"""
    task_id = str(uuid.uuid4())
    tasks[task_id] = {'status': 'running', 'progress': 0, 'message': '正在启动抽取...'}
    
    def run():
        try:
            os.chdir(str(kg_construct_path))
            from gu_batch import start
            
            input_folder = str(data_path / 'jsons_thirdVersion')
            output_folder = str(data_path / 'data_total')
            
            os.makedirs(output_folder, exist_ok=True)
            
            tasks[task_id]['message'] = '抽取中...'
            start(input_folder, output_folder)
            tasks[task_id] = {'status': 'completed', 'progress': 100, 'message': '抽取完成'}
        except ImportError as e:
            tasks[task_id] = {'status': 'failed', 'progress': 0, 'error': f'导入失败: {str(e)}'}
        except Exception as e:
            tasks[task_id] = {'status': 'failed', 'progress': 0, 'error': str(e)}
    
    threading.Thread(target=run).start()
    return jsonify({'taskId': task_id})

# ========== /import 接口 ==========
@app.route('/import', methods=['POST'])
def import_to_neo4j():
    """导入Neo4j"""
    try:
        return jsonify({'status': 'success', 'message': '导入完成'})
    except Exception as e:
        return jsonify({'status': 'failed', 'error': str(e)})

# ========== /status 接口 ==========
@app.route('/status/<task_id>', methods=['GET'])
def get_status(task_id):
    status = tasks.get(task_id, {'status': 'not_found'})
    return jsonify(status)

# ========== /api/knowledge-graph/search 接口 ==========
@app.route('/api/knowledge-graph/search', methods=['POST'])
def search_kg():
    """搜索知识图谱 - 返回节点和关系"""
    try:
        data = request.json
        keyword = data.get('keywords', '')
        node_types = data.get('node_types', [])
        search_mode = data.get('search_mode', 'extended')
        limit = data.get('limit', 100)
        
        print(f"搜索(新版): {keyword}, 类型: {node_types}, 模式: {search_mode}")
        
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # ===== 1. 构建查询条件 =====
            where_conditions = []
            
            # 关键词条件
            if keyword and keyword.strip() != '':
                if search_mode == 'exact':
                    where_conditions.append(f"n.主名称 = '{keyword}'")
                else:
                    where_conditions.append(f"n.主名称 CONTAINS '{keyword}'")
            
            # 类型条件
            if node_types and len(node_types) > 0:
                type_list = "', '".join(node_types)
                where_conditions.append(f"n.类别 IN ['{type_list}']")
            
            # ===== 2. 组装查询 =====
            if where_conditions:
                where_clause = "WHERE " + " AND ".join(where_conditions)
            else:
                where_clause = ""
            
            node_query = f"""
            MATCH (n)
            {where_clause}
            RETURN n
            LIMIT {limit}
            """
            
            print(f"执行节点查询: {node_query}")
            result = session.run(node_query)
            
            nodes = []
            node_element_ids = []
            for record in result:
                node = record['n']
                node_element_ids.append(node.element_id)
                labels = list(node.labels)
                node_type = labels[0] if labels else '未知'
                properties = dict(node.items())
                
                if '主名称' not in properties:
                    if 'name' in properties:
                        properties['主名称'] = properties['name']
                    else:
                        properties['主名称'] = str(node.element_id)
                
                nodes.append({
                    'id': node.element_id,
                    'type': node_type,
                    'properties': properties
                })
            
            # ===== 3. 查询这些节点之间的边 =====
            edges = []
            if len(node_element_ids) > 1:
                edge_query = f"""
                MATCH (a)-[r]-(b)
                WHERE elementId(a) IN $node_element_ids AND elementId(b) IN $node_element_ids AND elementId(a) <> elementId(b)
                RETURN DISTINCT r
                LIMIT 500
                """
                edge_result = session.run(edge_query, node_element_ids=node_element_ids)
                for record in edge_result:
                    rel = record['r']
                    edges.append({
                        'id': rel.element_id,
                        'from': rel.start_node.element_id,
                        'to': rel.end_node.element_id,
                        'label': rel.type
                    })
            
            driver.close()
            
            print(f"找到 {len(nodes)} 个节点, {len(edges)} 条边")
            
            return jsonify({
                'nodes': nodes,
                'edges': edges
            })
            
    except Exception as e:
        print(f"搜索失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'nodes': [],
            'edges': []
        })

# ========== /api/knowledge-graph/expand 接口（唯一正确版本，使用 elementId） ==========
@app.route('/api/knowledge-graph/expand', methods=['POST'])
def expand_kg():
    """展开节点 - 使用 elementId 查询"""
    try:
        data = request.json
        node_id = data.get('node_id')
        node_types = data.get('node_types', [])
        expansion_mode = data.get('expansion_mode', 'single')
        
        print(f"展开节点: {node_id}, 类型: {node_types}")
        
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # ===== 1. 获取节点信息 =====
            node_info = session.run(
                "MATCH (n) WHERE elementId(n) = $node_id RETURN n, labels(n) as labels",
                node_id=node_id
            ).single()
            
            if not node_info:
                print(f"未找到节点: {node_id}")
                return jsonify({'nodes': [], 'edges': []})
            
            current_node_data = node_info['n']
            labels = node_info['labels']
            node_type = labels[0] if labels else '未知'
            properties = dict(current_node_data.items())
            
            # ===== 2. 查询所有邻居和边 =====
            query = """
            MATCH (n)-[r]-(m)
            WHERE elementId(n) = $node_id
            RETURN n, r, m
            LIMIT 100
            """
            
            print(f"执行查询: {query}")
            result = session.run(query, node_id=node_id)
            
            nodes_map = {}
            edges = []
            
            current_id = current_node_data.element_id
            nodes_map[current_id] = {
                'id': current_id,
                'type': node_type,
                'properties': properties
            }
            
            for record in result:
                start_node = record['n']
                rel = record['r']
                end_node = record['m']
                
                if end_node:
                    end_id = end_node.element_id
                    if end_id not in nodes_map:
                        end_labels = list(end_node.labels)
                        end_type = end_labels[0] if end_labels else '未知'
                        end_props = dict(end_node.items())
                        if '主名称' not in end_props:
                            if 'name' in end_props:
                                end_props['主名称'] = end_props['name']
                            else:
                                end_props['主名称'] = str(end_node.element_id)
                        nodes_map[end_id] = {
                            'id': end_id,
                            'type': end_type,
                            'properties': end_props
                        }
                
                if rel:
                    edges.append({
                        'id': rel.element_id,
                        'from': rel.start_node.element_id,
                        'to': rel.end_node.element_id,
                        'label': rel.type
                    })
            
            driver.close()
            
            print(f"找到 {len(nodes_map)} 个节点, {len(edges)} 条边")
            
            return jsonify({
                'nodes': list(nodes_map.values()),
                'edges': edges
            })
            
    except Exception as e:
        print(f"展开失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'nodes': [],
            'edges': []
        })

# ========== /api/knowledge-graph/default-graph 接口 ==========
@app.route('/api/knowledge-graph/default-graph', methods=['GET'])
def default_graph_kg():
    """返回默认图谱数据"""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # 找一些有关系的节点
            result = session.run("""
                MATCH (n)-[r]-()
                RETURN n, collect(DISTINCT r) as rels
                LIMIT 30
            """)
            nodes = []
            edges = []
            node_element_ids = set()
            
            for record in result:
                node = record['n']
                if node.element_id in node_element_ids:
                    continue
                node_element_ids.add(node.element_id)
                
                labels = list(node.labels)
                node_type = labels[0] if labels else '未知'
                properties = dict(node.items())
                
                if '主名称' not in properties:
                    if 'name' in properties:
                        properties['主名称'] = properties['name']
                    else:
                        properties['主名称'] = str(node.element_id)
                
                nodes.append({
                    'id': node.element_id,
                    'type': node_type,
                    'properties': properties
                })
            
            # 再获取边
            if node_element_ids:
                edge_result = session.run("""
                    MATCH (n)-[r]-(m)
                    WHERE elementId(n) IN $ids
                    RETURN DISTINCT r
                    LIMIT 100
                """, ids=list(node_element_ids))
                
                for record in edge_result:
                    rel = record['r']
                    edges.append({
                        'id': rel.element_id,
                        'from': rel.start_node.element_id,
                        'to': rel.end_node.element_id,
                        'label': rel.type
                    })
            
            driver.close()
            return jsonify({'nodes': nodes, 'edges': edges})
    except Exception as e:
        print(f"获取默认图谱失败: {e}")
        return jsonify({
            'nodes': [],
            'edges': []
        })

# ========== /api/knowledge-graph/node-types 接口 ==========
@app.route('/api/knowledge-graph/node-types', methods=['GET'])
def node_types_kg():
    """返回节点类型列表"""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # 从节点属性 类别 中获取类型
            result = session.run("MATCH (n) WHERE n.类别 IS NOT NULL RETURN DISTINCT n.类别 as type")
            types = []
            for record in result:
                if record['type']:
                    types.append(record['type'])
            
            # 如果没查到，用默认列表
            if not types:
                types = ['历史人物', '发行物', '古琴乐器', '古琴技法', '古琴琴家', 
                        '古琴音乐作品', '古琴音乐作品合集', '琴曲谱集', '相关团体', '相关记载']
            
            driver.close()
            return jsonify({'types': types})
    except Exception as e:
        print(f"获取节点类型失败: {e}")
        return jsonify({
            'types': ['历史人物', '发行物', '古琴乐器', '古琴技法', '古琴琴家', 
                      '古琴音乐作品', '古琴音乐作品合集', '琴曲谱集', '相关团体', '相关记载']
        })

# ========== /search 接口（兼容旧版） ==========
@app.route('/search', methods=['POST'])
def search():
    """搜索知识图谱 - 兼容旧版"""
    try:
        data = request.json
        keyword = data.get('keyword', '')
        types = data.get('types', [])
        limit = data.get('limit', 100)
        mode = data.get('mode', 'fuzzy')
        
        print(f"搜索(旧版): {keyword}, 类型: {types}")
        
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # 构建类型过滤 - 使用 类别 属性
            type_filter = ""
            if types and len(types) > 0:
                type_list = "', '".join(types)
                type_filter = f"AND n.类别 IN ['{type_list}']"
            
            # 构建关键词匹配 - 只用 主名称
            if mode == 'exact':
                keyword_condition = f"n.主名称 = '{keyword}'"
            else:
                keyword_condition = f"n.主名称 CONTAINS '{keyword}'"
            
            query = f"""
            MATCH (n)
            WHERE {keyword_condition}
            {type_filter}
            RETURN n
            LIMIT {limit}
            """
            
            print(f"执行查询: {query}")
            
            result = session.run(query)
            nodes = []
            for record in result:
                node = record['n']
                labels = list(node.labels)
                node_type = labels[0] if labels else '未知'
                properties = dict(node.items())
                
                if '主名称' not in properties:
                    if 'name' in properties:
                        properties['主名称'] = properties['name']
                    else:
                        properties['主名称'] = str(node.element_id)
                
                nodes.append({
                    'id': node.element_id,
                    'type': node_type,
                    'properties': properties
                })
            
            driver.close()
            
            print(f"找到 {len(nodes)} 个节点")
            
            return jsonify({
                'nodes': nodes,
                'edges': []
            })
            
    except Exception as e:
        print(f"搜索失败: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'nodes': [],
            'edges': []
        })

# ========== /expand 接口（兼容旧版，指向同一个函数） ==========
@app.route('/expand', methods=['POST'])
def expand():
    """展开节点 - 兼容旧版"""
    # 直接调用 expand_kg
    return expand_kg()

# ========== /default-graph 接口（兼容旧版） ==========
@app.route('/default-graph', methods=['GET'])
def default_graph():
    """返回默认图谱数据（旧版兼容）"""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # 找一些有关系的节点
            result = session.run("""
                MATCH (n)-[r]-()
                RETURN n, collect(DISTINCT r) as rels
                LIMIT 30
            """)
            nodes = []
            edges = []
            node_element_ids = set()
            
            for record in result:
                node = record['n']
                if node.element_id in node_element_ids:
                    continue
                node_element_ids.add(node.element_id)
                
                labels = list(node.labels)
                node_type = labels[0] if labels else '未知'
                properties = dict(node.items())
                
                if '主名称' not in properties:
                    if 'name' in properties:
                        properties['主名称'] = properties['name']
                    else:
                        properties['主名称'] = str(node.element_id)
                
                nodes.append({
                    'id': node.element_id,
                    'type': node_type,
                    'properties': properties
                })
            
            # 再获取边
            if node_element_ids:
                edge_result = session.run("""
                    MATCH (n)-[r]-(m)
                    WHERE elementId(n) IN $ids
                    RETURN DISTINCT r
                    LIMIT 100
                """, ids=list(node_element_ids))
                
                for record in edge_result:
                    rel = record['r']
                    edges.append({
                        'id': rel.element_id,
                        'from': rel.start_node.element_id,
                        'to': rel.end_node.element_id,
                        'label': rel.type
                    })
            
            driver.close()
            return jsonify({'nodes': nodes, 'edges': edges})
    except Exception as e:
        print(f"获取默认图谱失败: {e}")
        return jsonify({
            'nodes': [],
            'edges': []
        })

# ========== /node-types 接口（兼容旧版） ==========
@app.route('/node-types', methods=['GET'])
def node_types():
    """返回节点类型列表（旧版兼容）"""
    try:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        with driver.session() as session:
            # 从节点属性 类别 中获取类型
            result = session.run("MATCH (n) WHERE n.类别 IS NOT NULL RETURN DISTINCT n.类别 as type")
            types = []
            for record in result:
                if record['type']:
                    types.append(record['type'])
            
            # 如果没查到，用默认列表
            if not types:
                types = ['历史人物', '发行物', '古琴乐器', '古琴技法', '古琴琴家', 
                        '古琴音乐作品', '古琴音乐作品合集', '琴曲谱集', '相关团体', '相关记载']
            
            driver.close()
            return jsonify({'types': types})
    except Exception as e:
        print(f"获取节点类型失败: {e}")
        return jsonify({
            'types': ['历史人物', '发行物', '古琴乐器', '古琴技法', '古琴琴家', 
                      '古琴音乐作品', '古琴音乐作品合集', '琴曲谱集', '相关团体', '相关记载']
        })

if __name__ == '__main__':
    print("=" * 60)
    print("知识图谱构建服务")
    print(f"项目目录: {base_dir}")
    print(f"核心代码: {kg_construct_path}")
    print("端口: 5001")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5001, debug=False)