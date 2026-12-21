"""Ownership checks which must also successfully execute on the direct backend."""
import pytest

from bootstrap.check_direct import HERE, cases
from lanflow.compiler import run_source


EDGES = {c.name: c for c in cases(HERE / "semantic_edges.json", "codegen")}


@pytest.mark.parametrize("name", [
    "branch_last_read", "branch_both_replaced", "loop_local_borrow", "split_record_fields",
    "send_sibling", "mutable_reborrow_release", "mutable_reborrow_write",
    "send_field_restore", "reference_passthrough", "shared_future_waiters",
    "tcp_stale_handle", "tcp_port_range",
])
def test_valid_loans(name, capsys):
    case = EDGES[name]
    assert run_source(case.source) == case.status
    assert capsys.readouterr().out == case.stdout
