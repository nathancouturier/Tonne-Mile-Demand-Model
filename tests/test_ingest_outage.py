"""A source that is down warns while its snapshot is recent, and fails the run once it is too old."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from tmdm import ingest


def _broken() -> None:
    raise RuntimeError("GET failed after 5 attempts")


def _snapshot(tmp_path, monkeypatch, age_days):
    stamp = (datetime.now(UTC) - timedelta(days=age_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    (tmp_path / "metadata.json").write_text(json.dumps({"retrieved_at": stamp}))
    monkeypatch.setattr(ingest, "raw_dir", lambda _id: tmp_path)
    monkeypatch.setattr(ingest, "SOURCES", {"wpi": _broken, "worldbank": _broken})


def test_recent_snapshot_only_warns(tmp_path, monkeypatch, capsys):
    _snapshot(tmp_path, monkeypatch, 10)
    ingest.run()
    assert capsys.readouterr().out.count("::warning") == 2


def test_old_snapshot_still_fails(tmp_path, monkeypatch):
    _snapshot(tmp_path, monkeypatch, 60)
    with pytest.raises(RuntimeError, match="worldbank") as err:
        ingest.run()
    assert "wpi" not in str(err.value)


def test_missing_snapshot_fails(tmp_path, monkeypatch):
    _snapshot(tmp_path, monkeypatch, 1)
    (tmp_path / "metadata.json").unlink()
    with pytest.raises(RuntimeError, match="wpi"):
        ingest.run()
