@echo off
title Fooddyyy Launcher
echo ========================================
echo   FOODDYYY - Starting All Services
echo ========================================
echo.

set BASE=C:\Users\SYS055\Desktop\fooddyyyy\fooddyyy
set PGBIN=C:\Users\SYS055\Downloads\postgresql-18.3-3-windows-x64-binaries\pgsql\bin
set PGDATA=C:\Users\SYS055\Downloads\postgresql-18.3-3-windows-x64-binaries\pgsql\data

echo [0] Starting PostgreSQL...
start "PostgreSQL" cmd /k "cd /d "%PGBIN%" && pg_ctl.exe start -D "%PGDATA%""
timeout /t 3 /nobreak >nul

echo [1] Starting Restaurant Service (port 8002)...
start "Restaurant :8002" cmd /k "cd /d "%BASE%\backend\restaurant" && pip install -r requirements.txt -q && python main.py"

echo [2] Starting Cart Service (port 8003)...
start "Cart :8003" cmd /k "cd /d "%BASE%\backend\cart" && pip install -r requirements.txt -q && python main.py"

echo [3] Starting Order Service (port 8004)...
start "Order :8004" cmd /k "cd /d "%BASE%\backend\order" && pip install -r requirements.txt -q && python main_fixed.py"

echo [4] Starting Profile Service (port 8005)...
start "Profile :8005" cmd /k "cd /d "%BASE%\backend\profile" && pip install -r requirements.txt -q && python main.py"

echo [5] Starting API Gateway (port 8001)...
start "Gateway :8001" cmd /k "cd /d "%BASE%\backend\gateway" && pip install -r requirements.txt -q && python gateway-fixed.py"

echo.
echo Waiting 5 seconds for backends to start...
timeout /t 5 /nobreak >nul

echo [6] Starting Customer Frontend (port 5173)...
start "Frontend :5173" cmd /k "cd /d "%BASE%\frontend\fooddyyy-react" && npm install && npm run dev"

echo [7] Starting Restaurant Dashboard (port 5174)...
start "Dashboard :5174" cmd /k "cd /d "%BASE%\frontend\restaurant-dashboard" && npm install && npm run dev"

echo.
echo ========================================
echo   All services launched!
echo   Customer:     http://localhost:5173/
echo   Restaurant:   http://localhost:5174/
echo ========================================
pause
