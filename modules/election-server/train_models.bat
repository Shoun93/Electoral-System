@echo off
rem Cai thu vien AI va huan luyen mo hinh cho may chu: CNN theo o + C4.5 lai + nguong tau. Co the mat lau tren CPU.
set PY="%~dp0.venv\Scripts\python.exe"
if not exist %PY% (
  echo LOI: khong thay .venv trong thu muc election-server. Hay tao venv truoc.
  pause
  exit /b 1
)
pushd "%~dp0..\ballot-validation-ai"
if errorlevel 1 (
  echo LOI: khong thay thu muc modules\ballot-validation-ai canh election-server.
  pause
  exit /b 1
)
if not exist "src\train_cnn.py" (
  echo LOI: khong thay src\train_cnn.py. Thu muc ballot-validation-ai khong day du.
  popd
  pause
  exit /b 1
)
echo === Buoc 1: cai thu vien AI, torch kha nang nang va mat vai phut ===
%PY% -m pip install -r requirements.txt
if errorlevel 1 (
  echo THAT BAI khi cai thu vien AI. Chup man hinh loi ben tren de kiem tra. Neu loi o torch, thu Python 3.12.
  popd
  pause
  exit /b 1
)
copy /Y "%~dp0train_server_models.py" "train_server_models.py" >nul
echo === Buoc 2: huan luyen mo hinh, co the mat rat lau ===
%PY% train_server_models.py
if errorlevel 1 (
  echo THAT BAI khi huan luyen. Chup man hinh loi ben tren de kiem tra.
) else (
  echo THANH CONG. Mo hinh nam trong ballot-validation-ai\models\server. Hay khoi dong lai may chu.
)
popd
pause
