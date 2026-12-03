@echo off
setlocal
if not exist .venv\Scripts\python.exe (
  echo .venv\Scripts\python.exe not found. Create the virtual environment and install requirements first.
  exit /b 1
)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name PhotoBatchRenamer --paths src --additional-hooks-dir packaging\hooks app.py
endlocal
