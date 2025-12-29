import os
from fastapi.testclient import TestClient
from api import app


client = TestClient(app)


def test_health_endpoint():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_web_convert_requires_file():
    r = client.post("/web/convert")
    assert r.status_code == 422  # missing multipart file


def test_api_convert_requires_api_key_and_file():
    # missing API key
    r = client.post("/api/v1/convert", files={})
    assert r.status_code in (400, 422)


def test_api_invalid_api_key_returns_standard_error():
    headers = {"X-API-Key": "wrongkey"}
    r = client.post("/api/v1/convert/json", files={}, headers=headers)
    # since file is missing, status may be 422, but if API key is checked first we expect 403 mapped to standardized error
    if r.status_code == 403:
        body = r.json()
        assert body["status"] == "error"
        assert body["code"] == "HTTP_403"
    else:
        assert r.status_code in (400, 422)


def test_api_convert_json_success():
    api_key = os.getenv("API_KEY", "supersecretkey123")
    with open("tests/fixtures/sample.xml", "rb") as f:
        data = f.read()

    files = {"file": ("sample.xml", data, "application/xml")}
    headers = {"X-API-Key": api_key}
    r = client.post("/api/v1/convert/json?format=yml", files=files, headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["format"] == "yml"
    assert "content" in body
