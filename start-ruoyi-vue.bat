@echo off
chcp 65001 >nul
title RuoYi-Vue 启动
echo ================================
echo   启动 RuoYi-Vue 管理后台
echo ================================
echo.

echo [1/2] 启动 Redis...
start "Redis" cmd /k "C:\guqin\Redis\redis-server.exe"
timeout /t 3 /nobreak >nul

echo [2/2] 启动 RuoYi-Vue 后端...
cd /d C:\guqin\guqin-platform-main\RuoYi-Vue
start "RuoYi-Vue-后端" cmd /k "mvn --pl ruoyi-admin spring-boot:run"

echo.
echo ================================
echo   RuoYi-Vue 启动完成！
echo   访问地址: http://localhost:8080
echo   账号: admin / 密码: admin123
echo   注意: 后端窗口请勿关闭！
echo ================================
echo.
pause