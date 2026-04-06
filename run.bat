@echo off
echo ----------------------------------------
start "CALAS Backend" cmd /k ".\calas-env\Scripts\activate && uvicorn api_server:app --host 127.0.0.1 --port 8000 --reload"

echo ----------------------------------------
echo 
start "CALAS Frontend" cmd /k ".\calas-env\Scripts\activate && python -m streamlit run app.py --server.port 8507 --server.address 127.0.0.1"

echo.
echo - Backend API will be available at: http://127.0.0.1:8000
echo - Frontend Dashboard will open at: http://127.0.0.1:8507
echo.
pause >nul
