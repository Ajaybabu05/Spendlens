@echo off
echo.
echo Starting SpendLens...
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
    echo Virtual environment created
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt --quiet

REM Initialize database
echo Initializing database...
python -c "from app import init_db; init_db()"

echo.
echo Setup complete!
echo.
echo Starting SpendLens on http://localhost:5000
echo Press Ctrl+C to stop the server
echo.

REM Run the application
python app.py

pause