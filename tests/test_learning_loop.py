import tempfile
from pathlib import Path

import learning_loop


def setup_function():
    temp = tempfile.NamedTemporaryFile(delete=False)
    temp.close()
    learning_loop.DB_PATH = Path(temp.name)
    learning_loop.init_db()


def test_empty_feedback_does_not_invent_learning():
    result = learning_loop.propose_improvement()
    assert result["status"] == "insufficient_data"
    assert result["evidence_count"] == 0


def test_low_rating_creates_reviewable_candidate():
    task_id = learning_loop.record_task("search for evidence", "A weak answer")
    learning_loop.record_feedback(task_id, 2, "Include source links and dates.")
    result = learning_loop.propose_improvement()
    assert result["status"] == "proposed"
    assert "source links and dates" in result["proposal"]
    assert result["promotion"] == "blocked_pending_tests_and_human_approval"


def test_feedback_rejects_unknown_task():
    try:
        learning_loop.record_feedback("missing-task", 5, "")
    except ValueError as error:
        assert "unknown task_id" in str(error)
    else:
        raise AssertionError("Unknown tasks must be rejected")
