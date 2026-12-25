"""What differs between a computer and the public site."""

from missucall import config


def test_a_local_worker_never_answers_calls_from_the_public_site(monkeypatch):
    monkeypatch.setattr(config, "HOSTED", True)
    live = config.agent_name()
    monkeypatch.setattr(config, "HOSTED", False)
    assert config.agent_name() != live


def test_nobody_is_the_owner_by_default_on_a_host(monkeypatch):
    monkeypatch.setenv("LOCAL_OWNER", "1")
    monkeypatch.setattr(config, "HOSTED", False)
    assert config.local_owner()
    monkeypatch.setattr(config, "HOSTED", True)
    assert not config.local_owner()
