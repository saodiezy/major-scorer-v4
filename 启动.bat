@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo   ╔══════════════════════════════════════════╗
echo   ║  🎓 高校专业综合评分系统 v5.2         ║
echo   ║  124个专业 × 6维度 × 8套权重预设      ║
echo   ║  20年趋势+多专业对比+智能向导          ║
echo   ╚══════════════════════════════════════════╝
echo.
echo   启动服务器...
echo.
python server.py
echo.
pause
