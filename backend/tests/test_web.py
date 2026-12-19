"""One address serves both the website and the API."""

from fastapi.testclient import TestClient

from app.main import app
from app.web import with_website


def test_api_under_prefix_and_website_everywhere_else(tmp_path):
    (tmp_path / "index.html").write_text("<p>app</p>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "a.js").write_text("1")
    client = TestClient(with_website(app, tmp_path))
    assert client.get("/api/health").json() == {"status": "ok"}
    assert "app" in client.get("/m/CNC-03").text
    assert "immutable" in client.get("/assets/a.js").headers["cache-control"]
    assert "app" in client.get("/..%2f..%2fetc%2fpasswd").text  # cannot leave the folder
