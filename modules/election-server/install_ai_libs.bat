@echo off
rem Cai cac thu vien AI cho may chu (khong huan luyen). Chi can chay mot lan.
set PY="%~dp0.venv\Scripts\python.exe"
if not exist %PY% goto nopy

echo === Buoc 1: thu vien nhe: pyyaml, joblib, scikit-learn ===
%PY% -m pip install pyyaml joblib scikit-learn
if errorlevel 1 goto fail1

echo === Buoc 2: torch ban CPU, kha nang nang, mat vai phut ===
%PY% -m pip install torch --index-url https://download.pytorch.org/whl/cpu
if errorlevel 1 (
  echo Khong cai duoc tu kho CPU, thu kho mac dinh...
  %PY% -m pip install torch
)
if errorlevel 1 goto fail2

echo.
echo === Kiem tra: moi dong phai la OK ===
%PY% -c "import importlib.util as u; [print(m, 'OK' if u.find_spec(m) else 'THIEU') for m in ('yaml','joblib','sklearn','torch')]"
echo.
echo Xong. Chay lai diagnose_scan.py de kiem tra mo hinh, roi khoi dong lai may chu.
pause
exit /b 0

:nopy
echo LOI: khong thay .venv trong thu muc election-server.
pause
exit /b 1

:fail1
echo THAT BAI o buoc 1. Chup man hinh loi ben tren de kiem tra.
pause
exit /b 1

:fail2
echo THAT BAI o buoc 2 khi cai torch. Chup man hinh loi ben tren. Co the can Python 3.12 cho venv nay.
pause
exit /b 1
