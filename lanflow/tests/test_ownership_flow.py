"""Ownership checks which must also successfully execute on the direct backend."""
import pytest

from bootstrap.check_direct import HERE, cases
from lanflow.compiler import check_source, run_source
from lanflow.errors import LanFlowError
from lanflow.interpreter import Interpreter


EDGES = {c.name: c for c in cases(HERE / "semantic_edges.json", "codegen")}


@pytest.mark.parametrize("name", [
    "branch_last_read", "branch_both_replaced", "loop_local_borrow", "split_record_fields",
    "send_sibling", "mutable_reborrow_release", "mutable_reborrow_write",
    "send_field_restore", "reference_passthrough", "shared_future_waiters",
    "tcp_stale_handle", "tcp_port_range",
    "valid_derived", "valid_field", "valid_loop_rebind", "valid_double_shared",
    "stored_array_ref", "stored_map_ref", "stored_record_ref", "stored_alias_ref", "stored_rebind",
    "move_siblings", "move_restore", "move_restore_parent", "move_restore_parent_all",
    "move_both_arms", "move_loan_sibling", "move_loop_restore",
    "move_cycle_break", "move_cycle_fresh_local", "move_cycle_continue_restored", "move_cycle_write_first",
    "flow_match_released", "flow_select_released", "flow_catch_released", "flow_enum_read",
    "flow_enum_scalar", "flow_enum_unwrap",
    "call_store_live", "call_read_only", "call_store_map_read", "call_store_array_read",
    "source_read_only", "source_relay", "source_alias_spare", "source_ret_read", "source_two_target",
    "map_ref_write", "map_ref_read", "map_ref_entry",
    "call_store_alias_read", "call_store_forward_read", "call_store_later_read", "call_write_released",
    "call_reborrow_shared", "call_rebind_read", "call_conditional_read",
    "unwind_restore", "unwind_sibling", "exit_if_move", "exit_nested_move", "exit_match_move",
    "exit_select_move", "exit_catch_move", "exit_loop_move", "exit_if_loan", "exit_match_loan",
    "exit_catch_loan", "edge_break_released", "edge_break_rebind",
    "empty_pass", "empty_overwrite", "empty_option_read", "empty_box_read",
    "empty_loop_read", "empty_no_loan",
    "chain_record_ok", "chain_read_ok", "chain_call_ok", "chain_array_ok", "chain_map_ok",
    "chain_whole_ok", "chain_deep_ok", "chain_rebind_clears", "chain_normal_pointer",
    "chain_read_through_parent", "chain_move_restore", "chain_move_sibling",
])
def test_valid_loans(name, capsys):
    case = EDGES[name]
    assert run_source(case.source) == case.status
    assert capsys.readouterr().out == case.stdout


@pytest.mark.parametrize("fail", [False, True])
def test_end_of_invocation_closes_listener(fail):
    end = "let x: Option<Int32> = none() return unwrap(x)" if fail else "return 42"
    vm = Interpreter(check_source('fn main() -> Int32 { let fd = unwrap(tcp_listen("127.0.0.1",0)) ' + end + " }"))
    if fail:
        with pytest.raises(LanFlowError, match="none"):
            vm.run()
    else:
        assert vm.run() == 42
    assert not vm._sockets
