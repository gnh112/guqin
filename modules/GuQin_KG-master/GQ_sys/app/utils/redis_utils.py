import json
from redis import Redis
from flask import current_app

def get_redis_client():
    """获取Redis客户端实例"""
    return Redis(
        host=current_app.config['REDIS_HOST'],
        port=current_app.config['REDIS_PORT'],
        decode_responses=True  # 自动将字节解码为字符串
    )

def store_user_session(user_id, user_data):
    """存储用户会话数据到Redis"""
    redis_client = get_redis_client()
    # 将timedelta转换为秒数的整数
    expiry = int(current_app.config['JWT_ACCESS_TOKEN_EXPIRES'].total_seconds())
    redis_client.setex(
        f"user_session:{user_id}",
        expiry,
        json.dumps(user_data)
    )

def get_user_session(user_id):
    """从Redis获取用户会话数据"""
    redis_client = get_redis_client()
    data = redis_client.get(f"user_session:{user_id}")
    return json.loads(data) if data else None

def remove_user_session(user_id):
    """删除用户会话数据"""
    redis_client = get_redis_client()
    redis_client.delete(f"user_session:{user_id}") 