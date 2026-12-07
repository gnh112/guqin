from flask import Flask, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from flask_mail import Mail

db = SQLAlchemy()
jwt = JWTManager()
mail = Mail()

def create_app():
    app = Flask(__name__)
    app.config.from_object('app.config.Config')

    CORS(app, 
        resources={r"/api/*": {"origins": ["http://localhost:3000","http://localhost:5173"]}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", "Accept"],
        methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        max_age=3600
    )
    
    db.init_app(app)
    jwt.init_app(app)
    mail.init_app(app)

    # ===== JWT 错误处理 =====
    @jwt.unauthorized_loader
    def unauthorized_callback(callback):
        print("=== JWT 错误: 缺少 token ===")
        return jsonify({'code': 401, 'message': '缺少令牌'}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        print(f"=== JWT 错误: 无效 token (原因: {reason}) ===")
        return jsonify({'code': 401, 'message': f'无效令牌: {reason}'}), 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        print("=== JWT 错误: token 已过期 ===")
        return jsonify({'code': 401, 'message': '令牌已过期'}), 401

    # 注册蓝图
    from app.routes.auth import auth_bp
    from app.routes.user import user_bp
    from app.routes.admin import admin_bp
    from app.routes.knowledge_graph import knowledge_graph_bp, init_scheduler
    from app.routes.password_reset import password_reset_bp

    app.register_blueprint(auth_bp, url_prefix='/api')
    app.register_blueprint(user_bp, url_prefix='/api/user')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(knowledge_graph_bp, url_prefix='/api/knowledge-graph')
    app.register_blueprint(password_reset_bp, url_prefix='/api')

    init_scheduler(app)

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500

    return app