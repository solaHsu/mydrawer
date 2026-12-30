[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z0-9_][A-Za-z0-9_.@-]*$')]
    [string]$Server = 'drawai-site',
    [ValidateRange(1,65535)]
    [int]$Port,
    [ValidateRange(1024,65535)]
    [int]$LocalPort = 18765,
    [string]$IdentityFile
)
$ErrorActionPreference = 'Stop'
$sshArgs = @('-N', '-T', '-o', 'ExitOnForwardFailure=yes', '-o', 'StrictHostKeyChecking=yes',
             '-o', 'ForwardAgent=no', '-o', 'ServerAliveInterval=30', '-o', 'ServerAliveCountMax=3',
             '-L', "127.0.0.1:${LocalPort}:127.0.0.1:18765")
if ($Port) { $sshArgs += @('-p', $Port) }
if ($Server -eq 'drawai-site') {
    $config = Join-Path $PSScriptRoot 'drawai.ssh'
    if (!(Test-Path -LiteralPath $config -PathType Leaf)) {throw '请按 README.md 配置 drawai.ssh'}
    $sshArgs += @('-F', $config)
    $known = Join-Path $PSScriptRoot 'cloud_known_hosts'
    if (!(Test-Path -LiteralPath $known -PathType Leaf)) {throw '缺少 cloud_known_hosts 主机指纹文件'}
    $sshArgs += @('-o', ('UserKnownHostsFile="' + ($known -replace '\\','/') + '"'))
}
if (!$IdentityFile -and $Server -eq 'drawai-site') {
    $IdentityFile = Join-Path $HOME '.ssh\drawai_cloud'
}
if ($IdentityFile) {
    if (!(Test-Path -LiteralPath $IdentityFile -PathType Leaf)) {throw "找不到 SSH 密钥 $IdentityFile"}
    $sshArgs += @('-o', 'IdentitiesOnly=yes', '-i', $IdentityFile)
}
Write-Host "连接成功后打开 http://127.0.0.1:$LocalPort/ 。保持此窗口打开，按 Ctrl+C 断开。"
& ssh.exe @sshArgs $Server
exit $LASTEXITCODE
