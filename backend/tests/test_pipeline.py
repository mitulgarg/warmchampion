from app import config, pipeline


def _force_mock(monkeypatch):
    """Run the pipeline against the mock fixtures regardless of .env mode."""
    monkeypatch.setattr(config, "MOCK_MODE", True)
    monkeypatch.setattr(config, "DATA_PATH", config.BASE_DIR / "data" / "champions.mock.json")


def test_mock_pipeline_produces_entries(monkeypatch):
    _force_mock(monkeypatch)
    payload = pipeline.run_pipeline()
    assert payload["mode"] == "mock"
    assert len(payload["entries"]) == 3


def test_pipeline_captures_logs(monkeypatch):
    _force_mock(monkeypatch)
    payload = pipeline.run_pipeline()
    assert payload["logs"], "expected a non-empty run log"
    stages = {e["stage"] for e in payload["logs"]}
    assert {"detect", "score", "run"}.issubset(stages)


def test_stats_are_consistent(monkeypatch):
    _force_mock(monkeypatch)
    payload = pipeline.run_pipeline()
    stats = payload["stats"]
    assert stats["moves"] == len(payload["entries"])
    assert sum(stats["buckets"].values()) == len(payload["entries"])
    assert stats["surfaced"] == min(len(payload["entries"]), config.SURFACE_TOP_N)


def test_entries_ranked_and_surfaced(monkeypatch):
    _force_mock(monkeypatch)
    payload = pipeline.run_pipeline()
    values = [e["score"]["value"] for e in payload["entries"]]
    assert values == sorted(values, reverse=True), "entries should be ranked by score desc"
    assert all(e["surfaced"] for e in payload["entries"])  # 3 <= top-N, so all surfaced