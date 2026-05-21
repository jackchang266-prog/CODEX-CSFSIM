@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo NHI HCA Login Helper
echo.
python "%~dp0nhi_hca_login_helper.py" --open-csfsim-anyway %*
echo.
echo Press any key to close this window.
pause >nul
