@echo off
REM Launches the Site Configuration Tool (V6) as a browser app.
cd /d "%~dp0"
if not exist ".venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv .venv
)
call ".venv\Scripts\activate.bat"
pip install -r requirements.txt
python -m streamlit run app_V6nonssh.py --server.address 0.0.0.0 --server.port 8501 --server.headless true
