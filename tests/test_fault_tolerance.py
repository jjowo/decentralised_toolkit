from deaibench.criteria.fault_tolerance import ByzantineMargin
from deaibench.standard_templates.platform_model import AgreementGroup, PlatformState
from deaibench.standard_templates.result_model import Outcome

def state_with(groups):
    return PlatformState(platform="fake", source="test", block_or_date="0", groups=groups)

def group(n, t, gid="g"):
    return AgreementGroup(gid, [f"m{i}" for i in range(n)], t)


def test_3_of_4_passes():
    assert ByzantineMargin().run(state_with([group(4, 3)])).outcome == Outcome.PASS

def test_too_small_fails():
    assert ByzantineMargin().run(state_with([group(1, 1)])).outcome == Outcome.FAIL

def test_4_of_4_fails_liveness():
    assert ByzantineMargin().run(state_with([group(4, 4)])).outcome == Outcome.FAIL

def test_3_of_5_fails_safety():
    assert ByzantineMargin().run(state_with([group(5, 3)])).outcome == Outcome.FAIL

def test_missing_groups_is_na():
    assert ByzantineMargin().run(state_with(None)).outcome == Outcome.NA

def test_empty_groups_fails():
    assert ByzantineMargin().run(state_with([])).outcome == Outcome.FAIL

def test_mixed_groups_reports_counts():
    r = ByzantineMargin().run(state_with([group(4, 3, gid="a"), group(2, 2, gid="b")]))
    assert r.outcome == Outcome.FAIL
    assert r.measured == "1/2 groups pass"
    assert "b" in r.evidence["failed"]