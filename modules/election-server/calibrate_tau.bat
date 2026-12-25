@echo off
rem Hieu chinh nguong tau bang phieu co nhan that. Can da cai thu vien AI.
set PY="%~dp0.venv\Scripts\python.exe"
if not exist %PY% (
  echo LOI: khong thay .venv trong thu muc election-server.
  pause
  exit /b 1
)
if not exist "%~dp0..\..\mau_phieu_trong.png" (
  echo LOI: khong thay mau_phieu_trong.png o thu muc goc repo. Hay chay make_template.bat truoc.
  pause
  exit /b 1
)
pushd "%~dp0"
%PY% calibrate_tau.py "..\..\mau_phieu_trong.png" 300
if errorlevel 1 (
  echo THAT BAI. Chup man hinh loi ben tren de kiem tra.
) else (
  echo XONG. Hay khoi dong lai may chu.
)
popd
pause
