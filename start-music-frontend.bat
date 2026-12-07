@echo off
chcp 65001 >nul
title 音乐前台 + 减字谱识别服务 + 知识图谱后端
echo ================================
echo   启动音乐前台 + 减字谱识别服务 + 知识图谱后端
echo ================================
echo.

echo [1/4] 启动减字谱识别服务 (端口:5002)...
start "减字谱识别服务" cmd /k "cd /d C:\guqin\guqin-platform-main\modules\End && python service.py"
timeout /t 3 /nobreak >nul

echo [2/4] 启动知识图谱后端 (GQ_sys, 端口:5000)...
start "知识图谱后端" cmd /k "cd /d C:\guqin\guqin-platform-main\modules\GuQin_KG-master\GQ_sys && python run.py"
timeout /t 3 /nobreak >nul

echo [3/4] 安装依赖（首次运行）...
cd /d C:\guqin\guqin-platform-main\musicFront-end
if not exist node_modules (
    echo 正在安装依赖...
    call npm install
)

echo [4/4] 启动音乐前台...
start "音乐前台" cmd /k "npm run dev"

echo.
echo ================================
echo   启动完成！
echo   识别服务: http://localhost:5002
echo   知识图谱后端: http://127.0.0.1:5000
echo   音乐前台: http://localhost:5174
echo ================================
echo.
pause