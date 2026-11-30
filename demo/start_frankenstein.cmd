@echo off
setlocal
set "PYTHONUTF8=1"
pushd "%~dp0.."
python -u demo\frankenstein.py serve %*
set "FRANKENSTEIN_EXIT=%ERRORLEVEL%"
popd
if not "%FRANKENSTEIN_EXIT%"=="0" pause
exit /b %FRANKENSTEIN_EXIT%
