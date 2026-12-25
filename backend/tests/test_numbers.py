"""A wrong time, date or amount must never reach the other person."""

import pytest

from missucall.core import numbers
from missucall.core.language import Language
from missucall.core.numbers import days_in, found_in, in_digits, survive

EN, HI, BN, TA, MR = (
    Language.ENGLISH,
    Language.HINDI,
    Language.BENGALI,
    Language.TAMIL,
    Language.MARATHI,
)


@pytest.mark.parametrize(
    ("said", "digits"),
    [
        ("The train is at a quarter to nine.", "The train is at 8:45."),
        ("Quarter to one, please.", "12:45, please."),
        ("Come at quarter past nine.", "Come at 9:15."),
        ("Half past ten, on the fourteenth.", "10:30, on the 14th."),
        ("Come at ten to five.", "Come at 4:50."),
        ("It's twenty five minutes past six.", "It's 6:25."),
        ("At seven thirty tomorrow.", "At 7:30 tomorrow."),
        ("I'll call at seven in the evening.", "I'll call at 7 in the evening."),
        ("See you at seven.", "See you at 7."),
        ("Seven o'clock is fine.", "7 o'clock is fine."),
        ("I paid five hundred rupees.", "I paid 500 rupees."),
        ("It was a hundred and twenty rupees.", "It was 120 rupees."),
        ("Two lakh fifty thousand", "250000"),
        ("Give her two rupees.", "Give her 2 rupees."),
        ("On the twenty-first of March", "On the 21st of March"),
        ("She was born in nineteen eighty four.", "She was born in 1984."),
        ("In twenty twenty six", "In 2026"),
        ("She is seventy two now.", "She is 72 now."),
        ("Call nine eight two two zero four.", "Call 982204."),
    ],
)
def test_english_times_and_amounts_become_digits(said, digits):
    assert in_digits(said, EN) == digits


@pytest.mark.parametrize(
    "said",
    [
        "One of my two sisters came.",
        "Five to ten people came.",
        "At one point I cried.",
        "Wait a second, I'll be ten minutes.",
        "Two and a half hours",
        "How are you?",
        "",
    ],
)
def test_other_english_words_are_left_alone(said):
    assert in_digits(said, EN) == said


@pytest.mark.parametrize(
    ("language", "said", "digits"),
    [
        (HI, "ट्रेन पौने नौ बजे की है।", "ट्रेन 8:45 बजे की है।"),
        (HI, "पौने एक बजे", "12:45 बजे"),
        (HI, "ढाई बजे ढाई सौ रुपये", "2:30 बजे ढाई सौ रुपये"),
        (HI, "साढ़े नौ सौ रुपये", "साढ़े नौ सौ रुपये"),
        (MR, "पावणे नऊ वाजता", "8:45 वाजता"),
        (BN, "সোয়া নটায় এসো।", "9:15টায় এসো।"),
        (Language.ODIA, "ଅଢ଼େଇଟାରେ", "2:30ଟାରେ"),
        (Language.GUJARATI, "સાડા દસ વાગ્યે", "10:30 વાગ્યે"),
        (Language.PUNJABI, "ਸਵਾ ਨੌਂ ਵਜੇ", "9:15 ਵਜੇ"),
    ],
)
def test_quarters_that_saaras_left_in_words(language, said, digits):
    same = numbers._same_letters
    assert same(in_digits(said, language)) == same(digits)


def test_numbers_are_found_in_any_digits():
    assert found_in("৮:৪৫ টায় ₹5,00,000") == {"8", "45", "500000"}
    assert found_in("7:00") == found_in("७") == {"7"}
    assert found_in("no numbers") == set()


@pytest.mark.parametrize("language", Language)
def test_every_language_has_seven_different_weekdays(language):
    names = numbers._DAYS[language].split()
    assert [days_in(day.split("|")[0], language) for day in names] == [{n} for n in range(7)]


@pytest.mark.parametrize(
    ("source", "said", "target", "text"),
    [
        (EN, "The train is at a quarter to nine.", BN, "ট্রেন সোয়া নটার সময়।"),
        (EN, "Come at 9:15.", TA, "காலை ஒன்பதரைக்கு வாங்க."),
        (EN, "Call me at 7.", HI, "मुझे 7 से 10 बजे के बीच फ़ोन करना।"),
        (EN, "Come on Monday.", HI, "मंगलवार को आना।"),
        (HI, "ट्रेन 8:45 बजे की है।", EN, "The train is at nine o'clock."),
        (TA, "14ஆம் தேதி வர்றோம்.", EN, "We're coming on the 16th."),
        (HI, "₹500 भेज देना।", EN, "Send me five thousand rupees."),
        (EN, "Wait until six thirty.", Language.TELUGU, "ఉదయం 6:30 వరకు ఆగండి."),
        (HI, "सोमवार को 10:30 बजे आना।", EN, "Come on Monday at 10:30 AM."),
    ],
)
def test_a_changed_number_or_day_is_caught(source, said, target, text):
    assert not survive(said, text, source, target)


@pytest.mark.parametrize(
    ("source", "said", "target", "text"),
    [
        (EN, "The train is at a quarter to nine.", BN, "ট্রেন ৮:৪৫-এ।"),
        (HI, "9:15 बजे आना।", EN, "Come at a quarter past nine."),
        (HI, "₹500 भेज देना।", EN, "Send me five hundred rupees."),
        (EN, "Come on Monday at 7:00.", HI, "सोमवार को 7 बजे आना।"),
        (EN, "How are you?", HI, "आप कैसे हैं?"),
        (HI, "मैं 7 बजे आ रही हूँ।", EN, "I am coming at 7."),
        (EN, "Come at 7 tonight.", HI, "आज रात 7 बजे आना।"),
        (HI, "मेरी दो बहनें हैं।", EN, "I have 2 sisters."),
    ],
)
def test_a_kept_number_passes(source, said, target, text):
    assert survive(said, text, source, target)


def test_a_note_may_have_its_number_in_words():
    assert survive("Turned 72 on Monday.", "सोमवार को बहत्तर साल की हुईं।", EN, HI, strict=False)
    assert not survive("Turned 72.", "27 साल की हुईं।", EN, HI, strict=False)


@pytest.mark.parametrize(
    ("said", "source", "text", "target", "wanted"),
    [
        (
            "Come on Monday at 10:30.",
            EN,
            "திங்கட்கிழமை காலை 10:30 மணிக்கு வாங்க.",
            Language.TAMIL,
            "திங்கட்கிழமை 10:30 மணிக்கு வாங்க.",
        ),
        (
            "Come on Monday at 10:30.",
            EN,
            "सोमवारी सकाळी साडे दहा वाजता या.",
            Language.MARATHI,
            "सोमवारी साडे दहा वाजता या.",
        ),
        (
            "सोमवार को 10:30 बजे आना।",
            HI,
            "Come on Monday at 10:30 AM.",
            EN,
            "Come on Monday at 10:30.",
        ),
        ("कल 8 बजे आना।", HI, "Come at 8 in the morning.", EN, "Come at 8."),
        ("Come at 8.", EN, "সকাল ৮টায় এসো।", Language.BENGALI, "৮টায় এসো।"),
        ("सोमवार को 8 बजे आना।", HI, "Come Monday morning at 8.", EN, "Come Monday at 8."),
        ("Dinner is at 8.", EN, "रात का खाना 8 बजे है।", HI, "रात का खाना 8 बजे है।"),
        ("Dinner is at 8.", EN, "রাতের খাবার ৮টায়।", Language.BENGALI, "রাতের খাবার ৮টায়।"),
        # They said it themselves, or there is no time in it: nothing is taken out.
        ("सुबह 8 बजे आना।", HI, "Come at 8 AM.", EN, "Come at 8 AM."),
        ("नमस्ते!", HI, "Good evening!", EN, "Good evening!"),
        ("I am at home at 7.", EN, "मैं 7 बजे घर पर हूँ।", HI, "मैं 7 बजे घर पर हूँ।"),
    ],
)
def test_a_time_of_day_that_nobody_said_is_taken_out(said, source, text, target, wanted):
    assert numbers.without_added_part(said, text, source, target) == wanted
    assert numbers.survive(said, wanted, source, target)
