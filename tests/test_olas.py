from deaibench.criteria.fault_tolerance import ByzantineMargin
from deaibench.platforms.olas import build_state
from deaibench.standard_templates.result_model import Outcome

def service(sid, n, t):
    """Fake raw service, shaped like what fetch_services() returns."""
    owners = [f"0xowner{i}" for i in range(n)]
    return {"service_id": sid, "multisig": "0xsafe", "owners": owners,
            "threshold": t, "registry_threshold": t}


def test_service_becomes_group():
    state = build_state([service(3, 4, 3)], block=123)
    g = state.groups[0]
    assert g.group_id == "olas-gnosis-3"
    assert len(g.member_ids) == 4
    assert g.threshold == 3

def test_block_is_recorded():
    assert build_state([service(1, 1, 1)], block=49479375).block_or_date == "49479375"

def test_no_services_gives_empty_groups():
    # data was read and there are none: a real finding, not N/A
    assert build_state([], block=1).groups == []

def test_single_agent_service_fails_ft1():
    state = build_state([service(1, 1, 1)], block=1)
    assert ByzantineMargin().run(state).outcome == Outcome.FAIL

def test_real_sample_shape_fails_ft1():
    # matches the Gnosis sample: mostly 1-of-1 services, one 3-of-4
    services = [service(i, 1, 1) for i in range(1, 23)] + [service(99, 4, 3)]
    r = ByzantineMargin().run(build_state(services, block=1))
    assert r.outcome == Outcome.FAIL
    assert r.measured == "1/23 groups pass"
