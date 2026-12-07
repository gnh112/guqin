from flask import Blueprint, request, jsonify
from app.config import neo4j_driver
import re
import redis
import json
from datetime import timedelta, datetime
from app.models import db, User
from flask_jwt_extended import get_jwt_identity, jwt_required, verify_jwt_in_request
from flask_apscheduler import APScheduler

knowledge_graph_bp = Blueprint('knowledge_graph', __name__)

# 初始化Redis连接
redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
CACHE_EXPIRY = timedelta(hours=24)  # 缓存24小时

# 初始化调度器
scheduler = APScheduler()

def update_user_preference(user_id, node_types, is_expand=False, target_node_type=None):
    """
    更新用户对特定类型的偏好系数
    :param user_id: 用户ID
    :param node_types: 选中的节点类型列表
    :param is_expand: 是否是扩展节点操作
    :param target_node_type: 被扩展的节点类型（仅在is_expand=True时使用）
    """
    try:
        print(f"开始更新用户 {user_id} 的偏好系数")
        print(f"节点类型: {node_types}")
        print(f"是否扩展操作: {is_expand}")
        print(f"目标节点类型: {target_node_type}")
        
        user = User.query.get(user_id)
        if not user:
            print(f"未找到用户 {user_id}")
            return
            
        # 节点类型到数据库字段的映射
        type_to_field = {
            "古琴乐器": "like_yueqi",
            "琴曲谱集": "like_qinpu",
            "古琴技法": "like_jifa",
            "古琴音乐作品": "like_zuopin",
            "古琴音乐作品合集": "like_heji",
            "相关记载": "like_jizai",
            "古琴琴家": "like_qinjia",
            "历史人物": "like_renwu",
            "相关团体": "like_tuanti",
            "发行物": "like_faxingwu"
        }
            
        modified = False
        # 更新选中类型的偏好
        for node_type in node_types:
            if node_type in type_to_field:
                field_name = type_to_field[node_type]
                current_value = getattr(user, field_name)
                
                # 根据操作类型决定增加的值
                if is_expand and node_type == target_node_type:
                    # 如果是扩展节点操作且是目标节点类型，只增加0.01
                    increment = 0.01
                else:
                    # 普通搜索或扩展操作中的选中类型，增加0.03
                    increment = 0.03
                    
                new_value = round(current_value + increment, 2)
                if new_value > 1.50:
                    new_value = 1.50
                    print(f"类型 {node_type} ({field_name}): 已到达上限1.50")
                else:
                    print(f"更新类型 {node_type} ({field_name}): {current_value} -> {new_value} (增加 {increment})")
                setattr(user, field_name, new_value)
                modified = True
            else:
                print(f"未找到类型 {node_type} 的映射")
            
        if modified:
            try:
                db.session.commit()
                print(f"成功保存到数据库")
                # 验证更新
                # updated_user = User.query.get(user_id)
                # print(f"数据库中的最新偏好:")
                # for node_type, field in type_to_field.items():
                #     print(f"{node_type}: {getattr(updated_user, field)}")
            except Exception as db_error:
                print(f"数据库更新失败: {str(db_error)}")
                db.session.rollback()
        else:
            print("没有需要更新的偏好系数")
        
    except Exception as e:
        print(f"更新偏好时出错: {str(e)}")
        print(f"错误类型: {type(e)}")
        import traceback
        print(f"错误堆栈: {traceback.format_exc()}")

def decay_preferences():
    """
    每12小时执行一次的偏好系数衰减
    """
    try:
        with scheduler.app.app_context():
            # 获取所有用户
            users = User.query.all()
            for user in users:
                modified = False
                
                # 所有偏好字段
                preference_fields = [
                    'like_yueqi', 'like_qinpu', 'like_jifa', 'like_zuopin',
                    'like_heji', 'like_jizai', 'like_qinjia', 'like_renwu',
                    'like_tuanti', 'like_faxingwu'
                ]
                
                # 对每个大于1的偏好系数进行衰减
                for field in preference_fields:
                    current_value = getattr(user, field)
                    if current_value > 1.0:
                        new_value = round(max(1.0, current_value - 0.03), 2)
                        if new_value != current_value:
                            setattr(user, field, new_value)
                            modified = True
                            print(f"用户 {user.id} 的 {field} 从 {current_value} 衰减到 {new_value}")
                
                # 如果有修改，更新数据库
                if modified:
                    try:
                        db.session.commit()
                        print(f"成功更新用户 {user.id} 的偏好系数")
                    except Exception as db_error:
                        print(f"更新用户 {user.id} 的偏好系数失败: {str(db_error)}")
                        db.session.rollback()
                    
    except Exception as e:
        print(f"偏好衰减过程出错: {str(e)}")

def init_scheduler(app):
    """
    初始化调度器
    """
    scheduler.init_app(app)
    scheduler.start()
    
    # 添加定时任务
    scheduler.add_job(
        id='decay_preferences',
        func=decay_preferences,
        trigger='interval',
        hours=12
    )

def remove_punctuation(text):
    """移除字符串中的标点符号"""
    if not isinstance(text, str):
        return text
    # 匹配所有的标点符号（包括中文和英文标点）
    pattern = r'[^\w\s\u4e00-\u9fff]'
    return re.sub(pattern, '', text)

@knowledge_graph_bp.route('/search', methods=['POST'])
def search_nodes():
    try:
        data = request.get_json()
        keywords = data.get('keywords', '')
        node_types = data.get('node_types', [])
        search_mode = data.get('search_mode', 'exact')
        limit = data.get('limit', 100)

        # 尝试获取用户ID，但不强制要求登录
        current_user_id = None
        try:
            verify_jwt_in_request()
            current_user_id = get_jwt_identity()
        except:
            pass  # 如果用户未登录，继续执行但不更新偏好
        
        # 严格检查是否是全选状态
        all_node_types = [
            "历史人物", "发行物", "古琴乐器", "古琴技法", "古琴琴家",
            "古琴音乐作品", "古琴音乐作品合集", "琴曲谱集", "相关团体", "相关记载"
        ]
        is_truly_all_selected = set(node_types) == set(all_node_types)
        '''在新增关系时，如果节点类型为空，则默认选择所有类型'''
        if not node_types:
            node_types = all_node_types
            is_truly_all_selected = True
        # 只有在非全选状态下才更新用户偏好
        if current_user_id and not is_truly_all_selected and node_types:
            update_user_preference(current_user_id, node_types)

        # 清理关键词中的标点符号
        clean_keywords = remove_punctuation(keywords)

        with neo4j_driver.session() as session:
            # 构建查询条件
            where_clauses = []
            where_clauses2 = ''
            
            # 关键词搜索条件
            if clean_keywords:
                # 所有节点都有主名称和别名属性
                if search_mode == "exact":
                    where_clauses.append("""
                        (n.主名称 CONTAINS $keywords OR 
                        n.别名 CONTAINS $keywords)
                    """)
                else:
                    where_clauses.append("""
                        (n.主名称 CONTAINS $keywords OR 
                        n.别名 CONTAINS $keywords)
                    """)
                where_clauses2 = "m.主名称 CONTAINS $keywords OR m.别名 CONTAINS $keywords"
            else:
                where_clauses2 = "true"
            # 节点类型过滤
            if node_types:
                type_filter = " OR ".join([f"n:{node_type}" for node_type in node_types])
                where_clauses.append(f"({type_filter})")
            
            # 组合所有条件
            where_clause = " AND ".join(where_clauses) if where_clauses else "true"
            m_type_filter = "(m: "+"|".join([f"{node_type}" for node_type in node_types])+")"
            # 执行查询
            query = f"""
            MATCH (n)
            WHERE {where_clause}
            WITH n
            OPTIONAL MATCH (n)-[r]->{m_type_filter}
            WHERE {where_clauses2}
            RETURN n, r, m
            LIMIT {limit}
            """
            
            # print("Executing query:", query) 
            # print("Parameters:", {
            #     "keywords": clean_keywords,
            #     "original_keywords": keywords
            # })
            if clean_keywords:
                result = session.run(query, keywords=clean_keywords)
            else:
                result = session.run(query)
            # 处理结果
            nodes = {}
            edges = []
            for record in result:
                start_node = record["n"]
                rel = record["r"]
                end_node = record["m"]
                if start_node == end_node:
                    continue
                if start_node.element_id not in nodes:
                    # 获取节点类型
                    type = list(start_node.labels)[0] if start_node.labels else "Unknown"
                    
                    # 在应用层进行精确匹配过滤
                    if clean_keywords and search_mode == "exact":
                        node_name = remove_punctuation(start_node.get("主名称", ""))
                        aliases = start_node.get("别名", "").split(";")
                        clean_aliases = [remove_punctuation(alias) for alias in aliases]
                        
                        if clean_keywords != node_name and clean_keywords not in clean_aliases:
                            continue
                    
                    nodes[start_node.element_id] = {
                        "id": start_node.element_id,
                        "type": type,
                        "properties": dict(start_node)
                    }
                
                # 处理关系和目标节点
                if end_node:
                    if end_node.element_id not in nodes:
                        # 同样处理目标节点的类型
                        type = list(end_node.labels)[0] if end_node.labels else "Unknown"
                        if clean_keywords and search_mode == "exact":
                            node_name = remove_punctuation(end_node.get("主名称", ""))
                            aliases = end_node.get("别名", "").split(";")
                            clean_aliases = [remove_punctuation(alias) for alias in aliases]
                            
                            if clean_keywords != node_name and clean_keywords not in clean_aliases:
                                continue
                        nodes[end_node.element_id] = {
                            "id": end_node.element_id,
                            "type": type,
                            "properties": dict(end_node)
                        }
                    edges.append({
                        "id": str(rel.element_id),
                        "from": rel.start_node.element_id,
                        "to": rel.end_node.element_id,
                        "label": rel.type,
                        "properties": dict(rel)
                    })
            print(f"找到 {len(nodes)} 个节点和 {len(edges)} 条关系")
            return jsonify({
                "nodes": list(nodes.values()),
                "edges": edges
            })
    
    except Exception as e:
        print("Error:", str(e))  # 调试用
        return jsonify({"error": str(e)}), 500

@knowledge_graph_bp.route('/expand', methods=['POST'])
def expand_node():
    try:
        data = request.get_json()
        node_id = data.get('node_id')
        node_types = data.get('node_types', [])
        expansion_mode = data.get('expansion_mode', 'single')
        is_all_selected = data.get('is_all_selected', True)

        if not node_id:
            return jsonify({"error": "Missing node_id parameter"}), 400

        # 尝试获取用户ID，但不强制要求登录
        current_user_id = None
        try:
            verify_jwt_in_request()
            current_user_id = get_jwt_identity()
        except:
            pass  # 如果用户未登录，继续执行但不更新偏好

        # 严格检查是否是全选状态
        all_node_types = [
            "历史人物", "发行物", "古琴乐器", "古琴技法", "古琴琴家",
            "古琴音乐作品", "古琴音乐作品合集", "琴曲谱集", "相关团体", "相关记载"
        ]
        is_truly_all_selected = set(node_types) == set(all_node_types)
        
        
        # 获取根节点的类型
        root_node_type = None
        with neo4j_driver.session() as session:
            query = """
            MATCH (n)
            WHERE elementId(n) = $element_id
            RETURN labels(n) as labels
            """
            result = session.run(query, element_id=node_id)
            record = result.single()
            if record and record["labels"]:
                neo4j_label = record["labels"][0]  # 获取第一个标签
                root_node_type = neo4j_label  # 转换为中文类型
        
        if current_user_id:
            print("开始更新偏好系数")
            print(f"选中的节点类型: {node_types}")
            print(f"根节点类型: {root_node_type}")
            
            # 如果不是全选状态，更新选中类型的偏好
            if not is_truly_all_selected and node_types:
                update_user_preference(current_user_id, node_types)
            
            # 无论是否全选，都要更新根节点类型的偏好（+0.01）
            if root_node_type:
                update_user_preference(
                    current_user_id, 
                    [root_node_type], 
                    is_expand=True,
                    target_node_type=root_node_type
                )
            else:
                print(f"警告：无法识别的根节点类型")

        with neo4j_driver.session() as session:
            if node_types and len(node_types) > 0:
                # 构造节点类型过滤器
                node_types_filter = " OR ".join([f"m:{node_type}" for node_type in node_types])
                query = f"""
                MATCH (n)
                WHERE elementId(n) = $element_id
                MATCH (n)-[r]-(m)
                WHERE ({node_types_filter})
                RETURN n, r, m
                """
            else:
                # 无类型过滤的查询
                query = """
                MATCH (n)
                WHERE elementId(n) = $element_id
                MATCH (n)-[r]-(m)
                RETURN n, r, m
                """

            result = session.run(query, element_id=node_id)

            # 初始化数据容器
            nodes = {}
            edges = []

            for record in result:
                # 当前主节点
                start_node = record["n"]
                rel = record["r"]
                end_node = record["m"]
                if start_node == end_node:
                    continue
                # 处理起点节点
                if start_node and start_node.element_id not in nodes:
                    type = list(start_node.labels)[0] if start_node.labels else "Unknown"
                    nodes[start_node.element_id] = {
                        "id": start_node.element_id,
                        "type": type,
                        "name": start_node.get("主名称", ""),
                        "properties": dict(start_node)
                    }
                    # print(nodes[start_node.element_id])

                # 处理终点节点
                if end_node and end_node.element_id not in nodes:
                    type = list(end_node.labels)[0] if end_node.labels else "Unknown"
                    nodes[end_node.element_id] = {
                        "id": end_node.element_id,
                        "type": type,
                        "name": end_node.get("主名称", ""),
                        "properties": dict(end_node)
                    }

                # 处理关系（防止重复）
                edge = {
                    "id": str(rel.element_id),
                    "from": rel.start_node.element_id,
                    "to": rel.end_node.element_id,
                    "label": rel.type,
                    "arrows": "to",
                }
                # print(f"添加关系: {rel.start_node.element_id} -[{rel.type}]-> {rel.end_node.element_id}")
                edges.append(edge)

            print(f"找到 {len(nodes)} 个节点和 {len(edges)} 条关系")

            return jsonify({
                "nodes": list(nodes.values()),
                "edges": edges
            })

    
    except Exception as e:
        print("查询错误:", str(e))
        return jsonify({"error": str(e)}), 500

@knowledge_graph_bp.route('/node-types', methods=['GET'])
def get_node_types():
    try:
        # 预定义的节点类型列表
        predefined_types = [
            "历史人物",
            "发行物",
            "古琴乐器",
            "古琴技法",
            "古琴琴家",
            "古琴音乐作品",
            "古琴音乐作品合集",
            "琴曲谱集",
            "相关团体",
            "相关记载"
        ]
        return jsonify({"types": predefined_types})
    except Exception as e:
        print("Error:", str(e))  # 调试用
        return jsonify({"error": str(e)}), 500

@knowledge_graph_bp.route('/relationships-count', methods=['POST'])
def get_relationships_count():
    try:
        data = request.get_json()
        source_id = data.get('source_id')
        target_id = data.get('target_id')

        if not source_id or not target_id:
            return jsonify({'error': 'Missing source_id or target_id'}), 400
            
        # 使用更简洁的缓存键格式
        cache_key = f'rel_count:{source_id}_{target_id}'
        # print(f"检查缓存键: {cache_key}")
        cached_result = redis_client.get(cache_key)
        if cached_result:
            print("缓存命中")
            return jsonify(json.loads(cached_result))
        else:
            print("缓存未命中，从Neo4j查询")
            
        with neo4j_driver.session() as session:
            # 直接关系查询
            direct_query = """
            MATCH (source)-[r]-(target)
            WHERE elementId(source) = $source_id AND elementId(target) = $target_id
            RETURN count(r) as direct_count
            """
            direct_result = session.run(direct_query, source_id=source_id, target_id=target_id)
            direct_count = direct_result.single()['direct_count']
            
            # 间接关系查询
            indirect_query = """
            MATCH (source)-[r1]-(intermediate)-[r2]-(target)
            WHERE elementId(source) = $source_id 
            AND elementId(target) = $target_id
            AND elementId(intermediate) <> $source_id 
            AND elementId(intermediate) <> $target_id
            RETURN count(*) as indirect_count
            """
            indirect_result = session.run(indirect_query, source_id=source_id, target_id=target_id)
            indirect_count = indirect_result.single()['indirect_count']
            
            result = {
                'direct_count': direct_count,
                'indirect_count': indirect_count
            }
            
            # 存入缓存
            try:
                redis_client.setex(
                    cache_key,
                    int(CACHE_EXPIRY.total_seconds()),
                    json.dumps(result)
                )
                print(f"结果已缓存: {result}")
            except Exception as redis_error:
                print(f"Redis缓存错误: {str(redis_error)}")
            
            return jsonify(result)
            
    except Exception as e:
        print(f"Error calculating relationship counts: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 添加实体管理API端点
@knowledge_graph_bp.route('/entity', methods=['POST'])
@jwt_required()
def create_entity():
    try:
        data = request.get_json()
        entity_type = data.get('type')
        properties = data.get('properties', {})
        
        if not entity_type:
            return jsonify({'error': 'Missing entity type'}), 400
            
        if '主名称' not in properties or not properties['主名称'].strip():
            return jsonify({'error': '实体必须包含主名称属性'}), 400
        
        with neo4j_driver.session() as session:
            # 创建节点
            query = f"""
            CREATE (n:{entity_type} $properties)
            RETURN n, elementId(n) as id
            """
            
            result = session.run(query, properties=properties)
            record = result.single()
            
            if not record:
                return jsonify({'error': '创建实体失败'}), 500
                
            node = record['n']
            node_id = record['id']
            
            # 返回创建的实体
            entity = {
                'id': node_id,
                'type': entity_type,
                'properties': dict(node)
            }
            
            return jsonify({
                'success': True,
                'entity': entity
            })
        
    except Exception as e:
        print(f"创建实体错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

@knowledge_graph_bp.route('/entity/<entity_id>', methods=['PUT'])
@jwt_required()
def update_entity(entity_id):
    try:
        data = request.get_json()
        properties = data.get('properties', {})
        
        if '主名称' not in properties or not properties['主名称'].strip():
            return jsonify({'error': '实体必须包含主名称属性'}), 400
        
        with neo4j_driver.session() as session:
            # 获取当前节点类型
            type_query = """
            MATCH (n)
            WHERE elementId(n) = $element_id
            RETURN labels(n) as labels
            """
            
            type_result = session.run(type_query, element_id=entity_id)
            type_record = type_result.single()
            
            if not type_record:
                return jsonify({'error': '找不到实体'}), 404
                
            entity_type = type_record['labels'][0]
            
            # 更新节点属性
            query = """
            MATCH (n)
            WHERE elementId(n) = $element_id
            SET n = $properties
            RETURN n, elementId(n) as id
            """
            
            result = session.run(query, element_id=entity_id, properties=properties)
            record = result.single()
            
            if not record:
                return jsonify({'error': '更新实体失败'}), 500
                
            node = record['n']
            node_id = record['id']
            
            # 返回更新后的实体
            entity = {
                'id': node_id,
                'type': entity_type,
                'properties': dict(node)
            }
            
            return jsonify({
                'success': True,
                'entity': entity
            })
        
    except Exception as e:
        print(f"更新实体错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

@knowledge_graph_bp.route('/entity/<entity_id>', methods=['DELETE'])
@jwt_required()
def delete_entity(entity_id):
    try:
        with neo4j_driver.session() as session:
            # 删除关联的关系
            relations_query = """
            MATCH (n)-[r]-()
            WHERE elementId(n) = $element_id
            DELETE r
            """
            
            session.run(relations_query, element_id=entity_id)
            
            # 删除节点
            query = """
            MATCH (n)
            WHERE elementId(n) = $element_id
            DELETE n
            """
            
            session.run(query, element_id=entity_id)
            
            return jsonify({
                'success': True,
                'message': '实体及其关系已被删除'
            })
        
    except Exception as e:
        print(f"删除实体错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 获取所有关系类型
@knowledge_graph_bp.route('/relation-types', methods=['GET'])
def get_relation_types():
    try:
        with neo4j_driver.session() as session:
            query = """
            MATCH ()-[r]->()
            RETURN DISTINCT type(r) as type
            """
            
            result = session.run(query)
            types = [record['type'] for record in result]
            
            return jsonify({
                'types': types
            })
        
    except Exception as e:
        print(f"获取关系类型错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 搜索关系
@knowledge_graph_bp.route('/search-relations', methods=['POST'])
def search_relations():
    try:
        data = request.get_json()
        source_name = data.get('source_name', '')
        target_name = data.get('target_name', '')
        relation_type = data.get('relation_type', '')
        
        where_clauses = []
        params = {}
        
        if source_name:
            where_clauses.append("source.主名称 CONTAINS $source_name")
            params['source_name'] = source_name
            
        if target_name:
            where_clauses.append("target.主名称 CONTAINS $target_name")
            params['target_name'] = target_name
            
        where_clause = " AND ".join(where_clauses) if where_clauses else "true"
        
        # 准备关系类型过滤
        relation_filter = ""
        if relation_type:
            relation_filter = f"type(r) = '{relation_type}'"
        else:
            relation_filter = "true"
        
        with neo4j_driver.session() as session:
            query = f"""
            MATCH (source)-[r]->(target)
            WHERE {relation_filter}
            AND {where_clause}
            RETURN source, r, target, elementId(source) as source_id, elementId(target) as target_id, elementId(r) as relation_id, type(r) as relation_type
            LIMIT 100
            """
            
            result = session.run(query, **params)
            
            relationships = []
            for record in result:
                source_node = record['source']
                target_node = record['target']
                relation = record['r']
                
                # 获取源节点和目标节点的类型
                source_type = list(source_node.labels)[0] if source_node.labels else "Unknown"
                target_type = list(target_node.labels)[0] if target_node.labels else "Unknown"
                
                # 构建关系对象
                relationship = {
                    'id': record['relation_id'],
                    'type': record['relation_type'],
                    'properties': dict(relation),
                    'source': {
                        'id': record['source_id'],
                        'type': source_type,
                        'properties': dict(source_node)
                    },
                    'target': {
                        'id': record['target_id'],
                        'type': target_type,
                        'properties': dict(target_node)
                    }
                }
                
                relationships.append(relationship)
                
            return jsonify({
                'relationships': relationships
            })
        
    except Exception as e:
        print(f"搜索关系错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 创建关系
@knowledge_graph_bp.route('/relation', methods=['POST'])
@jwt_required()
def create_relation():
    try:
        data = request.get_json()
        source_id = data.get('source_id')
        target_id = data.get('target_id')
        relation_type = data.get('type')
        properties = data.get('properties', {})
        
        if not source_id or not target_id or not relation_type:
            return jsonify({'error': '缺少关系必要参数'}), 400
        
        with neo4j_driver.session() as session:
            # 创建关系
            query = """
            MATCH (source), (target)
            WHERE elementId(source) = $source_id AND elementId(target) = $target_id
            CREATE (source)-[r:`%s` $properties]->(target)
            RETURN source, r, target, elementId(source) as source_id, elementId(target) as target_id, elementId(r) as relation_id
            """ % relation_type
            
            result = session.run(query, source_id=source_id, target_id=target_id, properties=properties)
            record = result.single()
            
            if not record:
                return jsonify({'error': '创建关系失败'}), 500
                
            source_node = record['source']
            target_node = record['target']
            relation = record['r']
            
            # 获取源节点和目标节点的类型
            source_type = list(source_node.labels)[0] if source_node.labels else "Unknown"
            target_type = list(target_node.labels)[0] if target_node.labels else "Unknown"
            
            # 构建返回的关系对象
            relationship = {
                'id': record['relation_id'],
                'type': relation_type,
                'properties': dict(relation),
                'source': {
                    'id': record['source_id'],
                    'type': source_type,
                    'properties': dict(source_node)
                },
                'target': {
                    'id': record['target_id'],
                    'type': target_type,
                    'properties': dict(target_node)
                }
            }
            
            return jsonify({
                'success': True,
                'relationship': relationship
            })
        
    except Exception as e:
        print(f"创建关系错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 更新关系
@knowledge_graph_bp.route('/relation/<relation_id>', methods=['PUT'])
@jwt_required()
def update_relation(relation_id):
    try:
        data = request.get_json()
        relation_type = data.get('type')
        properties = data.get('properties', {})
        
        if not relation_type:
            return jsonify({'error': '缺少关系类型'}), 400
        
        with neo4j_driver.session() as session:
            # 删除原有关系
            delete_query = """
            MATCH ()-[r]->()
            WHERE elementId(r) = $relation_id
            WITH r, startNode(r) as source, endNode(r) as target
            DELETE r
            RETURN source, target, elementId(source) as source_id, elementId(target) as target_id
            """
            
            delete_result = session.run(delete_query, relation_id=relation_id)
            delete_record = delete_result.single()
            
            if not delete_record:
                return jsonify({'error': '找不到要更新的关系'}), 404
                
            source_node = delete_record['source']
            target_node = delete_record['target']
            source_id = delete_record['source_id']
            target_id = delete_record['target_id']
            
            # 创建新的关系
            create_query = """
            MATCH (source), (target)
            WHERE elementId(source) = $source_id AND elementId(target) = $target_id
            CREATE (source)-[r:`%s` $properties]->(target)
            RETURN source, r, target, elementId(source) as source_id, elementId(target) as target_id, elementId(r) as relation_id
            """ % relation_type
            
            create_result = session.run(create_query, source_id=source_id, target_id=target_id, properties=properties)
            create_record = create_result.single()
            
            if not create_record:
                return jsonify({'error': '更新关系失败'}), 500
                
            # 获取源节点和目标节点的类型
            source_type = list(source_node.labels)[0] if source_node.labels else "Unknown"
            target_type = list(target_node.labels)[0] if target_node.labels else "Unknown"
            
            # 构建返回的关系对象
            relationship = {
                'id': create_record['relation_id'],
                'type': relation_type,
                'properties': dict(create_record['r']),
                'source': {
                    'id': create_record['source_id'],
                    'type': source_type,
                    'properties': dict(source_node)
                },
                'target': {
                    'id': create_record['target_id'],
                    'type': target_type,
                    'properties': dict(target_node)
                }
            }
            
            return jsonify({
                'success': True,
                'relationship': relationship
            })
        
    except Exception as e:
        print(f"更新关系错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 删除关系
@knowledge_graph_bp.route('/relation/<relation_id>', methods=['DELETE'])
@jwt_required()
def delete_relation(relation_id):
    try:
        with neo4j_driver.session() as session:
            query = """
            MATCH ()-[r]->()
            WHERE elementId(r) = $relation_id
            DELETE r
            """
            
            session.run(query, relation_id=relation_id)
            
            return jsonify({
                'success': True,
                'message': '关系已被删除'
            })
        
    except Exception as e:
        print(f"删除关系错误: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 修改获取默认图谱数据的端点
@knowledge_graph_bp.route('/default-graph', methods=['GET'])
def get_default_graph():
    try:
        with neo4j_driver.session() as session:
            # 先查询四个主要节点
            main_nodes_query = """
            MATCH (n)
            WHERE (n.主名称 = '古琴大师' OR n.主名称 = '传世名琴' OR n.主名称 = '琴学著作' OR n.主名称 = '著名流派') AND n:相关团体
               OR (n.主名称 = '古琴经典曲目' AND n:古琴音乐作品合集)
            RETURN n
            """
            
            main_nodes_result = session.run(main_nodes_query)
            
            # 初始化数据容器
            nodes = {}
            main_node_ids = []
            
            # 处理主要节点
            for record in main_nodes_result:
                node = record["n"]
                if node.element_id not in nodes:
                    type = list(node.labels)[0] if node.labels else "Unknown"
                    nodes[node.element_id] = {
                        "id": node.element_id,
                        "type": type,
                        "properties": dict(node)
                    }
                    main_node_ids.append(node.element_id)
            
            if len(main_node_ids) < 1:
                print("警告：没有找到任何主要节点")
                return jsonify({"nodes": [], "edges": []})
            
            # 查询这些主节点的所有一度关系及相关节点
            relationships_query = """
            MATCH (n)-[r]-(m)
            WHERE elementId(n) IN $main_node_ids
            RETURN n, r, m
            """
            
            rel_result = session.run(relationships_query, main_node_ids=main_node_ids)
            
            # 存储边数据
            edges = []
            
            for record in rel_result:
                source_node = record["n"]
                rel = record["r"]
                target_node = record["m"]
                
                # 确保源节点存在于节点集合中
                if source_node.element_id not in nodes:
                    source_type = list(source_node.labels)[0] if source_node.labels else "Unknown"
                    nodes[source_node.element_id] = {
                        "id": source_node.element_id,
                        "type": source_type,
                        "properties": dict(source_node)
                    }
                
                # 添加目标节点到节点集合
                if target_node.element_id not in nodes:
                    target_type = list(target_node.labels)[0] if target_node.labels else "Unknown"
                    nodes[target_node.element_id] = {
                        "id": target_node.element_id,
                        "type": target_type,
                        "properties": dict(target_node)
                    }
                
                # 添加关系到边集合
                edges.append({
                    "id": rel.element_id,
                    "from": rel.start_node.element_id,
                    "to": rel.end_node.element_id,
                    "label": rel.type,
                    "properties": dict(rel)
                })
            
            
            print(f"默认图谱：找到 {len(nodes)} 个节点和 {len(edges)} 条关系")
            print(f"主要节点：找到 {len(main_node_ids)} 个节点")
            
            # 确保没有重复的边
            unique_edges = []
            edge_ids = set()
            
            for edge in edges:
                if edge["id"] not in edge_ids:
                    edge_ids.add(edge["id"])
                    unique_edges.append(edge)
            
            return jsonify({
                "nodes": list(nodes.values()),
                "edges": unique_edges
            })
    
    except Exception as e:
        print(f"获取默认图谱出错: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500 