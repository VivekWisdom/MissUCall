"""The calendar: what shows on which day, and what is understood from speech."""

import json
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from missucall.core import reminders
from missucall.core.reminders import Kind, Reminder, Repeat
from missucall.core.today import PastCall

from .test_rules import person

INDIA = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 12, 26, 11, 0, tzinfo=INDIA)  # a Saturday
TODAY = NOW.date()
LINK = "https://example.app/ring?person=1"
MADE = datetime(2026, 12, 20, 9, 0, tzinfo=UTC)


def reminder(**changes) -> Reminder:
    values = {
        "id": 1,
        "person_id": 1,
        "on_date": TODAY,
        "at_time": time(18),
        "timezone": "Asia/Kolkata",
        "note": None,
        "repeat": None,
        "set_at": MADE,
    }
    return Reminder(**(values | changes))


def talked(*when: int) -> str:
    return datetime(2026, 12, *when, tzinfo=INDIA).isoformat()


def ahead(people, mine=(), now=NOW):
    return reminders.coming([(one, ()) for one in people], mine, now, INDIA)


# --- the rules that must hold


def test_someone_who_asked_for_calls_to_stop_is_never_in_the_calendar():
    stopped = person(stopped_at="2026-12-02T10:00:00+00:00")
    call = PastCall(NOW, "busy", "call me at seven", NOW + timedelta(hours=8), None, None)
    assert reminders.coming([(stopped, [call])], [reminder()], NOW, INDIA) == []


@pytest.mark.parametrize(("at", "outside"), [(8, True), (9, False), (19, False), (20, True)])
def test_a_reminder_outside_calling_hours_says_so(at, outside):
    [entry] = ahead([person()], [reminder(at_time=time(at))])
    assert entry.outside_hours is outside


def test_calling_hours_are_theirs_and_not_the_users():
    far = person(timezone="America/New_York")  # 10 in the evening in India is 11:30 AM there
    assert ahead([far], [reminder(at_time=time(22))])[0].outside_hours is False
    assert ahead([far], [reminder(at_time=time(11))])[0].outside_hours is True


# --- which day


def test_a_missed_one_moves_to_today_and_a_talk_settles_it():
    old = reminder(on_date=TODAY - timedelta(days=3))
    assert reminders.next_day(old, person(), NOW) == TODAY
    assert reminders.next_day(old, person(last_talked_at=talked(22)), NOW) == TODAY  # before it
    assert reminders.next_day(old, person(last_talked_at=talked(24)), NOW) is None


def test_one_made_or_changed_after_a_talk_today_still_shows():
    again = reminder(set_at=NOW)
    assert reminders.next_day(again, person(last_talked_at=talked(26, 9)), NOW) == TODAY


@pytest.mark.parametrize(
    ("repeat", "first", "last_talk", "expected"),
    [
        (Repeat.DAILY, 20, None, 26),
        (Repeat.DAILY, 20, (26, 9), 27),  # today is done
        (Repeat.DAILY, 30, None, 30),
        (Repeat.WEEKLY, 20, None, 27),  # Sundays
        (Repeat.WEEKLY, 19, None, 26),
        (Repeat.WEEKLY, 19, (26, 9), None),  # done today, so a week later: 2 January
        (Repeat.WEEKLY, 20, (24, 9), 27),  # a talk in between changes nothing
    ],
)
def test_a_repeated_one_shows_on_its_next_day(repeat, first, last_talk, expected):
    who = person(last_talked_at=last_talk and talked(*last_talk))
    found = reminders.next_day(reminder(repeat=repeat, on_date=date(2026, 12, first)), who, NOW)
    assert found == (date(2026, 12, expected) if expected else date(2027, 1, 2))


def test_a_plan_replaces_our_guess_but_not_a_time_they_asked_for():
    who = person(last_talked_at=talked(24), every_days=7)
    assert [(e.kind, e.day.day) for e in ahead([who])] == [(Kind.SUGGESTED, 31)]
    planned = [reminder(on_date=date(2026, 12, 28))]
    assert [e.kind for e in ahead([who], planned)] == [Kind.REMINDER]
    asked = PastCall(NOW, "busy", "seven", datetime(2026, 12, 29, 19, tzinfo=INDIA), None, None)
    found = reminders.coming([(who, [asked])], planned, NOW, INDIA)
    assert [(e.kind, e.day.day, e.at) for e in found] == [
        (Kind.REMINDER, 28, time(18)),
        (Kind.ASKED, 29, time(19)),
    ]


def test_the_practice_person_is_suggested_only_while_alone():
    practice, real = person(is_practice=True), person(id=2, last_talked_at=talked(24))
    assert [e.person.id for e in ahead([practice])] == [1]
    assert [e.person.id for e in ahead([practice, real])] == [2]
    assert [e.person.id for e in ahead([practice, real], [reminder()])] == [1, 2]


def test_today_shows_only_the_users_own_for_today():
    mine = [reminder(), reminder(id=2, on_date=TODAY + timedelta(days=1))]
    found = reminders.due_today(ahead([person()], mine), NOW)
    assert [one.reminder.id for one in found] == [1]


# --- said aloud

PEOPLE = [person(), person(id=5, name="Nani"), person(id=7, name="Ravi")]


def heard(people=PEOPLE, **said):
    form = {"person": 1, "date": "2026-12-27", "time": "18:00", "part_of_day": None}
    form |= {"repeat": None, "note": None} | said
    return reminders.read_form(json.dumps(form), people, NOW.replace(tzinfo=None))


def test_a_spoken_reminder_fills_the_form():
    found = heard(person=2, time="18:45", part_of_day="evening", note="  घुटने का   हाल ")
    assert found == reminders.Draft(5, date(2026, 12, 27), time(18, 45), None, "घुटने का हाल")


@pytest.mark.parametrize("number", [None, 0, 4, -1, "2", 2.0, True])
def test_an_unknown_name_is_never_guessed(number):
    assert heard(person=number).person_id is None


def test_two_people_with_one_name_are_asked_about():
    twins = [person(id=1, name="Geeta"), person(id=2, name="geeta"), person(id=3, name="Ravi")]
    assert heard(twins, person=1).person_id is None
    assert heard(twins, person=3).person_id == 3


@pytest.mark.parametrize("day", ["2026-12-25", "2028-01-01", "tomorrow", "2026-02-30", 5, None])
def test_an_impossible_day_is_left_for_the_user(day):
    assert heard(date=day, time=None).on_date is None


@pytest.mark.parametrize(
    ("said", "part", "expected"),
    [
        ("06:00", "evening", time(18)),
        ("06:00", None, time(18)),  # nobody plans a call for six in the morning
        ("06:00", "morning", time(6)),
        ("10:30", None, time(10, 30)),
        (None, "evening", time(18)),
        ("09:00", "night", time(21)),
        ("25:00", None, None),
        ("7 PM", None, None),
        (None, None, None),
    ],
)
def test_the_time_is_checked(said, part, expected):
    assert heard(time=said, part_of_day=part).at_time == expected


def test_a_time_without_a_day_means_the_next_time_it_is():
    assert heard(date=None, time="18:00").on_date == TODAY
    assert heard(date=None, time="10:00").on_date == TODAY + timedelta(days=1)
    assert heard(date=None, time=None, repeat="daily").on_date == TODAY
    assert heard(date=None, time="18:00", repeat="weekly").on_date is None  # which weekday?


@pytest.mark.parametrize("answer", [None, "", "sorry", "[]", "3", '{"person": {}}'])
def test_a_broken_answer_leaves_an_empty_form(answer):
    assert reminders.read_form(answer, PEOPLE, NOW.replace(tzinfo=None)) == reminders.Draft()


# --- the phone's own calendar


def test_the_calendar_file_rings_at_the_time_on_the_phone():
    made = reminders.calendar_file(
        reminder(note="Ask about the knee, please", repeat=Repeat.WEEKLY), person(), "App", LINK
    )
    lines = made.split("\r\n")
    assert "DTSTART:20261226T180000" in lines  # no zone: it follows the phone
    assert "SUMMARY:📞 मम्मी" in lines
    # In the text too, because some calendars don't show the address of an event.
    assert f"DESCRIPTION:Ask about the knee\\, please\\n{LINK}" in made.replace("\r\n ", "")
    assert f"URL:{LINK}" in lines
    assert "RRULE:FREQ=WEEKLY" in lines
    assert "TRIGGER:PT0M" in lines


def test_nothing_in_a_note_can_add_lines_to_the_file():
    note = reminders.clean_note("a\r\nBEGIN:VEVENT\r\n" + "ध" * 300)
    made = reminders.calendar_file(reminder(note=note, at_time=None), person(), "App", LINK)
    assert made.count("\r\nBEGIN:VEVENT\r\n") == 1
    assert all(len(line.encode()) <= 75 for line in made.split("\r\n"))
    assert "DTSTART;VALUE=DATE:20261226" in made


# --- the same time next week

SAT_6PM = datetime(2026, 12, 26, 18, 7, 31, tzinfo=INDIA)


def next_week(them, *mine, now=SAT_6PM, zone=INDIA):
    found = reminders.same_time_next_week(them, mine, now, zone)
    return found and (found.day.isoformat(), f"{found.at:%H:%M}", found.moved)


def times(*usual, away=()):
    return {
        "usual": [{"days": list(days), "from": start, "to": end} for days, start, end in usual],
        "once": [],
        "away": [{"from": first, "to": last} for first, last in away],
    }


def test_the_offer_is_when_the_talk_began_a_week_later():
    long_talk = SAT_6PM + timedelta(minutes=50)
    them = person(last_talked_at=SAT_6PM.isoformat())
    assert next_week(them, now=long_talk) == ("2027-01-02", "18:00", False)
    # The talk may not be saved yet, and one from another day says nothing.
    assert next_week(person()) == ("2027-01-02", "18:00", False)
    assert next_week(person(last_talked_at=talked(20))) == ("2027-01-02", "18:00", False)


def test_no_offer_to_the_practice_person_after_a_stop_or_beside_a_repeated_one():
    assert next_week(person(is_practice=True)) is None
    assert next_week(person(stopped_at="2026-12-02T10:00:00+00:00")) is None
    for repeat in Repeat:
        assert next_week(person(), reminder(repeat=repeat)) is None
    assert next_week(person(), reminder(repeat=repeat, person_id=2))
    assert next_week(person(), reminder())  # once only


@pytest.mark.parametrize(
    ("usual", "wanted"),
    [
        ([((5,), "17:00", "19:00")], ("2027-01-02", "18:00", False)),  # it suits them
        ([((5,), "10:00", "12:00")], ("2027-01-02", "11:45", True)),  # earlier that day
        ([((6,), "17:00", "19:00")], ("2027-01-03", "18:00", True)),  # the day after
        ([((4,), "17:00", "19:00"), ((1,), "18:00", "19:00")], ("2027-01-01", "18:00", True)),
        ([((2,), "19:00", "19:10")], ("2026-12-30", "19:00", True)),  # a very short one
    ],
)
def test_a_time_that_does_not_suit_them_moves_to_the_nearest_that_does(usual, wanted):
    assert next_week(person(availability=times(*usual))) == wanted


def test_their_good_times_are_on_their_clock_and_the_offer_on_the_users():
    # Six in the evening in India is 12:30 in London, where only the evening suits them.
    them = person(timezone="Europe/London", availability=times(((5,), "17:00", "19:00")))
    assert next_week(them) == ("2027-01-02", "22:30", True)


def test_the_clock_stays_the_same_when_the_clocks_change():
    london = ZoneInfo("Europe/London")
    before = datetime(2027, 3, 24, 18, 0, tzinfo=london)  # clocks go forward on the 28th
    them = person(timezone="Europe/London")
    assert next_week(them, now=before, zone=london) == ("2027-03-31", "18:00", False)


def test_the_first_one_waits_until_they_are_back():
    away = times(away=[("2026-12-30", "2027-01-10")])
    assert next_week(person(availability=away)) == ("2027-01-16", "18:00", False)
    gone = times(away=[("2026-12-30", "2027-06-10")])
    assert next_week(person(availability=gone)) is None


def test_a_talk_just_before_saving_does_not_settle_the_first_one():
    """Otherwise the new reminder would begin a week late, or never show."""
    them = person(last_talked_at=SAT_6PM.isoformat())
    made = SAT_6PM + timedelta(minutes=10)
    new = reminder(on_date=date(2027, 1, 2), repeat=Repeat.WEEKLY, set_at=made)
    assert reminders.next_day(new, them, made) == date(2027, 1, 2)
