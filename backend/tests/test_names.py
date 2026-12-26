"""Names never leave for the agent: they are found by sound, in any script, or asked about."""

import pytest

from missucall.core.names import Known, hide, said_as

FAMILY = [
    Known("P1", "Papa", "father"),
    Known("P2", "Sunita Aunty", "aunt"),
    Known("P3", "Kamla", "grandmother"),
    Known("C1", "Rohan"),
    Known("C2", "Kavya"),
    Known("C3", "Arjun"),
    Known("C4", "Meena"),
]
NATIVE = "Kavya Arjun काव्या अर्जुन কাব্য অর্জুন காவ்யா அர்ஜுன் కావ్య అర్జున్ ಕಾವ್ಯ ಅರ್ಜುನ್ കാവ്യ അർജുൻ".split()  # noqa: SIM905


@pytest.mark.parametrize(
    ("said", "sent"),
    [
        ("Kavya is travelling till Thursday.", "C2 is travelling till Thursday."),
        ("give mine to Arjun", "give mine to C3"),
        ("Papa would rather talk in the mornings", "P1 would rather talk in the mornings"),
        ("Kavya's calls go to Meena", "C2's calls go to C4"),
        ("काव्या गुरुवार तक बाहर है", "C2 गुरुवार तक बाहर है"),
        ("Kavya ko guruvar tak time nahi hai", "C2 ko guruvar tak time nahi hai"),
        ("কাব্য বাইরে, অর্জুনকে দাও", "C2 বাইরে, C3-কে দাও"),
        ("காவ்யாவுக்கு நேரம் இல்ல", "C2-வுக்கு நேரம் இல்ல"),
        ("కావ్యకి టైమ్ లేదు. అర్జున్‌కి ఇవ్వండి", "C2-కి టైమ్ లేదు. C3-కి ఇవ్వండి"),
        ("ಕಾವ್ಯಗೆ ಸಮಯ ಇಲ್ಲ, ಅರ್ಜುನ್‌ಗೆ ಕೊಡಿ", "C2-ಗೆ ಸಮಯ ಇಲ್ಲ, C3-ಗೆ ಕೊಡಿ"),
        ("കാവ്യയ്ക്ക് സമയമില്ല", "C2-യ്ക്ക് സമയമില്ല"),
        ("काव्याला वेळ नाही, अर्जुनच्या दिवशी", "C2-ला वेळ नाही, C3-च्या दिवशी"),
        ("કાવ્યાને સમય નથી", "C2-ને સમય નથી"),
        ("ਕਾਵਿਆ ਨੂੰ ਸਮਾਂ ਨਹੀਂ", "C2 ਨੂੰ ਸਮਾਂ ਨਹੀਂ"),
        ("କାବ୍ୟାଙ୍କୁ ସମୟ ନାହିଁ", "C2-ଙ୍କୁ ସମୟ ନାହିଁ"),
        ("Sunita Aunty is away", "P2 is away"),
        ("सुनीता आंटी को शाम", "P2 को शाम"),
        ("नानी को सुबह", "P3 को सुबह"),  # by how they are related
        ("அப்பாவுக்கு காலைல", "P1-வுக்கு காலைல"),
    ],
)
def test_a_name_becomes_a_label(said, sent):
    assert hide(said, FAMILY).text == sent


def test_no_form_of_a_name_is_left():
    for name in NATIVE:
        for sentence in (name, f"{name}.", f"({name})", f"aaj {name} nahi", f"«{name}»"):
            found = hide(sentence, FAMILY)
            assert found.unclear or name not in found.text, sentence


def test_everyday_words_and_weekdays_are_not_names():
    known = [Known("P1", "Ravi"), Known("C2", "Meena"), Known("C3", "Raj")]
    for said in ("mine too, roz is hard", "रविवारी वेळ नाही", "ರವಿವಾರ ಸಮಯ ಇಲ್ಲ", "রবিবার সময় নেই"):
        assert hide(said, known).text == said


@pytest.mark.parametrize(
    "said",
    [
        "শনিবার আমি পারব না",  # "I" in Bengali, near Mammi
        "আমার ফোনগুলো",
        "ಸೋಮವಾರ ನನಗೆ ಆಗಲ್ಲ",  # "to me" in Kannada, near Nani
        "ഞാൻ ചെയ്തോളാം",
        "நான் பண்றேன்",
        "શનિવારે મને નહીં ફાવે",
        "ਮੈਨੂੰ ਟਾਈਮ ਨਹੀਂ",
        "मी गावाला जाणार",  # "to the village" in Marathi, near Kavya
        "ಮನೆ",
        "మా ఊరు",
    ],
)
def test_i_and_my_are_never_a_relative(said):
    known = [
        Known("P1", "Mammi", "mother"),
        Known("P2", "Nani", "grandmother"),
        Known("C2", "Kavya"),
        Known("C3", "Manu"),
    ]
    assert hide(said, known).text == said


def test_an_everyday_word_that_sounds_just_like_a_name_is_asked_about():
    """Bengali for "they" is also Tara. Sent as it is, it could be her name."""
    known = [Known("P1", "Tara"), Known("C2", "Kavya")]
    found = hide("তারা ব্যস্ত", known)
    assert (found.unclear, found.could_be) == ("তারা", ("P1",))
    assert hide("তারা ব্যস্ত", known, {said_as("তারা"): "P1"}).text == "P1 ব্যস্ত"
    assert hide("তারা ব্যস্ত", FAMILY).text == "তারা ব্যস্ত"


def test_when_two_people_fit_nothing_is_replaced_and_the_user_chooses():
    known = [Known("C2", "Kavya"), Known("C3", "Kavia"), Known("P1", "Amma", "mother")]
    found = hide("Amma, காவ்யா is busy", known)
    assert (found.unclear, found.could_be) == ("காவ்யா", ("C2", "C3"))
    answered = hide("Amma, காவ்யா is busy", known, {said_as("காவ்யா"): "C3"})
    assert (answered.text, answered.unclear) == ("P1, C3 is busy", None)
    assert hide("Kavya is busy", known).text == "C2 is busy"  # written just as it was saved


def test_two_with_the_same_relation_are_asked_about():
    known = [Known("P1", "Kamla", "grandmother"), Known("P2", "Sudha", "grandmother")]
    assert hide("Nani is away", known).could_be == ("P1", "P2")


def test_a_word_that_only_begins_like_a_name_is_asked_about():
    """It may be the name with an ending we don't know, so it must not just be sent."""
    known = [Known("C2", "Meena"), Known("C3", "Arjun")]
    assert hide("Meenakshi is away", known).could_be == ("C2",)
    assert hide("Meenakshi is away", known, {said_as("Meenakshi"): "C2"}).text == "C2 is away"
    assert hide("Arjunxyz is away", known).unclear == "Arjunxyz"


def test_a_name_we_do_not_know_stays():
    assert hide("Farida is away", FAMILY).text == "Farida is away"


def test_numbers_and_addresses_never_go():
    said = "call 98765 43210, +919876543210 or a@example.com by 30-12-2026"
    assert hide(said, FAMILY).text == "call …, … or … by 30-12-2026"
