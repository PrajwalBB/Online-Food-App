@echo off
echo Starting Fooddyyy Microservices...
echo.
echo Terminal 1 should be: Order Service (backend\order)
echo Terminal 2: Restaurant Service (backend\restaurant) 
echo Terminal 3: Cart Service (backend\cart)
echo Terminal 4: Gateway (backend\gateway) 
echo.
echo Copy these commands to 4 new CMD windows:
echo.
cd /d "c:\Users\SYS055\Desktop\fooddyyy\backend\order" ^&^& pip install -r requirements.txt ^&^& python main_fixed.py
echo cd /d "c:\Users\SYS055\Desktop\fooddyyy\backend\restaurant" ^&^& pip install -r requirements.txt ^&^& python main.py
echo cd /d "c:\Users\SYS055\Desktop\fooddyyy\backend\cart" ^&^& pip install -r requirements.txt ^&^& python main.py
echo cd /d "c:\Users\SYS055\Desktop\fooddyyy\backend\gateway" ^&^& pip install -r requirements.txt ^&^& python main.py
echo.
echo Open http://127.0.0.1:8001/ after all 4 show "Uvicorn running"
pause
