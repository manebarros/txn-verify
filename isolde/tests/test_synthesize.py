import pytest
from z3 import is_true

from isolde.better_synthesize import NoEmptyTransactions, Scope, synthesize
from isolde.examples import deposit


def test_basic_synthesis_returns_history():
    scope = Scope(transactions=1, objects={"acc"})
    result = synthesize(scope, [deposit])
    # Should produce a model
    assert result != None
    history, _ = result
    # Should have exactly 1 transaction
    assert len(history.transactions) == 1
    txn = history.transactions[0]
    # Reads and writes should only be on "acc"
    assert all(o == "acc" for o in txn.reads.keys())
    assert all(o == "acc" for o in txn.writes.keys())


def test_no_empty_transactions_enforced():
    scope = Scope(transactions=2, objects={"x", "y"})
    result = synthesize(scope, [deposit])
    # Should produce a model
    assert result != None
    history, model = result
    # Each transaction should have at least one read or write
    for txn in history.transactions:
        assert txn.reads or txn.writes
