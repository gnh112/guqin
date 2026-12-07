@echo off
chcp 65001 >nul
title 启动所有项目
echo ================================
echo   正在启动所有项目...
echo ================================
echo.

echo [1/7] 启动 Redis...
start "Redis" cmd /k "C:\guqin\Redis\redis-server.exe"
timeout /t 3 /nobreak >nul

echo [2/7] 启动 RuoYi-Vue 后端...
cd /d C:\guqin\guqin-platform-main\RuoYi-Vue
start "RuoYi-Vue-后端" cmd /k "mvn --pl ruoyi-admin spring-boot:run"
timeout /t 8 /nobreak >nul

echo [3/7] 启动 减字谱识别服务...
start "减字谱识别服务" cmd /k "cd /d C:\guqin\guqin-platform-main\modules\End && py -3.11 service.py"
timeout /t 3 /nobreak >nul

echo [4/7] 启动 知识图谱后端 (GQ_sys)...
start "知识图谱后端" cmd /k "cd /d C:\guqin\guqin-platform-main\modules\GuQin_KG-master\GQ_sys && py -3.11 run.py"
timeout /t 3 /nobreak >nul

echo [5/7] 启动 RuoYi-Vue3 前端...
cd /d C:\guqin\guqin-platform-main\RuoYi-Vue3
if not exist node_modules (
    echo 首次运行，正在安装依赖...
    call npm install
)
start "RuoYi-Vue3-前端" cmd /k "npm run dev"
timeout /t 3 /nobreak >nul

echo [6/7] 启动音乐前台...
cd /d C:\guqin\guqin-platform-main\musicFront-end
if not exist node_modules (
    echo 首次运行，正在安装依赖...
    call npm install
)
start "音乐前台" cmd /k "npm run dev"

echo.
echo ================================
echo   所有项目启动完成！
echo ================================
echo   RuoYi-Vue 后端:       http://localhost:8080
echo   RuoYi-Vue3 管理后台:  http://localhost:5173
echo   音乐前台:             http://localhost:5174
echo   减字谱识别服务:        http://localhost:5002
echo   知识图谱后端:          http://127.0.0.1:5000
echo   账号: admin / 密码: admin123
echo ================================
echo.
echo 按任意键关闭此窗口...
pause >nul