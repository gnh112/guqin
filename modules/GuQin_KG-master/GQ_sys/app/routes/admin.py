from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app import db
from app.models import User
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
import jwt

admin_bp = Blueprint('admin', __name__)

# ===== 辅助函数：从 token 中获取用户信息 =====
# ===== 辅助函数：从 token 中获取用户信息 =====
def get_user_from_token():
    """从请求中提取 token，解析用户信息，返回 User 对象"""
    token = None
    
    # 1. 从 Cookie 获取
    token = request.cookies.get('Admin-Token')
    
    # 2. 从 Authorization 头获取
    if not token:
        auth_header = request.headers.get('Authorization')
        if auth_header and auth_header.startswith('Bearer '):
            token = auth_header[7:]
    
    if not token:
        print("⚠️ 未找到 token")
        return None, '缺少令牌'
    
    try:
        # 不验证签名，只解析内容
        decoded = jwt.decode(token, options={"verify_signature": False})
        print(f"✅ token 解析成功: {decoded}")
        
        # 获取用户标识
        user_id = decoded.get('sub') or decoded.get('user_id') or decoded.get('username')
        if not user_id:
            print("⚠️ token 中无用户标识")
            return None, 'token 中无用户标识'
        
        print(f"🔍 正在查询用户: user_id={user_id}")
        
        # ===== 关键修改：根据类型选择查询方式 =====
        user = None
        
        # 如果是纯数字字符串，按主键查询
        if isinstance(user_id, int) or (isinstance(user_id, str) and user_id.isdigit()):
            user = User.query.get(int(user_id))
        else:
            # 否则按用户名查询（若依的 user_name 字段）
            user = User.query.filter_by(user_name=user_id).first()
        
        if user:
            print(f"✅ 查询结果: user_id={user.user_id}, user_name={user.user_name}")
        else:
            print(f"⚠️ 用户不存在: {user_id}")
            return None, f'用户不存在: {user_id}'
        
        return user, None
        
    except Exception as e:
        print(f"❌ token 解析失败: {e}")
        import traceback
        traceback.print_exc()
        return None, f'token 解析失败: {str(e)}'


# ===== 管理员权限装饰器 =====
def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user, error = get_user_from_token()
        print(f"=== admin_required: user={user}, error={error} ===")
        
        if error:
            return jsonify({
                'code': 401,
                'message': error
            }), 401
        
        if not user:
            return jsonify({
                'code': 401,
                'message': '用户对象为空'
            }), 401
        
        if not user.is_admin:
            print(f"⚠️ 用户 {user.user_name} 不是管理员")
            return jsonify({
                'code': 403,
                'message': '需要管理员权限'
            }), 403
        
        return fn(*args, **kwargs)
    return wrapper

# 主页面：加载管理后台
@admin_bp.route('/dashboard')
def dashboard():
    return render_template('dashboard_admin.html', title="管理员后台")

######################
# 以下为各个模块的接口
######################

# 1. 首页（模块入口）
@admin_bp.route('/home')
def admin_home():
    return render_template('admin_home.html', title="首页")

# 2. 用户管理模块
@admin_bp.route('/users', methods=['GET'])
@jwt_required()
@admin_required
def get_users():
    users = User.query.all()
    return jsonify({
        'status': 200,
        'users': [user.to_dict() for user in users]
    })

@admin_bp.route('/users/<int:user_id>', methods=['GET'])
@jwt_required()
@admin_required
def get_user(user_id):
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'status': 200,
        'user': user.to_dict()
    })

@admin_bp.route('/users/<int:user_id>', methods=['PUT'])
@jwt_required()
@admin_required
def update_user(user_id):
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    data = request.get_json()
    
    if 'nickname' in data and data['nickname']:
        user.nickname = data['nickname']

    if 'email' in data:
        existing_user = User.query.filter_by(email=data['email']).first()
        if existing_user and existing_user.id != user_id:
            return jsonify({
                'status': 400,
                'message': '邮箱已被使用'
            }), 400
        user.email = data['email']
    
    if 'role' in data:
        if data['role'] not in ['user', 'admin']:
            return jsonify({
                'status': 400,
                'message': '无效的角色'
            }), 400
        user.role = data['role']
    
    if 'password' in data:
        user.set_password(data['password'])
    
    db.session.commit()
    
    return jsonify({
        'status': 200,
        'message': '更新成功',
        'user': user.to_dict()
    })

@admin_bp.route('/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
@admin_required
def delete_user(user_id):
    user = User.query.get(user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    current_user_id = get_jwt_identity()
    if user_id == current_user_id:
        return jsonify({
            'status': 400,
            'message': '不能删除自己的账号'
        }), 400
    
    db.session.delete(user)
    db.session.commit()
    
    return jsonify({
        'status': 200,
        'message': '删除成功'
    })

# 新增用户
@admin_bp.route('/users/add', methods=['GET', 'POST'])
def admin_add_user():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']
        nickname = request.form['nickname']
        if User.query.filter((User.username==username) | (User.email==email)).first():
            flash("账户或邮箱已存在")
            return redirect(url_for('admin.admin_add_user'))
        user = User(username=username, email=email, role=role, nickname=nickname)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash("用户添加成功")
        return redirect(url_for('admin.admin_users'))
    return render_template('admin_user_form.html', title="新增用户", user=None)

# 编辑用户信息
@admin_bp.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
def admin_edit_user(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == 'POST':
        user.username = request.form['username']
        user.nickname = request.form['nickname']
        user.email = request.form['email']
        password = request.form.get('password')
        if password:
            user.set_password(password)
        db.session.commit()
        flash("用户信息更新成功")
        return redirect(url_for('admin.admin_users'))
    return render_template('admin_user_form.html', title="编辑用户", user=user)

# 删除用户
@admin_bp.route('/users/delete/<int:user_id>')
def admin_delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash("不能删除管理员")
    else:
        db.session.delete(user)
        db.session.commit()
        flash("用户已删除")
    return redirect(url_for('admin.admin_users'))

# 3. 个人中心模块
@admin_bp.route('/profile')
def admin_profile():
    admin_user = User.query.filter_by(role='admin').first()
    return render_template('admin_profile.html', title="个人中心", user=admin_user)


# ============================================================
# 4. 知识图谱手动添加模块（直接操作Neo4j）
#    适配你的属性名: 编号, 主名称, 其他属性
# ============================================================

from neo4j import GraphDatabase
import json
import os
import jwt
from flask import request

# ============ Neo4j 连接配置 ============
NEO4J_URI = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
NEO4J_USER = os.getenv('NEO4J_USER', 'neo4j')
NEO4J_PASSWORD = os.getenv('NEO4J_PASSWORD', '12345678')

class Neo4jDriver:
    _driver = None
    
    @classmethod
    def get_driver(cls):
        if cls._driver is None:
            cls._driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
        return cls._driver

def run_cypher(query, params=None):
    with Neo4jDriver.get_driver().session() as session:
        result = session.run(query, params or {})
        return [record.data() for record in result]


# ---------- 4.1 获取实体类型 ----------
@admin_bp.route('/guqin/kg-builder/entity/types', methods=['GET'])
@admin_required
def kg_get_entity_types():
    try:
        query = "CALL db.labels() YIELD label RETURN label ORDER BY label"
        result = run_cypher(query)
        labels = [r['label'] for r in result if not r['label'].startswith('_')]
        if not labels:
            labels = ['古琴琴家', '古琴音乐作品', '琴曲谱集', '古琴乐器', '古琴技法', 
                      '发行物', '历史人物', '相关团体', '相关记载']
        return jsonify({'code': 200, 'data': labels})
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.2 获取关系类型 ----------
@admin_bp.route('/guqin/kg-builder/relation/types', methods=['GET'])
@admin_required
def kg_get_relation_types():
    try:
        query = "CALL db.relationshipTypes() YIELD relationshipType RETURN relationshipType"
        result = run_cypher(query)
        types = [r['relationshipType'] for r in result]
        if not types:
            types = ['创作', '演绎', '打谱', '收录', '师承', '编写', '收藏', 
                     '制造', '代表人物', '代表曲目', '包含', '相关']
        return jsonify({'code': 200, 'data': types})
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.3 搜索实体（适配 主名称 字段） ----------
@admin_bp.route('/guqin/kg-builder/entity/search', methods=['GET'])
@admin_required
def kg_search_entities():
    entity_type = request.args.get('type')
    keyword = request.args.get('q', '')
    limit = request.args.get('limit', 10, type=int)
    
    if not entity_type:
        return jsonify({'code': 400, 'message': '缺少类型参数'}), 400
    
    # 使用实际字段名：主名称
    query = """
        MATCH (n:`{type}`)
        WHERE n.主名称 CONTAINS $keyword
        RETURN n.编号 AS id, n.主名称 AS name
        ORDER BY n.主名称
        LIMIT $limit
    """.format(type=entity_type)
    
    try:
        result = run_cypher(query, {'keyword': keyword, 'limit': limit})
        return jsonify({'code': 200, 'data': {'results': result}})
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.4 获取实体数量 ----------
@admin_bp.route('/guqin/kg-builder/entity/count', methods=['GET'])
@admin_required
def kg_get_entity_count():
    entity_type = request.args.get('type')
    
    if not entity_type:
        return jsonify({'code': 400, 'message': '缺少类型参数'}), 400
    
    query = "MATCH (n:`{type}`) RETURN COUNT(n) AS count".format(type=entity_type)
    try:
        result = run_cypher(query)
        count = result[0]['count'] if result else 0
        return jsonify({'code': 200, 'data': {'count': count}})
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.5 添加实体（适配 编号/主名称 字段） ----------
@admin_bp.route('/guqin/kg-builder/entity', methods=['POST'])
@admin_required
def kg_add_entity():
    data = request.get_json()
    entity_type = data.get('entity_type')
    entity_data = data.get('data', {})
    links = data.get('links', [])
    
    if not entity_type:
        return jsonify({'code': 400, 'message': '缺少实体类型'}), 400
    if not entity_data.get('name'):
        return jsonify({'code': 400, 'message': '缺少主名称'}), 400
    
    # 生成编号
    max_id_query = """
        MATCH (n:`{type}`)
        RETURN max(toInteger(n.编号)) AS max_id
    """.format(type=entity_type)
    try:
        result = run_cypher(max_id_query)
        max_id = result[0]['max_id'] if result and result[0]['max_id'] else 0
        entity_id = str(max_id + 1)
    except:
        entity_id = '1'
    
    # 构建属性 - 使用实际字段名
    props = {
        '编号': entity_id,
        '主名称': entity_data.get('name', '').strip(),
	'类别': entity_type
    }
    
    # 处理别名（放在其他属性里）
    other_props = {}
    if entity_data.get('aliases'):
        other_props['别名'] = entity_data.get('aliases', '').strip()
    
    # 合并其他属性
    input_props = entity_data.get('properties', {})
    for key, value in input_props.items():
        other_props[key] = value
    
    if other_props:
        props['其他属性'] = json.dumps(other_props, ensure_ascii=False)
    
    if links:
        props['参考链接'] = links
    
    # 生成 Cypher
    set_clauses = []
    for key, value in props.items():
        if isinstance(value, list):
            set_clauses.append(f"n.`{key}` = ${key}")
        elif isinstance(value, str):
            set_clauses.append(f"n.`{key}` = ${key}")
        else:
            set_clauses.append(f"n.`{key}` = ${key}")
    
    cypher = """
        CREATE (n:`{type}`)
        SET {set_clauses}
        RETURN n.编号 AS id, n.主名称 AS name
    """.format(type=entity_type, set_clauses=', '.join(set_clauses))
    
    try:
        run_cypher(cypher, props)
        return jsonify({
            'code': 200,
            'message': f'成功添加 {entity_type}: {entity_data.get("name")}',
            'data': {'entity_id': entity_id}
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.6 添加关系 ----------
@admin_bp.route('/guqin/kg-builder/relation', methods=['POST'])
@admin_required
def kg_add_relation():
    data = request.get_json()
    
    subject_type = data.get('subject_type')
    subject_id = data.get('subject_id')
    relation_type = data.get('relation_type')
    object_type = data.get('object_type')
    object_id = data.get('object_id')
    
    if not all([subject_type, subject_id, relation_type, object_type, object_id]):
        return jsonify({'code': 400, 'message': '缺少必填字段'}), 400
    
    # 检查主体是否存在（使用 编号 字段）
    check_query = """
        MATCH (n:`{type}` {{编号: $id}})
        RETURN COUNT(n) AS count
    """.format(type=subject_type)
    result = run_cypher(check_query, {'id': subject_id})
    if not result or result[0]['count'] == 0:
        return jsonify({'code': 400, 'message': f'主体不存在: {subject_type} {subject_id}'}), 400
    
    check_query = """
        MATCH (n:`{type}` {{编号: $id}})
        RETURN COUNT(n) AS count
    """.format(type=object_type)
    result = run_cypher(check_query, {'id': object_id})
    if not result or result[0]['count'] == 0:
        return jsonify({'code': 400, 'message': f'客体不存在: {object_type} {object_id}'}), 400
    
    cypher = """
        MATCH (a:`{stype}` {{编号: $sid}})
        MATCH (b:`{otype}` {{编号: $oid}})
        MERGE (a)-[r:{rtype}]->(b)
        RETURN type(r) AS relation
    """.format(
        stype=subject_type,
        rtype=relation_type,
        otype=object_type
    )
    
    try:
        run_cypher(cypher, {'sid': subject_id, 'oid': object_id})
        return jsonify({
            'code': 200,
            'message': f'成功添加关系: ({subject_type}:{subject_id}) -[{relation_type}]-> ({object_type}:{object_id})'
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.7 批量添加关系 ----------
@admin_bp.route('/guqin/kg-builder/relation/batch', methods=['POST'])
@admin_required
def kg_batch_add_relations():
    data = request.get_json()
    relations = data.get('relations', [])
    
    if not relations or not isinstance(relations, list):
        return jsonify({'code': 400, 'message': '请传入relations数组'}), 400
    
    success_count = 0
    failed_count = 0
    errors = []
    
    for rel in relations:
        try:
            subject_type = rel.get('subject_type')
            subject_id = rel.get('subject_id')
            relation_type = rel.get('relation_type')
            object_type = rel.get('object_type')
            object_id = rel.get('object_id')
            
            if not all([subject_type, subject_id, relation_type, object_type, object_id]):
                failed_count += 1
                errors.append({'relation': rel, 'error': '缺少必填字段'})
                continue
            
            cypher = """
                MATCH (a:`{stype}` {{编号: $sid}})
                MATCH (b:`{otype}` {{编号: $oid}})
                MERGE (a)-[r:{rtype}]->(b)
                RETURN type(r) AS relation
            """.format(
                stype=subject_type,
                rtype=relation_type,
                otype=object_type
            )
            run_cypher(cypher, {'sid': subject_id, 'oid': object_id})
            success_count += 1
            
        except Exception as e:
            failed_count += 1
            errors.append({'relation': rel, 'error': str(e)})
    
    return jsonify({
        'code': 200,
        'data': {
            'success_count': success_count,
            'failed_count': failed_count,
            'errors': errors
        }
    })
# ---------- 4.8 删除实体（及其所有关系） ----------
@admin_bp.route('/guqin/kg-builder/entity', methods=['DELETE'])
@admin_required
def kg_delete_entity():
    """
    删除实体及其所有关联关系
    请求体:
    {
        "entity_type": "古琴琴家",
        "entity_id": "1"
    }
    """
    data = request.get_json()
    entity_type = data.get('entity_type')
    entity_id = data.get('entity_id')
    
    if not entity_type or not entity_id:
        return jsonify({'code': 400, 'message': '缺少实体类型或实体ID'}), 400
    
    # 检查实体是否存在
    check_query = """
        MATCH (n:`{type}` {{编号: $id}})
        RETURN COUNT(n) AS count
    """.format(type=entity_type)
    result = run_cypher(check_query, {'id': entity_id})
    if not result or result[0]['count'] == 0:
        return jsonify({'code': 404, 'message': f'实体不存在: {entity_type} {entity_id}'}), 404
    
    # 先获取实体名称（用于返回消息）
    name_query = """
        MATCH (n:`{type}` {{编号: $id}})
        RETURN n.主名称 AS name
    """.format(type=entity_type)
    name_result = run_cypher(name_query, {'id': entity_id})
    entity_name = name_result[0]['name'] if name_result else entity_id
    
    # 删除实体及其所有关系
    delete_query = """
        MATCH (n:`{type}` {{编号: $id}})
        DETACH DELETE n
    """.format(type=entity_type)
    
    try:
        run_cypher(delete_query, {'id': entity_id})
        return jsonify({
            'code': 200,
            'message': f'✅ 已删除 {entity_type}: {entity_name}'
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500


# ---------- 4.9 删除关系 ----------
@admin_bp.route('/guqin/kg-builder/relation', methods=['DELETE'])
@admin_required
def kg_delete_relation():
    """
    删除指定关系
    请求体:
    {
        "subject_type": "古琴琴家",
        "subject_id": "1",
        "relation_type": "创作",
        "object_type": "古琴音乐作品",
        "object_id": "3"
    }
    """
    data = request.get_json()
    
    subject_type = data.get('subject_type')
    subject_id = data.get('subject_id')
    relation_type = data.get('relation_type')
    object_type = data.get('object_type')
    object_id = data.get('object_id')
    
    if not all([subject_type, subject_id, relation_type, object_type, object_id]):
        return jsonify({'code': 400, 'message': '缺少必填字段'}), 400
    
    # 检查关系是否存在
    check_query = """
        MATCH (a:`{stype}` {{编号: $sid}})-[r:{rtype}]->(b:`{otype}` {{编号: $oid}})
        RETURN COUNT(r) AS count
    """.format(
        stype=subject_type,
        rtype=relation_type,
        otype=object_type
    )
    result = run_cypher(check_query, {'sid': subject_id, 'oid': object_id})
    if not result or result[0]['count'] == 0:
        return jsonify({'code': 404, 'message': '关系不存在'}), 404
    
    # 获取主体和客体名称（用于返回消息）
    name_query = """
        MATCH (a:`{stype}` {{编号: $sid}})
        MATCH (b:`{otype}` {{编号: $oid}})
        RETURN a.主名称 AS subject_name, b.主名称 AS object_name
    """.format(stype=subject_type, otype=object_type)
    name_result = run_cypher(name_query, {'sid': subject_id, 'oid': object_id})
    
    subject_name = name_result[0]['subject_name'] if name_result else subject_id
    object_name = name_result[0]['object_name'] if name_result else object_id
    
    # 删除关系
    delete_query = """
        MATCH (a:`{stype}` {{编号: $sid}})-[r:{rtype}]->(b:`{otype}` {{编号: $oid}})
        DELETE r
    """.format(
        stype=subject_type,
        rtype=relation_type,
        otype=object_type
    )
    
    try:
        run_cypher(delete_query, {'sid': subject_id, 'oid': object_id})
        return jsonify({
            'code': 200,
            'message': f'✅ 已删除关系: ({subject_name}) -[{relation_type}]-> ({object_name})'
        })
    except Exception as e:
        return jsonify({'code': 500, 'message': str(e)}), 500