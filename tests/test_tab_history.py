"""
tests/test_tab_history.py
-------------------------
Unit tests for tabs/tab_history.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from tabs.tab_history import TabHistory


def test_push_pop():
    h = TabHistory(max_size=5)
    h.push("C:\\foo")
    h.push("C:\\bar")
    assert h.pop() == "C:\\bar"
    assert h.pop() == "C:\\foo"
    assert h.pop() is None


def test_overflow():
    h = TabHistory(max_size=3)
    for i in range(5):
        h.push(f"C:\\path{i}")
    assert len(h) == 3
    # Only the last 3 should remain
    assert h.pop() == "C:\\path4"
    assert h.pop() == "C:\\path3"
    assert h.pop() == "C:\\path2"


def test_persist_round_trip():
    h = TabHistory(max_size=10)
    h.push("C:\\alpha")
    h.push("C:\\beta")
    data = h.to_list()
    h2 = TabHistory(max_size=10)
    h2.load_from_list(data)
    assert h2.pop() == "C:\\beta"
    assert h2.pop() == "C:\\alpha"


def test_empty_push_ignored():
    h = TabHistory()
    h.push("")
    assert len(h) == 0
