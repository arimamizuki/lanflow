from benchmarks.cpu.probe import CASES, program, expected
from lanflow.compiler import run_source


def test_instruction_probe_has_bounded_distinct_cases(capsys):
    assert len({name for name,*_ in CASES})==len(CASES)
    assert all(0 <= ticks <= 255 for _,_,ticks,_ in CASES)
    assert run_source(program())==0
    assert capsys.readouterr().out==expected()
