from fastapi.testclient import TestClient

from app.api import app


def test_health_and_ask():
    with TestClient(app) as client:
        health = client.get("/health").json()
        assert health["status"] == "ok" and health["chunks"] > 0

        res = client.post("/ask", json={"question": "Can I expense alcohol?"})
        assert res.status_code == 200
        body = res.json()
        assert body["grounded"] is True
        assert "not reimbursable" in body["answer"].lower()
        assert body["trace"][0].startswith("retrieve")


def test_validation_rejects_short_question():
    with TestClient(app) as client:
        assert client.post("/ask", json={"question": "a"}).status_code == 422


def test_ui_is_served():
    with TestClient(app) as client:
        page = client.get("/")
        assert page.status_code == 200 and "PolicyPilot" in page.text
        assert client.get("/static/app.js").status_code == 200
        assert client.get("/static/styles.css").status_code == 200
        assert client.get("/health").json()["documents"]
