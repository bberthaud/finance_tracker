"""Tests du rafraîchissement Notion automatique à l'ouverture (hors AppTest)."""

from contextlib import contextmanager

import pytest

import app


class FakeSessionState(dict):
    """Dict qui accepte aussi l'accès attribut, comme st.session_state."""

    def __getattr__(self, name: str):
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def __setattr__(self, name: str, value) -> None:
        self[name] = value


@pytest.fixture
def streamlit_session(monkeypatch):
    state = FakeSessionState()
    monkeypatch.setattr(app.st, "session_state", state)

    @contextmanager
    def spinner(_message):
        yield

    monkeypatch.setattr(app.st, "spinner", spinner)
    clears: list[int] = []
    monkeypatch.setattr(app.st.cache_data, "clear", lambda: clears.append(1))
    return state, clears


def test_auto_refresh_une_fois_par_session(streamlit_session, monkeypatch):
    state, clears = streamlit_session
    monkeypatch.setattr(app, "is_demo_mode", lambda: False)
    reloads: list[int] = []
    monkeypatch.setattr(app, "reload_from_notion", lambda: reloads.append(1))

    app.maybe_auto_refresh_from_notion()
    app.maybe_auto_refresh_from_notion()

    assert reloads == [1]
    assert clears == [1]
    assert state[app.NOTION_AUTO_REFRESHED_KEY] is True


def test_auto_refresh_ignore_en_demo(streamlit_session, monkeypatch):
    monkeypatch.setattr(app, "is_demo_mode", lambda: True)
    reloads: list[int] = []
    monkeypatch.setattr(app, "reload_from_notion", lambda: reloads.append(1))

    app.maybe_auto_refresh_from_notion()

    assert reloads == []


def test_auto_refresh_echec_garde_le_fallback_drive(streamlit_session, monkeypatch):
    state, clears = streamlit_session
    monkeypatch.setattr(app, "is_demo_mode", lambda: False)

    def boom():
        raise RuntimeError("notion down")

    monkeypatch.setattr(app, "reload_from_notion", boom)

    app.maybe_auto_refresh_from_notion()

    assert state[app.NOTION_AUTO_REFRESHED_KEY] is True
    assert clears == []
    assert state["drive_message"]["type"] == "error"
    assert "notion down" in state["drive_message"]["message"]
