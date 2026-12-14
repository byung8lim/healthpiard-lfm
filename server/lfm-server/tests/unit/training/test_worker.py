from unittest.mock import MagicMock

import pytest

from app.training.worker import TrainingWorker


@pytest.mark.parametrize("failure, expected", [(False, "succeeded"), (True, "failed")])
def test_worker_records_terminal_state(monkeypatch, failure, expected):
    sessions = MagicMock()
    session = sessions.begin.return_value.__enter__.return_value
    run = {"run_id": "run"}
    session.execute.return_value.mappings.return_value.first.return_value = run
    session.execute.return_value.rowcount = 1
    worker = TrainingWorker(sessions, MagicMock())
    train = MagicMock(return_value={
        "meta_id": "meta", "artifact_hash": "hash", "evaluation_config_version_id": "eval",
    })
    if failure:
        train.side_effect = ValueError("bad image")
    monkeypatch.setattr(worker, "train", train)
    assert worker.run_once()
    train.assert_called_once_with(run)
    calls = [
        (str(call.args[0]), call.args[1])
        for call in session.execute.call_args_list if len(call.args) == 2
    ]
    transitions = [params for sql, params in calls if "INSERT INTO pipeline_run_ledger" in sql]
    assert [(row["previous"], row["status"]) for row in transitions] == [
        ("queued", "running"), ("running", expected),
    ]
    assert any(f"status = '{expected}'" in sql for sql, _ in calls)
    assert any("INSERT INTO model_meta" in sql for sql, _ in calls) is (not failure)
    assert any("INSERT INTO evaluation_run" in sql for sql, _ in calls) is (not failure)
    if failure:
        assert "bad image" in transitions[-1]["detail"]
