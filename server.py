"""DrawAI private library. Serve only on loopback, behind an authenticated SSH tunnel."""
import hashlib
import os
import re
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory, session
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
MAX_PIXELS = 48_000_000
LIMIT = 32 * 1024 * 1024
RESERVE = 5 * 1024**3
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def create_app(data):
    data = Path(data).resolve()
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    for directory in ("images", "thumbs"):
        (data / directory).mkdir(mode=0o700, exist_ok=True)
    keyfile = data / "access.key"
    if not keyfile.exists():
        with os.fdopen(os.open(keyfile, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="ascii") as out:
            out.write(secrets.token_urlsafe(32))
    token = keyfile.read_text(encoding="ascii").strip()
    if not re.fullmatch(r"[a-zA-Z0-9_-]{40,60}", token):
        raise RuntimeError("Invalid access.key")
    app = Flask(__name__, static_folder=None)
    app.config.update(SECRET_KEY=secrets.token_bytes(32), MAX_CONTENT_LENGTH=LIMIT,
                      SESSION_COOKIE_NAME="drawai_session", SESSION_COOKIE_SAMESITE="Strict",
                      SESSION_COOKIE_HTTPONLY=True, TRUSTED_HOSTS=["127.0.0.1","localhost"])
    lock = threading.Lock()
    sessions = {}
    session_lock = threading.Lock()

    def authenticated():
        with session_lock:
            return sessions.get(session.get("id"), 0) > time.monotonic()

    def db():
        con = sqlite3.connect(data / "library.sqlite", timeout=15)
        con.row_factory = sqlite3.Row
        return con

    with closing(db()) as con:
        con.execute("""CREATE TABLE IF NOT EXISTS images(
            id INTEGER PRIMARY KEY, digest TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
            kind TEXT NOT NULL, star INTEGER NOT NULL DEFAULT 0)""")
        con.commit()

    @app.before_request
    def require_auth():
        if request.method not in ("GET", "HEAD"):
            if request.headers.get("X-DrawAI") != "library":
                abort(403)
        if request.endpoint not in ("home", "assets", "login", "status", None):
            if not authenticated():
                abort(401)

    @app.after_request
    def headers(response):
        response.headers.update({
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'",
            "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"
        })
        return response

    @app.get("/")
    def home():
        return send_from_directory(ROOT / "web", "index.html")

    @app.get("/<asset>")
    def assets(asset):
        if asset not in ("style.css", "gallery.js", "logo.svg", "lake.svg"):
            abort(404)
        return send_from_directory(ROOT / "web", asset)

    @app.get("/api/status")
    def status():
        return jsonify(logged_in=authenticated())

    @app.post("/api/login")
    def login():
        if not request.content_length or request.content_length > 128:
            abort(401)
        if not secrets.compare_digest(token.encode("ascii"), request.get_data()):
            abort(401)
        with session_lock:
            sessions.pop(session.get("id"), None)
            session.clear()
            session["id"] = secrets.token_urlsafe(24)
            sessions[session["id"]] = time.monotonic() + 12 * 3600
            if len(sessions) > 2:
                del sessions[next(iter(sessions))]
        return jsonify(ok=True)

    @app.post("/api/logout")
    def logout():
        with session_lock:
            sessions.pop(session.get("id"), None)
        session.clear()
        return jsonify(ok=True)

    @app.get("/api/photos")
    def photos():
        with closing(db()) as con:
            return jsonify([dict(row) for row in con.execute("SELECT id,name,star FROM images ORDER BY id DESC")])

    @app.get("/api/storage")
    def storage():
        return jsonify(available=max(0, shutil.disk_usage(data).free - RESERVE), reserved=RESERVE)

    @app.post("/api/photos/<int:ident>/star")
    def change_star(ident):
        if request.content_length != 1 or request.get_data() not in (b"0", b"1"):
            abort(400)
        star = int(request.get_data())
        with closing(db()) as con, con:
            changed = con.execute("UPDATE images SET star=? WHERE id=?", (star, ident))
            if not changed.rowcount:
                abort(404)
            return jsonify(star=star)

    @app.get("/img/<int:ident>/<size>")
    def get_image(ident, size):
        if size not in ("original", "thumb"):
            abort(404)
        with closing(db()) as con:
            row = con.execute("SELECT digest,kind FROM images WHERE id=?", (ident,)).fetchone()
        if row is None:
            abort(404)
        if size == "thumb":
            return send_from_directory(data / "thumbs", row["digest"] + ".jpg")
        return send_from_directory(data / "images", row["digest"] + "." + row["kind"])

    @app.post("/api/photos")
    def upload():
        if not request.content_length or request.content_length > LIMIT:
            abort(413)
        with lock, closing(db()) as con, tempfile.TemporaryDirectory(dir=data) as tmp:
            # Allow room for the thumbnail and SQLite journal in addition to the original.
            if shutil.disk_usage(data).free < RESERVE + request.content_length + 4 * 1024**2:
                return jsonify(error="low_storage"), 507
            raw = Path(tmp) / "upload"
            digest = hashlib.sha256()
            with raw.open("wb") as out:
                while True:
                    buf = request.stream.read(65536)
                    if not buf:
                        break
                    digest.update(buf)
                    out.write(buf)
            key = digest.hexdigest()
            if con.execute("SELECT 1 FROM images WHERE digest=?", (key,)).fetchone():
                return jsonify(duplicate=True)
            thumb = Path(tmp) / "thumb"
            try:
                with Image.open(raw, formats=("JPEG", "PNG", "WEBP")) as img:
                    if img.width * img.height > MAX_PIXELS:
                        abort(413)
                    kind = img.format.lower()
                    img.thumbnail((600, 720))
                    preview = ImageOps.exif_transpose(img).convert("RGBA")
                    flat = Image.new("RGB", preview.size, (236, 237, 237))
                    flat.paste(preview, mask=preview.getchannel("A"))
                    flat.save(thumb, "JPEG", quality=86)
            except (ValueError, OSError, SyntaxError, Image.DecompressionBombError):
                abort(415)
            name = re.split(r"[/\\]", request.args.get("name", ""))[-1][:255] or "image." + kind
            # The DB write lock serializes publishers. A retry repairs orphaned
            # files from a crash between the atomic renames and the DB commit.
            published = []
            try:
                with con:
                    con.execute("INSERT INTO images(digest,name,kind) VALUES (?,?,?)", (key, name, kind))
                    for src, dst in ((raw, data / "images" / (key + "." + kind)),
                                     (thumb, data / "thumbs" / (key + ".jpg"))):
                        src.replace(dst)
                        published.append(dst)
            except Exception:
                for dst in published:
                    dst.unlink(missing_ok=True)
                raise
            return jsonify(duplicate=False), 201

    return app


if __name__ == "__main__":
    import argparse
    from waitress import serve
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=18765)
    parser.add_argument("--data", type=Path, default=ROOT / ".local")
    args = parser.parse_args()
    os.umask(0o077)
    serve(create_app(args.data), host="127.0.0.1", port=args.port, threads=4,
          max_request_body_size=LIMIT + 1, connection_limit=24, channel_timeout=90)
