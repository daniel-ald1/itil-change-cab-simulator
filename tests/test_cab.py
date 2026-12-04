from pathlib import Path

from streamlit.testing.v1 import AppTest

from cab import failure_counts, recommendation, risk_score, scenario


def test_transitive_impact_counts_shared_downstream_service_once():
    gateway = scenario()[0]
    assert gateway[7:9] == (5, 3)
    assert gateway[9].count("Reporting Service") == 1
    assert scenario()[2][7:9] == (1, 0)


def test_risk_thresholds_and_rollback_penalty():
    assert [recommendation(score) for score in (4, 5, 7, 8)] == [
        "Approve", "Review", "Review", "Defer"
    ]
    assert risk_score(2, 3, False) == 10
    assert risk_score(2, 3, True) == 8
    assert risk_score(2, 4, True) == 8


def test_failure_rate_excludes_unimplemented_changes():
    assert failure_counts(scenario()) == (2, 5)
    assert failure_counts(()) == (0, 0)


def test_interactive_scenario_leaves_queue_metrics_intact():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    assert not app.exception
    assert [item.value for item in app.metric] == ["3", "1", "40%"]
    app.selectbox[0].set_value("CHG-102").run()
    assert app.toggle[0].value is False
    assert any(item.value == "Review · risk score 6" for item in app.markdown)
    app.toggle[0].set_value(True).run()
    assert any(item.value == "Approve · risk score 4" for item in app.markdown)
    assert app.metric[1].value == "1"
