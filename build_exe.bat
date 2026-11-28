@echo off
chcp 65001 >nul
title Dong Goi PC Tech Tool Pro thanh file EXE
echo ============================================================
echo   DONG GOI PC TECH TOOL PRO THANH FILE .EXE DOC LAP
echo ============================================================
echo.

where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [LOI] Khong tim thay Python tren may tinh!
    echo Vui long tai va cai dat Python 3.10+ tai https://www.python.org/
    echo (Nho tick chon "Add Python to PATH" khi cai dat).
    pause
    exit /b 1
)

echo [1/3] Dang cai dat cac thu vien can thiet...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [LOI] Cai dat thu vien that bai!
    pause
    exit /b 1
)

echo.
echo [2/3] Dang bien dich thanh file PC_Tech_Tool_Pro.exe (co tu dong xin quyen Admin)...
python -m PyInstaller --noconfirm --onefile --windowed --uac-admin ^
    --name "PC_Tech_Tool_Pro" ^
    --collect-all customtkinter ^
    pc_tech_tool_pro.py

if %errorlevel% neq 0 (
    echo [LOI] Bien dich PyInstaller that bai!
    pause
    exit /b 1
)

echo.
echo [3/3] HOAN TAT!
echo File .exe cua ban nam trong thu muc: dist\PC_Tech_Tool_Pro.exe
echo.
explorer dist
pause
