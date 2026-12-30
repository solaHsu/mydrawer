@echo off
setlocal
cd /d "%~dp0"
if not exist drawai.ssh (
  echo Missing drawai.ssh. See README.md for local SSH configuration.
  pause
  exit /b 1
)
if not exist "%USERPROFILE%\.ssh\drawai_cloud" (
  echo Missing key. Please set up this PC first.
  pause
  exit /b 1
)
echo DrawAI - open http://127.0.0.1:18765/ in your browser once connected.
echo Keep this window open. Press Ctrl+C to disconnect.
ssh.exe -NT -F drawai.ssh -o StrictHostKeyChecking=yes -o UserKnownHostsFile=cloud_known_hosts -o IdentitiesOnly=yes -o ForwardAgent=no -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -o ServerAliveCountMax=3 -i "%USERPROFILE%\.ssh\drawai_cloud" -L 127.0.0.1:18765:127.0.0.1:18765 drawai-site
if errorlevel 1 pause
