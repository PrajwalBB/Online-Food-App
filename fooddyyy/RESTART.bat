@echo off
title Fooddyyy Restart
echo Killing existing services...
taskkill /F /IM python.exe 2>nul
taskkill /F /IM node.exe 2>nul
timeout /t 2 /nobreak >nul

set BASE=C:\Users\SYS055\Desktop\fooddyyyy\fooddyyy

echo Starting Restaurant (8002)...
start "Restaurant :8002" cmd /k "cd /d %BASE%\backend\restaurant && python main.py"
timeout /t 2 /nobreak >nul

echo Starting Cart (8003)...
start "Cart :8003" cmd /k "cd /d %BASE%\backend\cart && python main.py"
timeout /t 2 /nobreak >nul

echo Starting Order (8004)...
start "Order :8004" cmd /k "cd /d %BASE%\backend\order && python main_fixed.py"
timeout /t 2 /nobreak >nul

echo Starting Profile (8005)...
start "Profile :8005" cmd /k "cd /d %BASE%\backend\profile && python main.py"
timeout /t 2 /nobreak >nul

echo Starting Gateway (8001)...
start "Gateway :8001" cmd /k "cd /d %BASE%\backend\gateway && python gateway-fixed.py"
timeout /t 5 /nobreak >nul

echo Starting Customer Frontend (5173)...
start "Frontend :5173" cmd /k "cd /d %BASE%\frontend\fooddyyy-react && npm run dev"
timeout /t 2 /nobreak >nul

echo Starting Restaurant Dashboard (5174)...
start "Dashboard :5174" cmd /k "cd /d %BASE%\frontend\restaurant-dashboard && npm run dev"
timeout /t 5 /nobreak >nul

echo.
echo All services restarted!
echo Customer:   http://localhost:5173/
echo Restaurant: http://localhost:5174/
start http://localhost:5173/
