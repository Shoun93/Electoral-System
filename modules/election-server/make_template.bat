@echo off
rem Tao anh mau phieu trong (mau_phieu_trong.png) o thu muc goc cua repo
pushd "%~dp0..\.."
if not exist "modules\election-server\.venv\Scripts\python.exe" (
  echo LOI: khong thay modules\election-server\.venv. Hay tao venv truoc.
  popd
  pause
  exit /b 1
)
if not exist "modules\election-server\make_sample_template.py" (
  echo LOI: khong thay make_sample_template.py. Hay chep file nay vao cung thu muc voi make_template.bat.
  popd
  pause
  exit /b 1
)
"modules\election-server\.venv\Scripts\python.exe" "modules\election-server\make_sample_template.py"
if errorlevel 1 (
  echo.
  echo THAT BAI. Xem thong bao loi o tren.
) else (
  echo.
  echo THANH CONG. File mau nam o: %CD%\mau_phieu_trong.png
)
popd
pause
