from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity
)
from app.models import User
from app import db
from app.utils.redis_utils import store_user_session, remove_user_session
from datetime import timedelta

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST', 'OPTIONS'])
def login():
    """用户登录"""
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    print(f"Login attempt with data: {data}")
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({
            'status': 400,
            'message': '请提供用户名和密码'
        }), 400

    user = User.query.filter_by(username=data['username']).first()
    print(f"Found user: {user.username if user else None}")
    
    if user and user.check_password(data['password']):
        user.update_last_login()
        
        access_token = create_access_token(
            identity=user.id,
            additional_claims={'role': user.role},
            expires_delta=timedelta(days=1)
        )
        refresh_token = create_refresh_token(identity=user.id)
        
        # 存储用户会话数据到Redis
        user_data = user.to_dict()
        store_user_session(user.id, user_data)
        
        return jsonify({
            'status': 200,
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user_data
        })
    
    return jsonify({
        'status': 400,
        'message': '用户名或密码错误'
    }), 400

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    access_token = create_access_token(identity=current_user_id)
    return jsonify({
        'status': 200,
        'token': access_token
    })

@auth_bp.route('/register', methods=['POST', 'OPTIONS'])
def register():
    """用户注册"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json()
        
        # 验证必要字段
        required_fields = ['username', 'nickname', 'password', 'email']
        if not all(field in data for field in required_fields):
            return jsonify({
                'status': 400,
                'message': '请提供所有必要信息'
            }), 400
        
        # 检查用户名是否已存在
        if User.query.filter_by(username=data['username']).first():
            return jsonify({
                'status': 400,
                'message': '账户已存在'
            }), 400
            
        # 检查邮箱是否已存在
        if User.query.filter_by(email=data['email']).first():
            return jsonify({
                'status': 400,
                'message': '邮箱已被注册'
            }), 400
        
        # 创建新用户
        new_user = User(
            username=data['username'],
            nickname=data['nickname'],
            email=data['email'],
            role=data.get('role', 'user')  # 默认为普通用户
        )
        new_user.set_password(data['password'])
        
        db.session.add(new_user)
        db.session.commit()
        
        # 创建访问令牌
        access_token = create_access_token(
            identity=new_user.id,
            additional_claims={'role': new_user.role},
            expires_delta=timedelta(days=1)
        )
        
        return jsonify({
            'status': 201,
            'message': '注册成功',
            'access_token': access_token,
            'user': {
                'id': new_user.id,
                'username': new_user.username,
                'nickname': new_user.nickname,
                'email': new_user.email,
                'role': new_user.role
            }
        }), 201
            
    except Exception as e:
        db.session.rollback()
        print(f"注册出错: {str(e)}")
        return jsonify({
            'status': 500,
            'message': f'注册失败: {str(e)}'
        }), 500

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    current_user_id = get_jwt_identity()
    # 从Redis中删除用户会话
    remove_user_session(current_user_id)
    
    return jsonify({
        'status': 200,
        'message': '登出成功'
    })

@auth_bp.route('/check-auth', methods=['GET', 'OPTIONS'])
@jwt_required()
def check_auth():
    """检查用户认证状态"""
    if request.method == 'OPTIONS':
        return '', 200
        
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'status': 200,
        'user': {
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'role': user.role
        }
    })

