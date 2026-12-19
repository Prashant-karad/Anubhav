"""Lets the Lambda serve the website as well as the API, from one https address.

Used when there is no CloudFront in front: /api/... goes to the API, anything else is a file of
the built web app (backend/web, added by deploy/build_lambda.sh).
"""

import mimetypes
from pathlib import Path

from starlette.responses import FileResponse

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
mimetypes.add_type("application/manifest+json", ".webmanifest")


def with_website(api, web_dir: Path = WEB_DIR):
    if not (web_dir / "index.html").is_file():
        return api  # local development: Vite serves the website

    root = web_dir.resolve()

    async def site(scope, receive, send):
        path = scope.get("path", "/")
        if scope["type"] != "http" or path == "/api" or path.startswith("/api/"):
            if scope["type"] == "http":
                scope = {**scope, "path": path[4:] or "/", "raw_path": (path[4:] or "/").encode()}
            return await api(scope, receive, send)
        file = (root / path.lstrip("/")).resolve()
        if not (file.is_relative_to(root) and file.is_file()):
            file = root / "index.html"  # a screen of the single-page app
        hashed = file.parent.name == "assets"
        cache = "public,max-age=31536000,immutable" if hashed else "no-cache"
        await FileResponse(file, headers={"Cache-Control": cache})(scope, receive, send)

    return site
