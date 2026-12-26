from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app.py")

def test_app_flow():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.button[0].click().run()
    assert len(at.session_state["agent"]["shortlist"]) == 10
    at.chat_input[0].set_value("add AWS").run()
    assert "AWS" in at.session_state["agent"]["requirements"]["must_have"]
    at.chat_input[0].set_value("screen and recommend").run()
    assert len(at.session_state["agent"]["decisions"]) == 10
    at.chat_input[0].set_value("done").run()
    assert at.session_state["finished"] and not at.exception
