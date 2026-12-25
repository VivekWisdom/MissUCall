"""What the user reads after a call, in their own language."""

import asyncio
import json
import re
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import pytest

from missucall import store
from missucall.api import app as module
from missucall.core import limits, recap, samples, today, translation
from missucall.core.language import Language
from missucall.core.today import PastCall, Reason
from missucall.core.words.samples import ENGLISH, SAMPLES
from missucall.rooms import CallStatus
from missucall.sarvam import translate

from .test_rules import NOON, person

OTHERS = [language for language in Language if language is not Language.ENGLISH]
SURE = {"noul": 0.97}
TEMPLE, GEETHA = "Went to the temple this morning.", "Sister Geetha is coming tomorrow."
IN_TAMIL = {
    TEMPLE: "இன்னைக்கு காலையில கோவிலுக்குப் போனாங்க.",
    GEETHA: "தங்கச்சி கீதா நாளைக்கு வர்றாங்க.",
    "Ask how the visit went.": "எப்படி இருந்ததுன்னு கேளுங்க.",
    "शाम को सात बजे": "சாயங்காலம் ஏழு மணிக்கு",
}


def row(**changes) -> dict:
    return {
        "id": "call-1",
        "mood_reason": f"{GEETHA} {TEMPLE}",
        "question": "Ask how the visit went.",
        "memories": [{"kind": "fact", "text": TEMPLE}, {"kind": "plan", "text": GEETHA}],
        "translations": {},
    } | changes


# --- what is translated


def test_only_lines_the_user_may_see_are_translated():
    found = translation.lines_in(row(), Language.TAMIL)
    assert found == [TEMPLE, GEETHA, "Ask how the visit went."]  # the reason repeats the notes
    ours = row(mood_reason=recap.TELL_YOU_THEMSELVES, memories=[], question=None)
    assert translation.lines_in(ours, Language.TAMIL) == []  # the screens have it


def test_nothing_is_translated_for_an_english_reader_but_their_own_words():
    busy = row(better_time="शाम को सात बजे")
    assert translation.lines_in(busy, Language.ENGLISH) == []
    assert translation.said_in(busy, Language.ENGLISH, Language.HINDI) == ["शाम को सात बजे"]
    assert translation.said_in(busy, Language.HINDI, Language.HINDI) == []


def test_the_reason_still_matches_the_notes_so_the_screen_shows_each_once():
    found = translation.put_into(row(), IN_TAMIL)
    for note in found["memories"]:
        assert note["text"] in IN_TAMIL.values()
        assert note["text"] in found["mood_reason"]


def test_a_line_without_a_translation_stays_in_english():
    found = translation.put_into(row(), {GEETHA: IN_TAMIL[GEETHA]})
    assert [note["text"] for note in found["memories"]] == [TEMPLE, IN_TAMIL[GEETHA]]
    assert found["mood_reason"] == f"{IN_TAMIL[GEETHA]} {TEMPLE}"


# --- checks on each line


def test_a_line_needs_the_second_models_yes():
    good = IN_TAMIL[TEMPLE]
    assert translation.is_good(TEMPLE, good, Language.TAMIL, SURE)
    assert not translation.is_good(TEMPLE, good, Language.TAMIL, None)
    assert not translation.is_good(TEMPLE, good, Language.TAMIL, {"noul": 0.7})


@pytest.mark.parametrize(
    ("language", "text"),
    [
        (Language.TAMIL, "இன்னைக்கு காலையில கோவிலுக்குப் போயிருந்தேன்."),
        (Language.BENGALI, "আজ সকালে মন্দিরে গিয়েছিলাম।"),
        (Language.TELUGU, "ఈరోజు పొద్దున గుడికి వెళ్ళాను."),
        (Language.HINDI, "आज सुबह मैं मंदिर गई थी।"),
        (Language.ODIA, "ଆଜି ସକାଳେ ମନ୍ଦିର ଯାଇଥିଲି।"),
    ],
)
def test_a_note_never_becomes_their_own_words(language, text):
    assert not translation.is_good(TEMPLE, text, language, SURE)


def test_a_better_time_is_their_own_words():
    said = "ఏడు గంటలకు నేను ఇంట్లో ఉంటాను"
    line = "मैं सात बजे घर पर रहूँगी"
    assert translation.is_good(line, said, Language.TELUGU, SURE, own_words=True)
    assert not translation.is_good(line, said, Language.TELUGU, SURE)


def test_tomorrow_never_becomes_the_day_after():
    later = "தங்கச்சி கீதா நாளன்னைக்கு வர்றாங்க."
    assert not translation.is_good(GEETHA, later, Language.TAMIL, SURE)
    assert translation.is_good("Comes the day after tomorrow.", later, Language.TAMIL, SURE)


def test_other_letters_long_answers_and_diagnoses_are_refused():
    assert not translation.is_good(TEMPLE, "Went to the temple.", Language.TAMIL, SURE)
    assert not translation.is_good(TEMPLE, "आज सुबह मंदिर गईं।", Language.TAMIL, SURE)
    assert not translation.is_good(TEMPLE, IN_TAMIL[TEMPLE] * 4, Language.TAMIL, SURE)
    sad = "Has been feeling low."
    assert translation.is_good(sad, "कुछ दिनों से मन उदास है।", Language.HINDI, SURE)
    assert not translation.is_good(sad, "कुछ दिनों से डिप्रेशन है।", Language.HINDI, SURE)
    assert not translation.is_good(sad, "కొన్ని రోజులుగా డిప్రెషన్‌లో ఉన్నారు.", Language.TELUGU, SURE)


@pytest.mark.parametrize("language", OTHERS)
def test_the_samples_are_written_in_every_language(language):
    shown = {line for chat in samples.CHATS for _, line in chat.notes}
    shown |= {line for chat in samples.CHATS for line in (chat.mood_reason, chat.question)}
    assert shown == set(ENGLISH)
    for line, text in SAMPLES[language].items():
        assert translation.is_good(line, text, language, SURE), text
    assert set(translation.WORDING) == set(OTHERS)


# --- the models


def sarvam(answers: list[dict], score: float = 0.97):
    """105B gives these answers in turn. Prism gives every line this score."""
    asked = []

    async def completions(**request):
        asked.append(json.loads(request["messages"][1]["content"]))
        content = json.dumps(answers.pop(0))
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    async def create(*, questions, **_):
        answer = SimpleNamespace(model_dump=lambda: {"noul": score})
        return SimpleNamespace(answers=dict.fromkeys(questions, answer))

    async def translated(**request):
        asked.append(request)
        return SimpleNamespace(translated_text=answers.pop(0))

    client = SimpleNamespace(
        chat=SimpleNamespace(completions=completions),
        decisions=SimpleNamespace(create=create),
        text=SimpleNamespace(translate=translated),
    )
    return client, asked


def into_tamil(client, *lines, said=()):
    mammi = person(name="மம்மி")
    return asyncio.run(translate.into(client, Language.TAMIL, mammi, lines, said))


def test_only_a_line_that_failed_is_tried_again():
    first = {"line_1": IN_TAMIL[TEMPLE], "line_2": "Geetha is coming"}
    client, asked = sarvam([first, {"line_1": IN_TAMIL[GEETHA]}])
    assert into_tamil(client, TEMPLE, GEETHA) == {
        TEMPLE: IN_TAMIL[TEMPLE],
        GEETHA: IN_TAMIL[GEETHA],
    }
    assert asked == [{"line_1": TEMPLE, "line_2": GEETHA}, {"line_1": GEETHA}]


def test_a_line_that_keeps_failing_is_left_out():
    client, asked = sarvam([{"line_1": IN_TAMIL[TEMPLE]}] * 2, score=0.4)
    assert into_tamil(client, TEMPLE) == {}
    assert len(asked) == 2


def test_a_better_time_gets_no_time_of_day_that_they_did_not_say():
    line = "tomorrow at half past ten"
    client, asked = sarvam(["ଆସନ୍ତାକାଲି ରାତି 10:30 ରେ।"])
    said = translate._said(client, Language.ODIA, Language.ENGLISH, line)
    assert asyncio.run(said) == {line: "ଆସନ୍ତାକାଲି 10:30 ରେ।"}
    assert asked[0]["input"] == "tomorrow at 10:30"


def test_their_own_words_go_to_the_translation_model():
    client, asked = sarvam([IN_TAMIL["शाम को सात बजे"]])
    found = into_tamil(client, said=["शाम को सात बजे"])
    assert found == {"शाम को सात बजे": IN_TAMIL["शाम को सात बजे"]}
    assert (asked[0]["source_language_code"], asked[0]["target_language_code"]) == (
        "hi-IN",
        "ta-IN",
    )


def test_the_logs_hold_no_words_from_the_call(caplog):
    client, _ = sarvam([{"line_1": IN_TAMIL[TEMPLE]}])
    with caplog.at_level("INFO"):
        into_tamil(client, TEMPLE)
    assert "translated 1 of 1" in caplog.text
    assert not re.search("temple|மம்மி|கோவில", caplog.text)


# --- the API


@pytest.fixture
def reader(monkeypatch):
    """A visitor with Tamil screens, and what was asked for, saved and counted.

    Languages are plain text here, as they come from the database.
    """
    done = SimpleNamespace(asked=[], saved=[], used=[], limit=None, words=IN_TAMIL)

    async def into(_sarvam, language, _person, lines, said=()):
        done.asked.append((language, [*lines, *said]))
        return {line: done.words[line] for line in [*lines, *said] if line in done.words}

    async def save_translations(call_id, translations):
        done.saved.append((call_id, translations))

    async def use(kind, _user):
        done.used.append(kind)
        return done.limit

    monkeypatch.setattr(translate, "into", into)
    monkeypatch.setattr(store, "save_translations", save_translations)
    monkeypatch.setattr(store, "use", use)
    user = store.User(1, "ரோஹன்", expires_at="2099-01-01T00:00:00+00:00", language="ta")
    done.read = lambda *rows, **changes: asyncio.run(
        module.in_their_language(replace(user, **changes), person(), list(rows))
    )
    return done


def test_a_recap_is_translated_once_and_kept_with_its_call(reader):
    found = reader.read(row())[0]
    assert found["question"] == IN_TAMIL["Ask how the visit went."]
    [(call_id, kept)] = reader.saved
    assert (call_id, set(kept["ta"])) == ("call-1", {TEMPLE, GEETHA, "Ask how the visit went."})
    assert reader.read(row(translations=kept))[0] == found | {"translations": kept}
    assert len(reader.asked) == len(reader.used) == 1


def test_an_earlier_language_is_kept(reader):
    hindi = {"hi": {TEMPLE: "आज सुबह मंदिर गईं।"}}
    reader.read(row(translations=hindi))
    assert reader.saved[0][1]["hi"] == hindi["hi"]
    assert set(reader.saved[0][1]) == {"hi", "ta"}


def test_english_screens_and_samples_cost_nothing(reader):
    assert reader.read(row(), language="en")[0]["question"].startswith("Ask")
    chat = samples.CHATS[0]
    notes = [{"kind": kind, "text": text} for kind, text in chat.notes]
    sample = row(mood_reason=chat.mood_reason, question=chat.question, memories=notes)
    assert translation.in_script(reader.read(sample)[0]["question"], Language.TAMIL)
    assert reader.asked == reader.used == reader.saved == []


def test_over_the_limit_the_recap_is_shown_in_english(reader):
    reader.limit = limits.TooMany.YOURS
    assert reader.read(row())[0]["question"] == "Ask how the visit went."
    assert (reader.used, reader.asked) == ([limits.Kind.TRANSLATE], [])


def test_a_failed_translation_still_shows_the_recap(reader):
    reader.words = {}
    assert reader.read(row())[0] == row()
    assert reader.saved == []


def test_notes_for_the_companion_alone_are_never_read_for_translation(monkeypatch):
    asked = []

    async def send(_method, _table, **request):
        asked.append(request["params"])
        return [row()]

    monkeypatch.setattr(store, "_send", send)
    asyncio.run(store.past_recaps(1))
    assert asked[0]["memories.kind"] == "neq.avoid"


def test_today_shows_the_question_and_their_own_time_in_the_users_language(reader, monkeypatch):
    call = PastCall(
        NOON, "busy", "शाम को सात बजे", None, None, "Ask how the visit went.", id="call-1"
    )
    user = store.User(1, "ரோஹன்", language="ta")
    monkeypatch.setattr(
        today,
        "suggest",
        lambda *_: today.Suggestion(someone, Reason.ASKED, 1, call.better_time, call.question),
    )
    someone = person()

    async def people_of(_user_id):
        return [(someone, [call])]

    async def practice_person(_user):
        return someone

    monkeypatch.setattr(store, "people_of", people_of)

    async def reminders_of(_user_id):
        return []

    monkeypatch.setattr(store, "practice_person", practice_person)
    monkeypatch.setattr(store, "reminders_of", reminders_of)
    found = asyncio.run(module.suggest(user)).suggestion
    assert found.question == IN_TAMIL["Ask how the visit went."]
    assert found.better_time == IN_TAMIL["शाम को सात बजे"]


def test_a_busy_persons_words_reach_the_calling_screen_translated(reader, monkeypatch):
    room = CallStatus("ended", None, "शाम को सात बजे")

    async def read_status(_livekit, _call_id):
        return room

    async def find_call(_call_id):
        return store.Call(uuid4(), NOON, person(), store.User(1, "ரோஹன்", language="ta"))

    monkeypatch.setattr(module, "read_status", read_status)
    monkeypatch.setattr(store, "find_call", find_call)
    assert asyncio.run(module.status(uuid4())).note == "शाम को सात बजे"  # still on the call
    room = CallStatus("ended", "busy", "शाम को सात बजे")
    assert asyncio.run(module.status(uuid4())).note == IN_TAMIL["शाम को सात बजे"]
