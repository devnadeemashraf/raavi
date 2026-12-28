import pytest
from fastapi.testclient import TestClient

from backend import config


@pytest.fixture
def client(monkeypatch, tmp_path):
    # The server loads what is stored when it is imported, so it must not see real data.
    for name in ("SOUNDS", "VOICES", "PROJECTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    from backend.server import app

    return TestClient(app, base_url="http://localhost")


def test_other_sites_cannot_change_anything(client):
    url = "/api/episodes/unknown/cancel"
    assert client.post(url, headers={"sec-fetch-site": "cross-site"}).status_code == 403
    assert client.post(url, headers={"sec-fetch-site": "same-origin"}).status_code == 404


def test_other_host_names_are_refused(client):
    assert client.get("/api/status", headers={"host": "example.com"}).status_code == 400
