import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
demo = dict(source="Delivery takes 3 days. Returns are not free.",
            a="Delivery takes 5 days. Returns are free.", b="Delivery takes 3 days.")


@pytest.fixture(autouse=True)
def database(monkeypatch, tmp_path):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))


def test_flags():
    rows = client.post("/compare", json=demo).json()
    assert [r["flag"] for r in rows] == ["Check number", "Check negation", "Exact match"]
    assert rows[1]["evidence"] == "Returns are not free."
    assert all(r["verdict"] == "pending" for r in rows)


def test_review():
    item = client.post("/compare", json=demo).json()[0]["id"]
    assert client.patch(f"/claims/{item}", json={"verdict":"unsupported"}).is_success
    assert client.get("/claims").json()[-1]["verdict"] == "unsupported"


def test_missing():
    assert client.patch("/claims/99", json={"verdict":"unclear"}).status_code == 404


def test_invalid():
    assert client.patch("/claims/1", json={"verdict":"maybe"}).status_code == 422


@pytest.mark.parametrize("bad", [" ", "x"*3001, "Test. "*100])
def test_limits(bad):
    assert client.post("/compare", json={**demo, "a":bad}).status_code == 422


def test_unrelated():
    rows = client.post("/compare", json={**demo, "a":"Where is Toronto?"}).json()
    assert rows[0]["flag"] == "Low overlap"
