from app import db
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import datetime

# 尝试导入 BCrypt（若依使用 BCrypt）
try:
    from flask_bcrypt import Bcrypt
    bcrypt = Bcrypt()
except ImportError:
    bcrypt = None


class User(db.Model):
    __tablename__ = 'sys_user'

    user_id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(64), unique=True, nullable=False)
    nick_name = db.Column(db.String(64), nullable=False)
    password = db.Column(db.String(512), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    del_flag = db.Column(db.String(1), default='0')
    
    # ===== 修改这里：字段名改成若依实际的名称 =====
    create_time = db.Column(db.DateTime, default=datetime.utcnow)   # 原来是 created_at
    update_time = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)  # 原来是 updated_at

    @property
    def id(self):
        return self.user_id

    @property
    def username(self):
        return self.user_name

    @property
    def nickname(self):
        return self.nick_name

    @property
    def is_admin(self):
        try:
            sql = """
                SELECT r.role_key 
                FROM sys_user_role ur
                JOIN sys_role r ON ur.role_id = r.role_id
                WHERE ur.user_id = %s AND r.role_key = 'admin'
            """
            result = db.session.execute(sql, [self.user_id])
            return result.first() is not None
        except Exception as e:
            print(f"查询管理员角色失败: {e}")
            return self.user_name == 'admin'

    def set_password(self, password):
        if bcrypt:
            self.password = bcrypt.generate_password_hash(password).decode('utf-8')
        else:
            self.password = generate_password_hash(password, method='pbkdf2:sha256')

    def check_password(self, password):
        if not self.password:
            return False
        if bcrypt:
            return bcrypt.check_password_hash(self.password, password)
        return check_password_hash(self.password, password)

    def to_dict(self):
        return {
            'id': self.user_id,
            'username': self.user_name,
            'nickname': self.nick_name,
            'email': self.email,
            'role': 'admin' if self.is_admin else 'user',
            'isAdmin': self.is_admin,
            'created_at': self.create_time.isoformat() if self.create_time else None,
            'updated_at': self.update_time.isoformat() if self.update_time else None,
        }