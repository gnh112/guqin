@echo off
chcp 65001 >nul
title RuoYi-Vue3 启动
echo ================================
echo   启动 RuoYi-Vue3（管理后台-新版）+ GQ_sys 后端
echo ================================
echo.

echo [1/3] 安装依赖（首次）...
cd /d C:\guqin\guqin-platform-main\RuoYi-Vue3
if not exist node_modules (
    echo 正在安装依赖...
    call npm install
)

echo [2/3] 启动前端...
start "RuoYi-Vue3-前端" cmd /k "npm run dev"

echo [3/3] 启动 GQ_sys 后端...
cd /d C:\guqin\guqin-platform-main\modules\GuQin_KG-master\GQ_sys
start "GQ_sys-后端" cmd /k "python run.py"

echo.
echo ================================
echo   启动完成！
echo   管理后台: http://localhost:5173
echo   GQ_sys 后端: http://127.0.0.1:5000
echo   默认账号: admin / admin123
echo ================================
echo.
pause