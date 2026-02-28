# isolde/tests/test_from_spec.py

import pytest
from z3 import ArithRef, BoolRef, IntNumRef

from isolde.better_synthesize import MaybeInt, Scope, SynthVars
from isolde.examples import deposit


@pytest.mark.parametrize(
    "sym_txn",
    [deposit],
)
def test_reads_and_writes_created(sym_txn):
    scope = Scope(transactions=1, objects={"x"})
    synth = SynthVars.from_spec(scope, [sym_txn])

    # Exactly one transaction, one object
    assert len(synth.reads) == 1
    assert len(synth.writes) == 1

    key = (0, "x")
    assert key in synth.reads
    assert key in synth.writes

    assert isinstance(synth.reads[key], MaybeInt)
    assert isinstance(synth.writes[key], MaybeInt)


def test_visibility_vars_created():
    scope = Scope(transactions=3, objects={"x"})
    synth = SynthVars.from_spec(scope, [])

    # Only upper-triangle vis vars
    expected = {(0, 1), (0, 2), (1, 2)}
    assert set(synth.vis.keys()) == expected

    for v in synth.vis.values():
        assert isinstance(v, BoolRef)


def test_txn_behavior_vars_created_for_single_txn():
    scope = Scope(transactions=1, objects={"x"})
    synth = SynthVars.from_spec(scope, [deposit])

    # deposit has a single path
    assert set(synth.txn_behavior.keys()) == {
        (0, 0, 0),
    }

    for v in synth.txn_behavior.values():
        assert isinstance(v, BoolRef)


def test_key_param_vars_created():
    scope = Scope(transactions=1, objects={"a", "b"})
    synth = SynthVars.from_spec(scope, [deposit])

    # deposit has one KeyParam: "acc"
    key = (0, 0, "acc")
    assert key in synth.key_args

    arg_map = synth.key_args[key]
    assert set(arg_map.keys()) == {"a", "b"}

    for v in arg_map.values():
        assert isinstance(v, BoolRef)


def test_val_param_vars_created():
    scope = Scope(transactions=1, objects={"a"})
    synth = SynthVars.from_spec(scope, [deposit])

    # deposit has one ValParam: "amount"
    key = (0, 0, "amount")
    assert key in synth.val_args

    val = synth.val_args[key]
    assert isinstance(val, ArithRef)


def test_multiple_transactions_duplicate_structure():
    scope = Scope(transactions=2, objects={"x"})
    synth = SynthVars.from_spec(scope, [deposit])

    # Reads/Writes duplicated per transaction
    assert set(synth.reads.keys()) == {(0, "x"), (1, "x")}
    assert set(synth.writes.keys()) == {(0, "x"), (1, "x")}

    # Behavior duplicated per transaction
    assert set(synth.txn_behavior.keys()) == {
        (0, 0, 0),
        (1, 0, 0),
    }

    # Parameters duplicated per transaction
    assert (0, 0, "acc") in synth.key_args
    assert (1, 0, "acc") in synth.key_args
