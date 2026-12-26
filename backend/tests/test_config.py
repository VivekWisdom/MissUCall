"""What differs between a computer and the public site."""

from missucall import config, notify
from missucall.api import ring_out
from missucall.api.app import app_link


def test_a_local_worker_never_answers_calls_from_the_public_site(monkeypatch):
    monkeypatch.setattr(config, "HOSTED", True)
    live = config.agent_name()
    monkeypatch.setattr(config, "HOSTED", False)
    assert config.agent_name() != live


def test_the_hidden_names_stay_when_the_product_name_changes(monkeypatch):
    # Vercel and LiveKit are deployed apart. If only one of them had a new name, no call gets the AI.
    monkeypatch.setattr(config, "_app", lambda: {"id": "missucall", "name": "Another Name"})
    monkeypatch.setattr(config, "HOSTED", True)
    assert config.agent_name() == "missucall-call"
    monkeypatch.setattr(config, "HOSTED", False)
    assert config.agent_name() == "missucall-call-local"
    assert app_link(code="x") == "missucall://signed-in?code=x"


def test_the_id_never_changes():
    assert config.app_id() == "missucall"


def test_what_has_no_visitor_uses_the_main_address():
    assert config.app_site() == "https://www.elefonto.com"  # no slash at the end: paths follow
    assert notify.SITE == config.app_site()
    assert ring_out.WEBHOOK == "https://www.elefonto.com/api/line/rang"


def test_nobody_is_the_owner_by_default_on_a_host(monkeypatch):
    monkeypatch.setenv("LOCAL_OWNER", "1")
    monkeypatch.setattr(config, "HOSTED", False)
    assert config.local_owner()
    monkeypatch.setattr(config, "HOSTED", True)
    assert not config.local_owner()
