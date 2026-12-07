from flask import Blueprint, render_template, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models import User
from app import db

user_bp = Blueprint('user', __name__)

@user_bp.route('/dashboard')
def dashboard():
    return render_template('dashboard_user.html')  # 普通用户首页模板

@user_bp.route('/guest_dashboard')
def dashboard_guest():
    return render_template('dashboard_guest.html')  # 游客首页模板

@user_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_profile():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    return jsonify({
        'status': 200,
        'user': user.to_dict() # 使用to_dict()获取完整用户信息
    })

@user_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    current_user_id = get_jwt_identity()
    user = User.query.get(current_user_id)
    
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    data = request.get_json()
    
    if 'email' in data:
        # 检查邮箱是否已被其他用户使用
        existing_user = User.query.filter_by(email=data['email']).first()
        if existing_user and existing_user.id != current_user_id:
            return jsonify({
                'status': 400,
                'message': '邮箱已被使用'
            }), 400
        user.email = data['email']
    if data['newPassword'] or data['checkPassword']:
        if not data['password']:
            return jsonify({
                'status': 400,
                'message': '请输入当前密码'
            }), 400
        if data['newPassword'] != data['checkPassword']:
            return jsonify({
                'status': 400,
                'message': '两次输入的密码不一致'
            }), 400
        if not user.check_password(data['password']):
            return jsonify({
                'status': 400,
                'message': '当前密码不正确'
            }), 400
        user.set_password(data['newPassword'])
    if data['nickname']:
        user.nickname = data['nickname']
    # 更新偏好设置
    preferences = data.get('preferences', {})
    if preferences:
        if 'yueqi' in preferences:
            user.like_yueqi = preferences['yueqi']
        if 'qinpu' in preferences:
            user.like_qinpu = preferences['qinpu']
        if 'jifa' in preferences:
            user.like_jifa = preferences['jifa']
        if 'zuopin' in preferences:
            user.like_zuopin = preferences['zuopin']
        if 'heji' in preferences:
            user.like_heji = preferences['heji']
        if 'jizai' in preferences:
            user.like_jizai = preferences['jizai']
        if 'qinjia' in preferences:
            user.like_qinjia = preferences['qinjia']
        if 'renwu' in preferences:
            user.like_renwu = preferences['renwu']
        if 'tuanti' in preferences:
            user.like_tuanti = preferences['tuanti']
        if 'faxingwu' in preferences:
            user.like_faxingwu = preferences['faxingwu']
    
    db.session.commit()
    
    return jsonify({
        'status': 200,
        'message': '更新成功',
        'user': user.to_dict() # 使用to_dict()返回更新后的用户信息
    })
