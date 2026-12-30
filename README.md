# DrawAI 私人图库

DrawAI 是一套单用户插画图库，支持批量导入、按文件内容去重、收藏、文件名搜索和原图预览。应用仅监听网站主机的 127.0.0.1:18765。默认把主动选中的原图和缩略图存到网站主机，选图前先确认该主机可以存放原图及其元数据。

## 运行

在独立的 Linux 目录中使用普通用户和 Python 3.10 或更新版本。命令均在项目根目录执行。

```sh
umask 077
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python test_gallery.py
.venv/bin/python server.py
```

首次启动会在 .local/access.key 创建专用随机密钥。可用 --data /绝对路径 切换整套数据目录。请单独保管密钥，不要放在 URL、截图、聊天或源代码里。程序重启后需重新登录。单个浏览器会话有效 12 小时，同时保留最近两次登录。会话数不限制设备身份。

## 公网主机后台服务

应用代码、虚拟环境和数据位于普通用户的 ~/drawAI 文件夹。虚拟环境需使用 Python 3.10 或更新版，默认启动端口 18765。已启用用户服务驻留的主机上，可用以下命令部署服务。首次安装前检查同名服务是否已存在。勿将此目录直接设为 Nginx 或 Apache 的站点根目录。

```sh
mkdir -p ~/.config/systemd/user
install -m 600 drawai.service ~/.config/systemd/user/drawai.service
systemctl --user daemon-reload
systemctl --user enable --now drawai.service
systemctl --user is-active drawai.service
curl -fsS http://127.0.0.1:18765/api/status
```

停服并取消自启可用 `systemctl --user disable --now drawai.service`。不删除任何数据。

## 两台 Windows PC 访问

首次从仓库安装时，将 `drawai.ssh.example` 复制为 `drawai.ssh`，保留别名 `drawai-site`，填写主机名、用户名和 SSH 端口。把通过服务器控制台核验过的 OpenSSH 主机公钥记录保存到同目录的 `cloud_known_hosts`。这两份本地配置均由 Git 忽略。每台电脑使用各自的 `~/.ssh/drawai_cloud` 密钥，在服务器上授权对应的公钥。

双击 DrawAI.cmd 或执行下面的 PowerShell 命令。首次登录时，在有远程命令权限的管理 PC 上双击 GalleryKey.cmd 查看图库密钥，请用自己的密码管理器保管。若隧道已在运行，直接访问本地网址即可。

```powershell
.\connect.ps1
```

保持终端打开，访问 http://127.0.0.1:18765/ 并填写图库密钥。不要在公网防火墙开放 18765。网页端口只监听回环，具备该主机本地或转发权限的用户仍可连接登录页。限制两台设备需要服务器侧限制 SSH 访问，不能只依赖会话数。不要复用或复制管理员私钥到其他设备。

运行 `python bundle.py` 生成通用包 `dist/DrawAI.zip` 和私人连接包 `dist/DrawAI-Home.zip`。后者会包含已经配置的服务器地址和主机公钥记录，仅传给自己的另一台 PC。请勿将密码、令牌或私钥写入 SSH 配置。

在另一台 PC 解压私人连接包，双击 HomeSetup.cmd，为独立密钥设置口令（输入时不显示字符）。仅提供 drawai_cloud.pub 中的 ssh-ed25519 公钥行用于授权。公钥授权完成后运行 DrawAI.cmd。两台 PC 分别连接云主机，不依赖对方开机。

## 存储与恢复

- 上传仅在选图并确认后进行。支持 JPG、PNG、WebP，每张至多 32 MiB 和 4800 万像素。相同字节的文件只入库一次，近似图不合并。
- 图库显示的可用量已扣除 5 GiB 系统预留空间。写入新图前还会为缩略图和数据库保留 4 MiB 余量。空间不足时，当前批次会停止。外部进程也可能占用磁盘，需要另行监控和备份。
- 导入后另一台电脑刷新可查看变化。上传中断时重新选择相同文件即可去重。
- 默认数据目录 .local 包含 access.key、library.sqlite、images 和 thumbs。备份前停服并复制完整目录，保护其中的密钥。恢复时指向同一份完整数据目录。
- 前台服务和 SSH 连接分别用 Ctrl+C 停止，不会删除图库。使用后台管理器时由对应管理器停服。
- 测试仅使用临时生成的图片。已装 Playwright 与 Chrome 的开发机可执行 python test_gallery.py --browser。
