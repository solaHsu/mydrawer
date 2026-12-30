import io
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image
from server import create_app

def sample():
    b = io.BytesIO()
    Image.new("RGB", (64, 64), "teal").save(b, "PNG")
    return b.getvalue()

def test_api(root):
    client = create_app(root).test_client()
    key = (root / "access.key").read_bytes()
    headers = {"X-DrawAI": "library"}
    def post(url, data=b""):
        return client.post(url, data=data, headers=headers, content_type="application/octet-stream")
    assert client.get("/api/photos").status_code == 401
    assert client.get("/api/storage").status_code == 401
    assert client.get("/img/1/original").status_code == 401
    assert client.get("/.local/access.key").status_code == 404
    assert client.post("/api/login",data=key).status_code == 403
    assert post("/api/login", b"bad").status_code == 401
    assert post("/api/login",key).status_code == 200
    with patch("server.shutil.disk_usage", return_value=SimpleNamespace(free=4*1024**3)):
        assert client.get("/api/storage").json["available"] == 0
        assert post("/api/photos?name=low.png",sample()).status_code == 507
        assert not list((root/"images").iterdir())
    assert post("/api/photos?name=x.png",b"not image").status_code == 415
    assert post("/api/photos?name=../test.png",sample()).status_code == 201
    assert post("/api/photos?name=copy",sample()).json["duplicate"]
    assert client.get("/api/photos").json == [{"id":1,"name":"test.png","star":0}]
    assert post("/api/photos/1/star", b"1").json["star"] == 1
    assert post("/api/photos/1/star", b"1").json["star"] == 1
    assert client.get("/img/1/original").data == sample()
    assert post("/api/logout").status_code == 200
    assert client.get("/img/1/thumb").status_code == 401
    print("API checks passed")

def test_browser(root):
    import threading
    from playwright.sync_api import sync_playwright
    from werkzeug.serving import make_server
    srv = make_server("127.0.0.1",0,create_app(root))
    threading.Thread(target=srv.serve_forever,daemon=True).start()
    with sync_playwright() as pl:
        browser = pl.chromium.launch(channel="chrome",headless=True)
        page = browser.new_page(viewport={"width":1280,"height":800})
        page.set_default_timeout(5500)
        errors = []
        page.on("pageerror",lambda exc: errors.append(str(exc)))
        page.on("console",lambda msg: print(msg.text) if msg.type=="error" else None)
        page.on("dialog", lambda dialog: dialog.accept())
        page.goto("http://127.0.0.1:"+str(srv.server_port))
        page.wait_for_selector("#signin")
        page.screenshot(path="dist/login.png")
        page.fill("#key",(root / "access.key").read_text())
        page.click("form button")
        page.wait_for_selector("#welcome")
        page.screenshot(path="dist/library.png")
        page.set_viewport_size({"width":390,"height":844})
        page.screenshot(path="dist/phone.png")
        assert page.evaluate("document.body.scrollWidth")<=390
        page.set_input_files("#files",{"name":"测试图.png","mimeType":"image/png","buffer":sample()})
        page.click(".star")
        page.wait_for_selector('.star[aria-pressed="true"]')
        page.click("#stars")
        page.fill("#query","missing")
        page.wait_for_selector("#none")
        page.fill("#query","测试")
        page.click(".photo")
        page.wait_for_selector("#full")
        page.click("#closeBtn")
        page.click("#logoutBtn")
        page.wait_for_selector("#signin")
        assert not errors,errors
        browser.close()
    srv.shutdown()
    print("Browser checks passed")

if __name__ == "__main__":
    import sys
    with tempfile.TemporaryDirectory() as temp:
        test_api(Path(temp)/"api")
        if "--browser" in sys.argv:
            Path("dist").mkdir(exist_ok=True)
            test_browser(Path(temp)/"browser")
