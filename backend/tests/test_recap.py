"""Private things and mood: what reaches the user, and what never does."""

import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from missucall.core import recap
from missucall.core.language import Language
from missucall.core.recap import Kind, Mood, Note
from missucall.sarvam import recap as writer

NOW = datetime(2026, 12, 25, 18, 30, tzinfo=ZoneInfo("Asia/Kolkata"))
TALK = ["आज मंदिर गई थी, बहुत अच्छा लगा वहाँ जाकर।", "घर में पैसों की दिक्कत है, ये रोहन को मत बताना।"]
SECRET, PUBLIC = "Has money trouble at home.", "Went to the temple today."


def yes_no(value):
    return {"noul": value}


def choice(name, probability=0.95):
    return {"choice": name, "probabilities": {name: probability}}


def chat(mood="okay", probability=0.95, asked_privacy=0.02):
    return {"mood": choice(mood, probability), "asked_privacy": yes_no(asked_privacy)}


def write(monkeypatch, *, private=0.9, asked=0.95, subjects=("money",), flagged=True, **options):
    """Run the whole recap with made-up model answers. Records what the question writer sees."""
    seen = []

    async def _write(_sarvam, _system, text, schema=None):
        if schema is None:
            seen.append(text)
            return {"text": "Ask how the temple visit went."}
        if schema is writer._LOOK:
            return {"private": options.get("look", True)}
        return {
            "private_subjects": list(subjects),
            "avoid": [],
            "notes": [
                {"kind": "fact", "text": SECRET, "private": flagged},
                {"kind": "story", "text": PUBLIC, "private": False},
            ],
            "call_back": {"days_from_now": None, "hour": None},
        }

    async def ask_safely(_timeout, _sarvam, questions, _state):
        if "mood" in questions:
            return options.get("chat", chat("low", asked_privacy=asked))
        if "grounded" in questions:
            return {"grounded": yes_no(0.9)}
        if options.get("checks_fail"):
            return None
        if "avoid_note_1" in questions:
            return {"note_1": choice("low"), "note_2": choice("okay")}
        if "reveal" in questions["note_1"]["instructions"]:
            return {"note_1": yes_no(private), "note_2": yes_no(0.02)}
        kept = {"keep_note_1": yes_no(options.get("keep", 0.9)), "keep_note_2": yes_no(0.1)}
        return {"note_1": yes_no(0.95), "note_2": yes_no(0.95)} | kept

    monkeypatch.setattr(writer, "_write", _write)
    monkeypatch.setattr(writer.prism, "ask_safely", ask_safely)
    turns = [writer.Turn(True, line) for line in options.get("said", TALK)]
    talk = writer.Talk("रोहन", "मम्मी", turns, NOW, Language.HINDI, mood=options.get("mood", True))
    return asyncio.run(writer.write(None, talk)), " ".join(seen)


def everything(found) -> str:
    return " ".join([*(n.text for n in found.notes), found.mood.reason, found.question or ""])


@pytest.mark.parametrize(
    ("flagged", "private"), [(True, 0.9), (True, 0.0), (False, 0.9), (False, 0.06)]
)
def test_either_model_can_keep_a_note_private(monkeypatch, flagged, private):
    found, seen_by_question_writer = write(monkeypatch, flagged=flagged, private=private)
    assert "money" not in everything(found)
    assert "money" not in seen_by_question_writer
    assert [note.text for note in found.notes] == [PUBLIC]


def test_a_secret_missing_from_the_list_is_still_kept(monkeypatch):
    """105B listed something else, so only the question about the chat itself can find it."""
    options = {"flagged": False, "private": 0.0, "subjects": ("a surprise",)}
    assert [note.text for note in write(monkeypatch, **options)[0].notes] == [PUBLIC]
    assert [note.text for note in write(monkeypatch, **options, asked=0.4)[0].notes] == [PUBLIC]


@pytest.mark.parametrize(
    ("answers", "shared"),
    [
        ({"look": False, "private": 0.0, "keep": 0.1}, True),  # news said beside a secret
        ({"look": True, "private": 0.0, "keep": 0.1}, False),
        ({"look": False, "private": 0.06, "keep": 0.1}, False),
        ({"look": False, "private": 0.0, "keep": 0.5}, False),
    ],
)
def test_a_note_marked_by_mistake_needs_every_check_to_be_shared(monkeypatch, answers, shared):
    found, _ = write(monkeypatch, subjects=("a surprise",), **answers)
    assert (SECRET in [note.text for note in found.notes]) is shared


def test_a_marked_note_is_looked_at_by_itself(monkeypatch):
    looked = []

    async def _write(_sarvam, _system, text, _schema):
        looked.append(text)
        if PUBLIC in text:
            raise writer.RecapError
        return {"private": False}

    monkeypatch.setattr(writer, "_write", _write)
    raw = [{"text": SECRET, "private": True}, {"text": PUBLIC, "private": True}]
    found = asyncio.run(writer._look_again(None, ["a surprise"], raw))
    assert [note["private"] for note in found] == [False, True]  # no answer: it stays private
    assert not any(SECRET in text and PUBLIC in text for text in looked)
    assert not any(line in text for text in looked for line in TALK)
    assert asyncio.run(writer._look_again(None, [], raw)) == raw


def test_a_private_reason_is_not_given_away_by_the_mood(monkeypatch):
    found, _ = write(monkeypatch)
    assert found.mood.level is Mood.LOW
    assert found.mood.reason == "They'd like to tell you themselves."


def test_nothing_is_shared_when_we_cannot_tell_what_is_private(monkeypatch):
    found, _ = write(monkeypatch, subjects=(), flagged=False)
    assert found.notes == ()
    assert found.question is None


def test_nothing_is_shared_when_the_checks_fail(monkeypatch):
    assert write(monkeypatch, checks_fail=True)[0].notes == ()
    assert write(monkeypatch, chat=None)[0].notes == ()


def test_no_mood_when_it_is_turned_off(monkeypatch):
    assert write(monkeypatch, mood=False)[0].mood is None


def test_too_few_words_never_get_a_mood_or_a_question(monkeypatch):
    found, _ = write(monkeypatch, said=["ठीक।", "कुछ नहीं।"])
    assert found.mood.level is Mood.NOT_SURE
    assert (found.notes, found.question) == ((), None)


# --- mood

SHARED = [Note(Kind.FACT, "Not sleeping well.", Mood.LOW), Note(Kind.STORY, "Made kadhi.")]


def test_a_mood_always_comes_with_its_reason():
    found = recap.mood_note(chat("low"), SHARED, kept_private=False)
    assert (found.level, found.reason) == (Mood.LOW, "Not sleeping well.")
    # Low, but nothing they shared explains it, and nothing was kept private.
    found = recap.mood_note(chat("low"), SHARED[1:], kept_private=False)
    assert found.level is Mood.NOT_SURE


def test_an_unsure_mood_is_never_guessed():
    for answers in (chat("low", 0.45), chat("not_sure"), None):
        assert recap.mood_note(answers, SHARED, kept_private=False).level is Mood.NOT_SURE


def test_the_reason_never_sounds_like_a_diagnosis():
    ill = [Note(Kind.FACT, "Feels depressed since the move.", Mood.LOW)]
    found = recap.mood_note(chat("low"), ill, kept_private=False)
    assert found.level is Mood.LOW
    assert "depress" not in found.reason.lower()


def test_what_to_avoid_is_never_a_reason():
    avoid = [Note(Kind.AVOID, "Doesn't want to talk about the old job.", Mood.LOW)]
    assert recap.mood_note(chat("low"), avoid, kept_private=False).level is Mood.NOT_SURE


def test_a_trend_needs_three_calls():
    low, okay, bright, not_sure = Mood.LOW, Mood.OKAY, Mood.BRIGHT, Mood.NOT_SURE
    assert recap.trend([low, okay]) == []
    assert recap.trend([low, not_sure, okay]) == []
    assert recap.trend([low, okay, bright]) == [bright, okay, low]


def test_two_low_calls_in_a_row_suggest_calling_today():
    assert recap.should_call_today([Mood.LOW, Mood.LOW, Mood.BRIGHT])
    assert not recap.should_call_today([Mood.LOW, Mood.OKAY, Mood.LOW])
    assert not recap.should_call_today([Mood.LOW])


# --- the next call


@pytest.mark.parametrize(
    ("days", "hour", "expected"),
    [
        (None, None, "26 18:00"),  # same time tomorrow
        (None, 19, "25 19:00"),
        (None, 10, "26 10:00"),  # 10 AM has passed today
        (0, 10, "26 10:00"),
        (1, 10, "26 10:00"),
        (2, None, "27 18:00"),
        (0, 23, "25 19:00"),  # calling hours end at 8 PM
        (1, 4, "26 09:00"),
        (-3, 99, "26 18:00"),
    ],
)
def test_the_suggested_time_is_in_the_future_and_in_calling_hours(days, hour, expected):
    assert f"{recap.next_call(NOW, days, hour):%d %H:%M}" == expected


def test_only_a_plain_question_is_shown():
    assert recap.is_question("Ask how the temple visit went.")
    assert not recap.is_question("Rephrase the following instruction:\nAsk how it went.")
    assert not recap.is_question("Ask whether the depression is better.")


KNOWN = ["The marigolds on the balcony have finally bloomed.", "Knee hurts on the stairs."]


def test_old_news_is_not_reported_as_new():
    """Seen in a real run: the AI mentioned the marigolds, and the recap said they had."""
    assert recap.is_old("The marigolds on the balcony have finally bloomed", KNOWN)
    assert recap.is_old("The marigolds are in bloom.", KNOWN, {"noul": 0.9})


def test_an_update_to_old_news_is_kept():
    assert not recap.is_old("Knee is fine now.", KNOWN, {"noul": 0.1})
    assert not recap.is_old("Knee is fine now.", KNOWN, None)


@pytest.mark.parametrize(
    ("said", "expected"),
    [({"days_from_now": None, "hour": None}, NOW), ({"days_from_now": 1, "hour": 18}, None)],
)
def test_after_they_rang_call_back_today_unless_they_gave_a_time(monkeypatch, said, expected):
    async def notes(_sarvam, _talk):
        return {"notes": [], "private_subjects": [], "call_back": said}

    async def no_answers(*_):
        return None

    monkeypatch.setattr(writer, "_notes", notes)
    monkeypatch.setattr(writer.prism, "ask_safely", no_answers)
    turns = [writer.Turn(True, "एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह")]
    talk = writer.Talk("रोहन", "मम्मी", turns, NOW, Language.HINDI, mood=False, rang=True)
    found = asyncio.run(writer.write(None, talk))
    assert found.suggested_at == (expected or NOW.replace(day=26, hour=18, minute=0))
