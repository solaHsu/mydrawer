@echo off
setlocal
cd /d "%~dp0"
echo DrawAI - show the private gallery login key in this window only.
echo Do not share this key in chat. Press any key to display it or close this window to cancel.
pause >nul
ssh.exe -T -F drawai.ssh -o StrictHostKeyChecking=yes -o UserKnownHostsFile=cloud_known_hosts -o IdentitiesOnly=yes -o ForwardAgent=no -i "%USERPROFILE%\.ssh\drawai_cloud" drawai-site "cat drawAI/.local/access.key"
echo.
echo Press any key to clear and close.
pause >nul
cls
