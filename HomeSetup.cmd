@echo off
setlocal
set "key=%USERPROFILE%\.ssh\drawai_cloud"
if not exist "%USERPROFILE%\.ssh" mkdir "%USERPROFILE%\.ssh"
if exist "%key%" goto show
if exist "%key%.pub" goto existing
echo This creates a separate SSH key on the home PC. Set a passphrase when prompted.
ssh-keygen.exe -t ed25519 -f "%key%" -C drawai-home
if errorlevel 1 goto existing
:show
if not exist "%key%.pub" goto existing
findstr.exe /e /c:" drawai-home" "%key%.pub" >nul
if errorlevel 1 goto existing
echo.
echo Copy ONLY the public key line below. Keep the private key on this PC.
type "%key%.pub"
echo.
pause
exit /b 0
:existing
echo Unable to prepare the home key. Check the key files. No existing keys were overwritten.
pause
exit /b 1
