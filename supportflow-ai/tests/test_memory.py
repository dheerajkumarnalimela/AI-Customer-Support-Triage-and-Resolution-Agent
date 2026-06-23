import pytest

from src.memory import TicketMemory


def test_history_limit_is_validated(tmp_path):
    memory = TicketMemory(tmp_path / "history.db")

    with pytest.raises(ValueError, match="between 1 and 500"):
        memory.recent(0)
