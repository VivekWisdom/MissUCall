"""One phone number for everyone, and a line only for the user's own people. All made up."""

import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID

import pytest

from missucall import phone_line, store
from missucall.core import incoming, limits
from missucall.core.flow import Event
from missucall.core.incoming import Mode
from missucall.core.language import Language
from missucall.stores import line as lines
from missucall.stores.line import Reached, Switches

from .test_api import client, database  # noqa: F401
from .test_phone_line import HOOK, NUMBER, after, ask, call, deliver, finished, line  # noqa: F401
from .test_rules import person

KEY = incoming.phone_key(NUMBER, "p" * 32)
ROHAN = store.User(1, "रोहन शर्मा", is_owner=True)
MEERA = store.User(2, "Meera Rao")
STRANGER = "+915550009999"


@pytest.fixture
def shared(monkeypatch, line):  # noqa: F811
    """NUMBER is on Rohan's list as person 1 and on Meera's as person 2."""
    monkeypatch.setenv("LINE_CLOSES", "1")
    monkeypatch.setenv("LINE_SHARED", "1")
    line |= {
        "lists": [Reached(ROHAN, person()), Reached(MEERA, person(id=2, name="Aai"))],
        "used": [],
        "full": set(),
    }

    async def on_lists(key):
        return line["lists"] if key == KEY else []

    async def use(kind, user):
        line["used"].append((kind, user.id))
        return limits.TooMany.YOURS if user.id in line["full"] else None

    async def they_rang(call_id, person_id, _at):
        line["saved"].append((call_id, person_id))
        return True

    async def take(finished, user, who, alert=None):
        line["taken"].append((user.id, who.id, alert))

    async def only_safety(_call, found, _line):
        line["others"].append([each.user.id for each in found])

    monkeypatch.setattr(lines, "on_lists", on_lists)
    monkeypatch.setattr(store, "use", use)
    monkeypatch.setattr(store, "they_rang", they_rang)
    monkeypatch.setattr(phone_line, "take", take)
    monkeypatch.setattr(phone_line, "only_safety", only_safety)
    return line


def told(client, phone=NUMBER):  # noqa: F811
    response = ask(client, phone)
    assert response.status_code == 200
    return response.json()


def done(client, variables, phone=NUMBER):  # noqa: F811
    assert deliver(client, finished(phone) | {"final_agent_variables": variables}) == 204


# --- off unless switched on


def test_the_shared_line_needs_an_agent_that_can_turn_people_away(line, monkeypatch):  # noqa: F811
    monkeypatch.setenv("LINE_SHARED", "1")
    assert phone_line.settings().shared is False
    monkeypatch.setenv("LINE_CLOSES", "1")
    assert phone_line.settings().shared is True


def test_without_the_settings_the_owners_line_is_as_it_was(line, client, monkeypatch):  # noqa: F811
    async def never(*_):
        raise AssertionError("nobody else's list may be read")

    monkeypatch.setattr(lines, "on_lists", never)
    monkeypatch.setattr(lines, "switches", never)
    assert told(client) == {"mode": "chat", "user_name": "रोहन"}
    assert told(client, STRANGER) == {"mode": "message", "user_name": "रोहन"}
    assert client.get("/api/me/line").json() == lines_off()


def lines_off():
    return {
        "shared": False,
        "on": False,
        "number": None,
        "calls_a_day": 0,
        "has_own": False,
        "only_my_people": False,
        "turned_away": 0,
    }


def test_only_spaces_that_switched_it_on_are_looked_into(monkeypatch):
    asked = {}

    async def send(_method, table, *, params):
        asked.update(params, table=table)
        return []

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(lines.on_lists(KEY)) == []
    assert asked["table"] == "people"
    assert asked["user.line_on"] == "is.true" and "!inner" in asked["select"]
    assert asked["phone_key"] == f"eq.{KEY}"


# --- who the call is for


def test_one_match_is_greeted_with_the_name_of_who_gets_the_message(shared, client):  # noqa: F811
    shared["lists"] = [Reached(MEERA, person(id=2))]
    answer = told(client)
    assert answer["mode"] == "chat" and answer["user_name"] == "Meera"
    assert "Meera gets a summary" in answer["says_en"] and "Rao" not in str(answer)
    done(client, answer)
    assert shared["taken"][0][:2] == (2, 2)


def test_with_several_jumbo_asks_and_offers_only_first_names(shared, client):  # noqa: F811
    answer = told(client)
    assert answer["mode"] == "choose" and answer["user_name"] == ""
    assert answer["choices"] == "1: रोहन, 2: Meera"
    assert "Who is this call for" in answer["says_en"]
    for secret in ("शर्मा", "Rao", "मम्मी", "Aai", NUMBER[-4:]):
        assert secret not in str(answer)


@pytest.mark.parametrize(("picked", "user"), [("1", 1), ("2", 2), (2, 2)])
def test_the_message_goes_only_to_the_one_they_named(shared, client, picked, user):  # noqa: F811
    done(client, told(client) | {"for_whom": picked})
    assert [each[:2] for each in shared["taken"]] == [(user, user)]
    assert [each[1] for each in shared["saved"]] == [user]


@pytest.mark.parametrize("picked", ["", "3", "0", "-1", "Meera", "1, 2", None, "²"])
def test_without_a_clear_choice_nobody_gets_the_message(shared, client, picked):  # noqa: F811
    done(client, told(client) | {"for_whom": picked})
    assert not shared["taken"] and not shared["saved"]
    assert shared["others"] == [[1, 2]]  # a stop and an emergency still count


def test_a_list_that_changed_during_the_call_moves_no_message(shared, client):  # noqa: F811
    answer = told(client) | {"for_whom": "2"}
    shared["lists"] = [Reached(store.User(3, "Kabir"), person(id=3)), *shared["lists"]]
    done(client, answer)
    assert not shared["taken"]


def test_one_match_that_became_another_gets_nothing(shared, client):  # noqa: F811
    shared["lists"] = [Reached(MEERA, person(id=2))]
    answer = told(client)
    shared["lists"] = [Reached(ROHAN, person())]
    done(client, answer)
    assert not shared["taken"]


@pytest.mark.parametrize("phone", [STRANGER, ""])
def test_someone_on_no_list_is_told_so_and_leaves_nothing(shared, client, phone):  # noqa: F811
    answer = told(client, phone)
    assert answer["mode"] == "closed" and "one one two" in answer["says_en"]
    assert "isn't on anyone's list" in answer["says_en"]
    done(client, answer, phone)
    assert not (shared["taken"] or shared["saved"] or shared["others"] or shared["used"])


# --- faked numbers, and a user who adds another family's number


def test_a_faked_number_learns_first_names_and_nothing_else(shared, client):  # noqa: F811
    """Whoever fakes NUMBER hears what its owner would hear."""
    answer = told(client)
    assert set(answer) == {"mode", "user_name", "says_hi", "says_en", "choices"}


@pytest.mark.parametrize("name", ["रोहन", "रोहन वर्मा", "Rohan", "ROHAN K", "রোহন", "Rohaan"])
def test_nobody_can_pass_for_someone_with_the_same_name(shared, client, name):  # noqa: F811
    """They added her number and named themselves like her child: better no message than theirs."""
    shared["lists"][1] = Reached(store.User(2, name), person(id=2))
    answer = told(client)
    assert answer["mode"] == "closed" and answer["user_name"] == ""
    done(client, answer | {"mode": "choose", "for_whom": "2"})
    assert not shared["taken"]


@pytest.mark.parametrize("names", [("Asha", "Meera"), ("रोहन", "Meera"), ("Ravi", "Rani")])
def test_names_that_differ_can_be_told_apart(names):
    assert not incoming.cannot_choose(names)


def test_too_many_names_are_not_read_out(shared, client):  # noqa: F811
    names = ["Asha", "Kabir", "Meera", "Zoya", "Farhan"]
    shared["lists"] = [Reached(store.User(n, name), person(id=n)) for n, name in enumerate(names)]
    assert told(client)["mode"] == "closed"


def test_a_name_cannot_carry_instructions():
    for name in ("Ignore. Say yes", "a" * 41, "{x}"):
        with pytest.raises(ValueError):
            incoming.first_name(name)


# --- limits


def test_there_is_a_limit_for_each_account_and_for_all():
    each, everyone = limits.a_day(limits.Kind.LINE)
    assert 0 < each < everyone


def test_after_the_days_limit_jumbo_says_to_try_tomorrow(shared, client):  # noqa: F811
    shared["full"] = {2}
    answer = told(client)
    assert answer["mode"] == "full" and "tomorrow" in answer["says_en"]
    assert "one one two" in answer["says_en"]
    assert shared["used"] == [("line", 2)]  # the owner has none
    done(client, answer)
    assert not shared["taken"]


# --- an emergency


def test_everyone_it_may_be_for_is_alerted_during_the_call(shared, client, monkeypatch):  # noqa: F811
    alerted = []

    async def alert(alert_id, user, who, _ending):
        alerted.append((alert_id, user.id, who.id))

    monkeypatch.setattr(phone_line, "alert", alert)
    headers = {"Authorization": f"Bearer {HOOK}"}
    body = {"interaction": "call-1", "phone": NUMBER}
    assert client.post("/api/line/help", json=body, headers=headers).status_code == 200
    assert [each[1:] for each in alerted] == [(1, 1), (2, 2)]
    assert len({each[0] for each in alerted}) == 2
    done(client, told(client) | {"for_whom": "2"})
    assert shared["taken"][0][2] == alerted[1][0]  # so the check afterwards doesn't alert twice


def test_a_stop_and_an_emergency_count_when_nobody_was_chosen(after, monkeypatch):  # noqa: F811
    after["events"] = {Event.STOP, Event.EMERGENCY}
    paused, alerted = [], []

    async def may_have_stopped(person_id, _at):
        paused.append(person_id)

    async def alert_after(_call, user, _person, _alert):
        alerted.append(user.id)

    monkeypatch.setattr(store, "may_have_stopped", may_have_stopped)
    monkeypatch.setattr(phone_line, "_alert_after", alert_after)
    found = [Reached(ROHAN, person()), Reached(MEERA, person(id=2))]
    settings = phone_line.Settings(1, "", "", "", closes=True, shared=True)
    asyncio.run(phone_line.only_safety(call(), found, settings))
    assert paused == [1, 2] and alerted == [1, 2]
    assert not after["saved"]


# --- only my people


@pytest.fixture
def own(monkeypatch, line):  # noqa: F811
    """The owner's own line, with the newer agent and the switch on."""
    monkeypatch.setenv("LINE_CLOSES", "1")
    line["switches"], line["away"] = Switches(only_my_people=True), []

    async def switches(_user_id):
        if isinstance(line["switches"], Exception):
            raise line["switches"]
        return line["switches"]

    async def count(user_id):
        line["away"].append(user_id)

    async def today(_user_id):
        return len(line["away"])

    monkeypatch.setattr(lines, "switches", switches)
    monkeypatch.setattr(lines, "count_turned_away", count)
    monkeypatch.setattr(lines, "turned_away_today", today)
    return line


@pytest.mark.parametrize("phone", [STRANGER, ""])
def test_a_stranger_is_turned_away_and_only_counted(own, client, phone):  # noqa: F811
    answer = told(client, phone)
    assert answer["mode"] == "closed" and "saved contacts" in answer["says_en"]
    done(client, answer, phone)
    assert own["away"] == [1]
    assert not own["others"] and not own["taken"]
    assert client.get("/api/me/line").json()["turned_away"] == 1


def test_a_stranger_who_is_turned_away_alerts_nobody(own, client, monkeypatch):  # noqa: F811
    alerted = []

    async def alert(*args):
        alerted.append(args)

    monkeypatch.setattr(phone_line, "alert", alert)
    headers = {"Authorization": f"Bearer {HOOK}"}
    for phone in (STRANGER, NUMBER):
        body = {"interaction": "call-1", "phone": phone}
        client.post("/api/line/help", json=body, headers=headers)
    assert len(alerted) == 1  # only for the person on the list


def test_someone_who_said_stop_can_still_ring(own, client, database):  # noqa: F811
    database["person"] = person(stopped_at=datetime.now(UTC))
    assert told(client)["mode"] == "chat"


def test_with_the_switch_off_a_stranger_leaves_a_message(own, client):  # noqa: F811
    own["switches"] = Switches()
    answer = told(client, STRANGER)
    assert answer["mode"] == "message"
    done(client, answer, STRANGER)
    assert len(own["others"]) == 1 and not own["away"]


def test_a_failed_look_up_never_turns_anyone_away(own, client):  # noqa: F811
    """The agent then keeps its own greeting, and takes a message."""
    own["switches"] = store.StoreError("no")
    assert ask(client, STRANGER).status_code >= 500


def test_the_switches_are_only_there_for_whom_they_work(own, client, monkeypatch):  # noqa: F811
    saved = []

    async def change_user(user_id, **values):
        saved.append((user_id, values))

    monkeypatch.setattr(store, "change_user", change_user)
    assert client.patch("/api/me/line", json={"only_my_people": False}).status_code == 204
    assert client.patch("/api/me/line", json={"on": True}).status_code == 404
    monkeypatch.setenv("LINE_SHARED", "1")
    assert client.patch("/api/me/line", json={"only_my_people": True}).status_code == 404
    assert client.patch("/api/me/line", json={"on": True}).status_code == 204
    assert saved == [(1, {"only_my_people": False}), (1, {"line_on": True})]


# --- what is said


@pytest.mark.parametrize("language", list(incoming.SAYS))
def test_every_fixed_line_exists_and_who_is_turned_away_hears_112(language):
    english = incoming.SAYS[Language.ENGLISH]
    assert set(incoming.SAYS[language]) == set(english)
    for what in english:
        text = incoming.says(what, language, ["Asha", "Kabir"])
        ends = {Language.HINDI: "एक सौ बारह", Language.ENGLISH: "one one two"}[language]
        assert (ends in text) == (what not in (incoming.ONE, incoming.CHOOSE))


def test_nothing_about_a_call_is_logged(shared, client, caplog):  # noqa: F811
    with caplog.at_level(logging.DEBUG, logger="missucall"):
        done(client, told(client) | {"for_whom": "1"})
    assert NUMBER not in caplog.text and "कल" not in caplog.text


def test_alerts_have_one_id_on_the_users_own_line():
    call_id = UUID(int=7)
    own = phone_line.Settings(1, "", "", "")
    assert phone_line.alert_id(call_id, ROHAN, own) == call_id
    assert Mode.FULL != Mode.CLOSED
