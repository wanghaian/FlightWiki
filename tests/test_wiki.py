from fastapi.testclient import TestClient
from run import create_app
from api.workspace.indexing import snapshot
import pytest, time


@pytest.fixture
def site(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    src = root / "demo.py"
    src.write_text("def catalog(): return 42")
    with TestClient(
        create_app(root, tmp_path / "cache"),
        base_url="http://localhost",
        headers={"X-Local": "1"},
    ) as client:
        yield client, src


def test_wiki(site):
    client, src = site
    client.post("/api/wiki")
    for _ in range(50):
        res = client.get("/api/wiki").json()
        if res["job"]["status"] in ("complete", "failed"):
            break
        time.sleep(0.05)
    assert res["job"]["status"] == "complete", res
    assert "catalog" in res["document"]["pages"][0]["content"]
    assert (
        client.post("/api/ask", json={"query": "catalog"}).json()["evidence"][0]["line"]
        == 1
    )
    src.write_text("def other(): return 2")
    assert client.get("/api/wiki").json()["stale"]
    assert not client.post("/api/ask", json={"query": "catalog"}).json()["evidence"]


def test_exclusions(site):
    c, src = site
    for name in [".env", "secret.md", "config.py", "keys.pem", "test.db", ".hidden.py"]:
        src.with_name(name).write_text("excluded")
    src.with_name("link.py").symlink_to(src)
    assert list(snapshot({"path": str(src.parent)}).texts) == ["demo.py"]
    assert (
        c.post("/api/wiki", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    )
    assert c.get("/api/wiki", headers={"Host": "invalid.example"}).status_code == 400
    assert c.get("/demo.py").status_code == 404
    assert c.post("/api/ask", json={"query": " "}).status_code == 400


def test_no_remote_and_recovery(site, monkeypatch):
    c, src = site
    import httpx

    def block(*args, **kwargs):
        pytest.fail("offline mode attempted a model request")

    monkeypatch.setattr(httpx.AsyncClient, "post", block)
    src.write_text("def sample(): return 1")
    c.post("/api/wiki")
    for _ in range(60):
        state = c.get("/api/wiki").json()
        if state["job"]["status"] == "complete":
            break
        time.sleep(0.05)
    assert state["job"]["status"] == "complete"
    src.unlink()
    c.post("/api/wiki")
    for _ in range(60):
        state = c.get("/api/wiki").json()
        if state["job"]["status"] == "failed":
            break
        time.sleep(0.05)
    assert state["job"]["status"] == "failed"
    assert state["document"]["pages"] and state["stale"]


def test_nested_checkouts_are_not_indexed(site):
    _, src = site
    root = src.parent
    (root / ".git").mkdir()
    for name in ("checkout", "worktree", "package"):
        sub = root / name
        sub.mkdir()
        (sub / "code.py").write_text("value = 1")
    (root / "checkout" / ".git").mkdir()
    (root / "worktree" / ".git").write_text("gitdir: elsewhere")
    assert set(snapshot({"path": str(root)}).texts) == {"demo.py", "package/code.py"}
