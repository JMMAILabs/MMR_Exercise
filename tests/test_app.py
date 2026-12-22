from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def run_dashboard() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=30).run()


def test_dashboard_renders_all_four_cards_without_exceptions():
    app = run_dashboard()

    assert not app.exception
    assert len(app.subheader) == 4
    assert len(app.multiselect) == 1
    assert len(app.slider) == 2
    assert len(app.radio) == 1


def test_dashboard_reruns_after_filter_and_measure_changes():
    app = run_dashboard()
    app.multiselect[0].set_value(["Current"])
    app.slider[0].set_range(5, 9)
    app.slider[1].set_range(3, 5)
    app.radio[0].set_value("Purchase intent (1–5)")
    app.run(timeout=30)

    assert not app.exception
    assert app.session_state["product_filter"] == ["Current"]
    assert app.session_state["liking_filter"] == (5, 9)
    assert app.session_state["intent_filter"] == (3, 5)
    assert app.session_state["mean_metric"] == "Purchase intent (1–5)"


def test_empty_product_selection_shows_message_in_every_card():
    app = run_dashboard()
    app.multiselect[0].set_value([])
    app.run(timeout=30)

    assert not app.exception
    assert len(app.info) == 4
    assert all("No data for these filters" in message.value for message in app.info)
