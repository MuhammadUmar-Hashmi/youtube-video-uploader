@echo off
cd /d "%~dp0"
python -m pip install --target .bootstrap uv || exit /b 1
.bootstrap\bin\uv.exe venv --allow-existing --python 3.11 .venv || exit /b 1
.bootstrap\bin\uv.exe pip install --python .venv\Scripts\python.exe -r requirements.txt || exit /b 1
.venv\Scripts\python.exe prepare.py || exit /b 1
