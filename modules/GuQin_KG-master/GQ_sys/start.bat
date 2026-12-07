@echo off
chcp 65001 >nul
echo ================================
echo   正在启动古琴知识图谱系统...
echo ================================
echo.

echo [1/3] 启动后端服务...
cd /d C:\guqin\GuQin_KG-master\GQ_sys
call venv\Scripts\activate
start "后端服务" cmd /k "python run.py"

echo [2/3] 启动前端服务...
cd /d C:\guqin\GuQin_KG-master\GQ_sys\frontend
start "前端服务" cmd /k "npm run dev"

echo [3/3] 等待服务启动...
timeout /t 5 /nobreak >nul

echo.
echo ================================
echo   启动完成！
echo   前端地址: http://localhost:5173
echo   后端地址: http://localhost:5000
echo ================================
echo.
echo 按任意键关闭此窗口...
pause >nul