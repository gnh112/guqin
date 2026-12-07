from flask import Blueprint, request, jsonify, current_app
from app.models import User
from app import db
from app.utils.redis_utils import get_redis_client
import random
import string
from datetime import timedelta
from flask_mail import Message
from app import mail
from flask_cors import cross_origin

password_reset_bp = Blueprint('password_reset', __name__)

def generate_verification_code():
    """生成6位数字验证码"""
    return ''.join(random.choices(string.digits, k=6))

@password_reset_bp.route('/check-email', methods=['POST', 'OPTIONS'])
def check_email():
    """检查邮箱是否已注册"""
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    email = data.get('email')
    
    if not email:
        return jsonify({
            'status': 400,
            'message': '请提供邮箱地址'
        }), 400
    
    user = User.query.filter_by(email=email).first()
    
    return jsonify({
        'status': 200,
        'exists': user is not None
    })

@password_reset_bp.route('/send-verification', methods=['POST', 'OPTIONS'])
def send_verification():
    """发送验证码"""
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    email = data.get('email')
    
    if not email:
        return jsonify({
            'status': 400,
            'message': '请提供邮箱地址'
        }), 400
    
    # 检查邮箱是否存在
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({
            'status': 404,
            'message': '该邮箱未注册'
        }), 404
    
    # 检查是否在冷却期
    redis_client = get_redis_client()
    cooldown_key = f"verification_cooldown:{email}"
    if redis_client.exists(cooldown_key):
        return jsonify({
            'status': 429,
            'message': '请等待60秒后再次发送'
        }), 429
    
    # 生成验证码
    verification_code = generate_verification_code()
    
    try:
        # 发送邮件
        msg = Message(
            '重置密码验证码',
            sender=current_app.config['MAIL_DEFAULT_SENDER'],
            recipients=[email]
        )
        msg.body = f'账户{user.username}您好，您正在申请重置古琴探索系统的密码，您的验证码是：{verification_code}，有效期为5分钟。'
        mail.send(msg)
        
        # 存储验证码到Redis，设置5分钟过期
        verification_key = f"verification_code:{email}"
        redis_client.setex(verification_key, 300, verification_code)
        
        # 设置冷却期（60秒）
        redis_client.setex(cooldown_key, 60, '1')
        
        return jsonify({
            'status': 200,
            'message': '验证码已发送'
        })
    except Exception as e:
        print(f"发送验证码出错: {str(e)}")
        return jsonify({
            'status': 500,
            'message': '发送验证码失败'
        }), 500

@password_reset_bp.route('/reset-password', methods=['POST', 'OPTIONS'])
def reset_password():
    """重置密码"""
    if request.method == 'OPTIONS':
        return '', 200
        
    data = request.get_json()
    email = data.get('email')
    verification_code = data.get('verificationCode')
    new_password = data.get('newPassword')
    
    if not all([email, verification_code, new_password]):
        return jsonify({
            'status': 400,
            'message': '请提供完整的信息'
        }), 400
    
    # 验证验证码
    redis_client = get_redis_client()
    verification_key = f"verification_code:{email}"
    stored_code = redis_client.get(verification_key)
    
    if not stored_code:
        return jsonify({
            'status': 400,
            'message': '验证码已过期'
        }), 400
    
    # 确保stored_code是字符串类型
    if isinstance(stored_code, bytes):
        stored_code = stored_code.decode()
    
    if stored_code != verification_code:
        return jsonify({
            'status': 400,
            'message': '验证码错误'
        }), 400
    
    # 更新密码
    user = User.query.filter_by(email=email).first()
    if not user:
        return jsonify({
            'status': 404,
            'message': '用户不存在'
        }), 404
    
    try:
        user.set_password(new_password)
        db.session.commit()
        
        # 删除验证码
        redis_client.delete(verification_key)
        
        return jsonify({
            'status': 200,
            'message': '密码重置成功'
        })
    except Exception as e:
        db.session.rollback()
        print(f"重置密码出错: {str(e)}")
        return jsonify({
            'status': 500,
            'message': '重置密码失败'
        }), 500 