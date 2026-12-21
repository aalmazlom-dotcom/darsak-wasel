"""Serves the single-page interface, its static files and the service worker."""
import gzip
import hashlib
import mimetypes
from pathlib import Path

from flask import Response, abort, render_template, request

STATIC = Path(__file__).parent / "static"
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("application/manifest+json", ".webmanifest")


class Asset:
    def __init__(self, path):
        self.body = path.read_bytes()
        self.type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.gz = gzip.compress(self.body, 9) if path.suffix in (".js", ".css", ".svg", ".webmanifest") else None
        self.etag = hashlib.sha256(self.body).hexdigest()[:20]


def _send(asset, cache):
    use_gz = asset.gz and "gzip" in request.headers.get("Accept-Encoding", "")
    response = Response(asset.gz if use_gz else asset.body, content_type=asset.type)
    if asset.type.startswith("text/"):
        response.content_type = asset.type + "; charset=utf-8"
    if use_gz:
        response.headers["Content-Encoding"] = "gzip"
    if asset.gz:
        response.vary.add("Accept-Encoding")
    response.headers["Cache-Control"] = cache
    response.set_etag(asset.etag, weak=True)
    return response.make_conditional(request)


def init_app(app):
    # Everything is small, so it is kept in memory and compressed once at start-up.
    assets = {p.relative_to(STATIC).as_posix(): Asset(p) for p in sorted(STATIC.rglob("*")) if p.is_file()}
    index_source = (Path(app.root_path) / "templates" / "index.html").read_bytes()
    version = hashlib.sha256(index_source + "".join(a.etag for a in assets.values()).encode()).hexdigest()[:12]

    @app.get("/static/<path:name>")
    def static_file(name):
        if name not in assets or name == "js/sw.js":
            abort(404)
        # Fonts and images never change; code is re-validated (a tiny 304 answer).
        long_lived = name.startswith(("fonts/", "img/"))
        return _send(assets[name], "public, max-age=2592000" if long_lived else "no-cache")

    @app.get("/")
    def index():
        response = Response(render_template("index.html"), mimetype="text/html")
        response.headers["Cache-Control"] = "no-cache"
        response.add_etag(weak=True)
        return response.make_conditional(request)

    @app.get("/sw.js")
    def service_worker():
        shell = ["/"] + [f"/static/{n}" for n in assets if not n.endswith(("sw.js", ".txt", "icon-512.png"))]
        source = assets["js/sw.js"].body.decode()
        source = source.replace("__VERSION__", version).replace("'__SHELL__'", str(shell))
        response = Response(source, content_type="text/javascript; charset=utf-8")
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.get("/robots.txt")
    def robots():
        return Response("User-agent: *\nDisallow: /\n", mimetype="text/plain")
