from app import config, store

_PAYLOAD = {
    "generated_at": "2026-07-05T00:00:00+00:00",
    "mode": "mock",
    "surface_top_n": 8,
    "stats": {"tracked": 3, "moves": 2, "surfaced": 2, "buckets": {"NOTE": 2}},
    "entries": [],
    "logs": [],
}


def test_save_list_get_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")

    m1 = store.save_run(_PAYLOAD)
    m2 = store.save_run(_PAYLOAD)
    assert (m1["seq"], m2["seq"]) == (1, 2)

    runs = store.list_runs()
    assert [r["seq"] for r in runs] == [2, 1]  # newest first

    got = store.get_run(m1["id"])
    assert got is not None and got["mode"] == "mock"


def test_get_run_missing_and_traversal_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    assert store.get_run("run-doesnotexist") is None
    assert store.get_run("../secrets") is None  # path-traversal guard
