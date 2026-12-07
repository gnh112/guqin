# modules/End/service.py
import sys
from pathlib import Path

# 添加 backend 目录到路径
backend_path = Path(__file__).parent / 'backend'
sys.path.insert(0, str(backend_path))

# 直接导入 app.py 的所有内容
from app import app as recognizer_app

# 直接使用 app.py 的 app 实例
app = recognizer_app

if __name__ == '__main__':
    print("=" * 50)
    print("减字谱识别服务 (复用 app.py)")
    print("端口: 5002")
    print("=" * 50)
    app.run(host='0.0.0.0', port=5002, debug=False)