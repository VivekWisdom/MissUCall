"""The thread: a bead for each day they really talked, and nothing else on it."""

import asyncio
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import pytest

from missucall import store
from missucall.core.thread import Bead, beads

from .test_api import client, database  # noqa: F401
from .test_rules import person

INDIA = ZoneInfo("Asia/Kolkata")


def at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=INDIA)


def test_one_bead_a_day_oldest_first():
    talks = [at(20, 18), at(13, 9), at(13, 19)]
    assert beads(talks, [], INDIA) == [Bead(date(2026, 12, 13)), Bead(date(2026, 12, 20))]


def test_missed_days_take_nothing_away():
    before = beads([at(1, 10), at(2, 10)], [], INDIA)
    assert beads([at(1, 10), at(2, 10), at(25, 10)], [], INDIA)[:2] == before


def test_the_day_is_on_the_users_clock():
    late = datetime(2026, 12, 13, 20, 0, tzinfo=UTC)  # already the 14th in India
    assert beads([late], [], INDIA) == [Bead(date(2026, 12, 14))]
    assert beads([late], [], ZoneInfo("America/New_York")) == [Bead(date(2026, 12, 13))]


@pytest.mark.parametrize(
    ("when", "shown"),
    [
        (at(13, 19, 30), True),
        (at(13, 8), True),  # kept that morning, before they talked
        (at(14, 0, 20), True),  # just after midnight, still about the talk
        (at(14, 9), False),  # the next morning
        (at(12, 9), False),
    ],
)
def test_a_line_is_on_the_bead_of_its_talk(when, shown):
    [bead] = beads([at(13, 19)], [(when, "Marbles!")], INDIA)
    assert bead.lines == (("Marbles!",) if shown else ())


@pytest.fixture
def talked(monkeypatch, database):  # noqa: F811
    database["person"] = person()
    talks, kept = [at(13, 19)], [store.Moment(1, "Marbles!", at(13, 20))]

    async def every_talk_of(_person_id):
        return talks

    async def moments_of(_person_id):
        return kept

    monkeypatch.setattr(store, "every_talk_of", every_talk_of)
    monkeypatch.setattr(store, "moments_of", moments_of)
    return talks, kept


def read(client):  # noqa: F811
    return client.get("/api/people/1/thread?timezone=Asia/Kolkata")


def test_the_api_gives_only_days_and_kept_lines(client, talked):  # noqa: F811
    talked[1].append(store.Moment(2, "A whole letter", at(13, 20), is_letter=True))
    assert read(client).json() == [{"date": "2026-12-13", "lines": ["Marbles!"]}]


def test_the_practice_person_has_no_beads(client, talked, database):  # noqa: F811
    database["person"] = person(is_practice=True)
    assert read(client).json() == []


def test_someone_elses_thread_cannot_be_read(client, talked):  # noqa: F811
    assert client.get("/api/people/99/thread?timezone=Asia/Kolkata").status_code == 404


def test_every_talk_is_asked_for_not_only_this_months(monkeypatch):
    asked = {}

    async def send(_method, table, params):
        asked.update(params, table=table)
        return [{"talked_at": "2026-12-13T13:30:00+00:00"}]

    monkeypatch.setattr(store, "_send", send)
    assert asyncio.run(store.every_talk_of(4)) == [datetime(2026, 12, 13, 13, 30, tzinfo=UTC)]
    assert asked["table"] == "talks" and asked["person_id"] == "eq.4"
    assert "talked_at" not in asked
