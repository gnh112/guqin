import os
from datetime import timedelta
from neo4j import GraphDatabase


class Config:
    # 密钥设置
    SECRET_KEY = os.environ.get('SECRET_KEY', '123456')

    # MySQL配置
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URI', 'mysql+pymysql://root:123456@localhost/ry-vue')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Neo4j 配置
    NEO4J_URI = os.environ.get('NEO4J_URI', 'bolt://localhost:7687')
    NEO4J_USER = os.environ.get('NEO4J_USER', 'neo4j')
    NEO4J_PASSWORD = os.environ.get('NEO4J_PASSWORD', '12345678')

    # Redis 配置
    REDIS_HOST = os.environ.get('REDIS_HOST', 'localhost')
    REDIS_PORT = int(os.environ.get('REDIS_PORT', 6379))

    # JWT 配置
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'change-this-token-secret-in-production')
    JWT_ALGORITHM = 'HS512'
    JWT_DECODE_ALGORITHMS = ['HS256', 'HS512']  # 支持两种算法
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=30)

    # CORS 配置
    CORS_ORIGINS = ['http://localhost:5173']

    # 邮件服务器配置（已关闭）
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.qq.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', 'fake@qq.com')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', 'fake123456')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER', 'fake@qq.com')


# 初始化 Neo4j 驱动
neo4j_driver = GraphDatabase.driver(
    Config.NEO4J_URI,
    auth=(Config.NEO4J_USER, Config.NEO4J_PASSWORD)
)