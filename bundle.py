from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import sys

root = Path(__file__).resolve().parent
out = root / "dist"
out.mkdir(exist_ok=True)
cloud = "--cloud" in sys.argv
files = ["requirements.txt","server.py","test_gallery.py","drawai.service",
         "web/index.html","web/style.css","web/gallery.js","web/lake.svg","web/logo.svg"]
if not cloud:
    files.extend(["README.md","connect.ps1","drawai.ssh.example","DrawAI.cmd","GalleryKey.cmd","HomeSetup.cmd"])
    local = [name for name in ("drawai.ssh","cloud_known_hosts") if (root/name).is_file()]
    with ZipFile(out / "DrawAI-Home.zip", "w", compression=ZIP_DEFLATED) as home:
        for item in ("connect.ps1", "drawai.ssh.example", "DrawAI.cmd", "HomeSetup.cmd", "README.md", *local):
            home.write(root/item,item)
destination = out / ("DrawAI-server.zip" if cloud else "DrawAI.zip")
with ZipFile(destination, "w", compression=ZIP_DEFLATED) as z:
    for name in files:
        z.write(root/name, "drawAI/"+name)
    if cloud:
        for wheel in sorted((out/"cloud").glob("*.whl")):
            if not wheel.name.startswith("uv-"):
                z.write(wheel, "drawAI/wheels/"+wheel.name)
with ZipFile(destination) as z:
    assert z.testzip() is None
    print(destination, len(z.namelist()), destination.stat().st_size)
