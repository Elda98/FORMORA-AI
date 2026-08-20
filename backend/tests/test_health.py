from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_analyze_rejects_unsupported_file_type():
    resp = client.post("/analyze", files={"video": ("test.txt", b"not a video", "text/plain")})
    assert resp.status_code == 400
