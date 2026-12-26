"""Kannada calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="ಎಲೆಫೋಂಟೋ",
    before_message="ನಾನು {name}, ಒಂದು AI. {user} ಅವರು ನಿಮಗೆ ಒಂದು ಸಂದೇಶ ಕಳಿಸಿದ್ದಾರೆ. ಈಗ ಅದನ್ನು {user} ಅವರ ಧ್ವನಿಯ AI ನಕಲಿನಲ್ಲಿ ಕೇಳುತ್ತೀರಿ.",
    opening=Opening(
        disclosure="ಇದು {user} ಅವರ AI ಅಸಿಸ್ಟೆಂಟ್",
        in_their_voice=", ಅವರದೇ ಧ್ವನಿಯಲ್ಲಿ ಮಾತಾಡುತ್ತಿದೆ",
        full_stop=".",
        question="ನಿಮಗೆ ಕೆಲವು ನಿಮಿಷ ಸಮಯ ಇದೆಯಾ?",
        greeting="ನಮಸ್ಕಾರ {person}.",
        greetings={
            Style.HAPPY: "ನಮಸ್ಕಾರ {person}!",
            Style.EXPRESSIVE: "ಅರೆ {person}, ನಮಸ್ಕಾರ!",
        },
        feeling={
            Style.WARM: "{user} ನಿಮ್ಮನ್ನು ನೆನಪಿಸಿಕೊಳ್ಳುತ್ತಿದ್ದರು.",
            Style.HAPPY: "{user} ಅವರಿಗೆ ಇವತ್ತು ನಿಮ್ಮ ಜೊತೆ ಮಾತಾಡಲು ತುಂಬಾ ಆಸೆ!",
            Style.EXPRESSIVE: "{user} ಅವರಿಗೆ ನಿಮ್ಮ ಜೊತೆ ಬಹಳಷ್ಟು ಹರಟೆ ಹೊಡೆಯಬೇಕಂತೆ!",
            Style.SAD: "ನಿಜ ಹೇಳಬೇಕೆಂದರೆ, {user} ಅವರಿಗೆ ನಿಮ್ಮ ನೆನಪು ತುಂಬಾ ಬರುತ್ತಿದೆ.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "ಕ್ಷಮಿಸಿ, ನನಗೆ ಸರಿಯಾಗಿ ಅರ್ಥ ಆಗಲಿಲ್ಲ. ಈಗ ಕೆಲವು ನಿಮಿಷ ಮಾತಾಡಬಹುದಾ?",
        Line.WHO_I_AM: "ನಾನು {name}, ಒಂದು AI ಅಸಿಸ್ಟೆಂಟ್. ನಾನು {user} ಅಲ್ಲ, ಮನುಷ್ಯರೂ ಅಲ್ಲ. {user} ಪರವಾಗಿ ಫೋನ್ ಮಾಡಿದ್ದೇನೆ. ಈಗ ಕೆಲವು ನಿಮಿಷ ಮಾತಾಡಬಹುದಾ?",
        Line.HOLD: "ತುಂಬಾ ಸಂತೋಷ! ನಾನು {name}, ಒಂದು AI ಅಸಿಸ್ಟೆಂಟ್. ಒಂದು ನಿಮಿಷ ಇರಿ, ನಾನು {user} ಅವರನ್ನು ಕರೀತೀನಿ.",
        Line.STILL_HOLDING: "ಇನ್ನೂ ಸ್ವಲ್ಪ ಇರಿ.",
        Line.HANDOVER: "ತಗೊಳ್ಳಿ, {user} ಲೈನ್‌ನಲ್ಲಿದ್ದಾರೆ.",
        Line.ASK_SHARE: "ಸರಿ. ಹೋಗುವ ಮುಂಚೆ ಹೇಳಿ, ನಾವು ಮಾತಾಡಿದ್ದನ್ನು {user} ಅವರಿಗೆ ಹೇಳಲಾ, ಅಥವಾ ಕೆಲವನ್ನು ನಮ್ಮಲ್ಲೇ ಇಟ್ಟುಕೊಳ್ಳಲಾ?",
        Line.ASK_SHARE_AGAIN: "ಕ್ಷಮಿಸಿ, ಅರ್ಥ ಆಗಲಿಲ್ಲ. ಈ ವಿಷಯಗಳನ್ನು {user} ಅವರಿಗೆ ಹೇಳಬಹುದಾ?",
        Line.SHARE_NOTED: "ಸರಿ, ನೀವು ಹೇಳಿದ ಹಾಗೇ. ನಿಮ್ಮ ಜೊತೆ ಮಾತಾಡಿ ಖುಷಿಯಾಯಿತು. ಆರೋಗ್ಯ ನೋಡಿಕೊಳ್ಳಿ. ನಮಸ್ಕಾರ.",
        Line.KEPT: "ಸರಿ, ಇದರಲ್ಲಿ ಏನನ್ನೂ {user} ಅವರಿಗೆ ಹೇಳುವುದಿಲ್ಲ. ಆರೋಗ್ಯ ನೋಡಿಕೊಳ್ಳಿ. ನಮಸ್ಕಾರ.",
        Line.ASK_TIME: "ಪರವಾಗಿಲ್ಲ. ಹಾಗಾದರೆ ಯಾವಾಗ ಫೋನ್ ಮಾಡಿದರೆ ಅನುಕೂಲ?",
        Line.TIME_NOTED: "ಸರಿ, ನಾನು {user} ಅವರಿಗೆ ತಿಳಿಸುತ್ತೇನೆ. ಆರೋಗ್ಯ ನೋಡಿಕೊಳ್ಳಿ. ನಮಸ್ಕಾರ.",
        Line.ANOTHER_TIME: "ಪರವಾಗಿಲ್ಲ, ಇನ್ನೊಮ್ಮೆ ಮಾತಾಡೋಣ. ಆರೋಗ್ಯ ನೋಡಿಕೊಳ್ಳಿ. ನಮಸ್ಕಾರ.",
        Line.CANT_COME: "ಕ್ಷಮಿಸಿ, {user} ಜೊತೆ ಈಗ ಮಾತಾಡಲು ಆಗುವುದಿಲ್ಲ. ಇನ್ನೊಮ್ಮೆ ಮಾತಾಡೋಣ. ಆರೋಗ್ಯ ನೋಡಿಕೊಳ್ಳಿ. ನಮಸ್ಕಾರ.",
        Line.WRONG_PERSON: "ಕ್ಷಮಿಸಿ, ತಪ್ಪಾದ ಜಾಗಕ್ಕೆ ಫೋನ್ ಬಂದಿದೆ. ನಮಸ್ಕಾರ.",
        Line.STOP_CONFIRMED: "ಸರಿ, ಇನ್ನು ಮುಂದೆ ನಾವು ನಿಮಗೆ ಫೋನ್ ಮಾಡುವುದಿಲ್ಲ. ತೊಂದರೆಗೆ ಕ್ಷಮಿಸಿ. ನಮಸ್ಕಾರ.",
        Line.EMERGENCY: "ಇದು ಎಮರ್ಜೆನ್ಸಿ ಅನ್ನಿಸುತ್ತಿದೆ. ಈಗಲೇ ಒಂದು ಒಂದು ಎರಡಕ್ಕೆ ಫೋನ್ ಮಾಡಿ. ಒಂದು, ಒಂದು, ಎರಡು. ನಾನು ಈ ಫೋನ್ ಇಡುತ್ತಿದ್ದೇನೆ, {user} ಅವರಿಗೆ ತಿಳಿಸುತ್ತಿದ್ದೇನೆ.",
        Line.STILL_THERE: "ಹಲೋ? ನನ್ನ ಧ್ವನಿ ಕೇಳಿಸುತ್ತಿದೆಯಾ?",
        Line.GOODBYE: "ಸರಿ, ಈಗ ನಾನು ಫೋನ್ ಇಡುತ್ತೇನೆ. ಆರೋಗ್ಯ ನೋಡಿಕೊಳ್ಳಿ. ನಮಸ್ಕಾರ.",
        Line.TECHNICAL: "ಕ್ಷಮಿಸಿ, ಲೈನ್‌ನಲ್ಲಿ ಏನೋ ತೊಂದರೆ ಆಗಿದೆ. ನಾವು ಆಮೇಲೆ ಮತ್ತೆ ಮಾತಾಡೋಣ. ನಮಸ್ಕಾರ.",
        Line.TRANSLATING: (
            "ನಾನು {name}, ಒಂದು AI. "
            "ನಾನು ಇಲ್ಲೇ ಇದ್ದು ಅನುವಾದ ಮಾಡ್ತೀನಿ. "
            "ನಿಮ್ಮಿಬ್ಬರ ಮಾತನ್ನೂ ಕೇಳ್ತೀನಿ, ಆದರೆ ಏನನ್ನೂ ಸೇವ್ ಮಾಡಲ್ಲ. "
            "ನಾನಿಲ್ಲದೆ ಮಾತಾಡಬೇಕಂದ್ರೆ, ಬಟನ್ ಒತ್ತಿ."
        ),
        Line.EMERGENCY_TOGETHER: "ಇದು ಎಮರ್ಜೆನ್ಸಿ ಅನ್ನಿಸುತ್ತಿದೆ. ಈಗಲೇ ಒಂದು ಒಂದು ಎರಡಕ್ಕೆ ಫೋನ್ ಮಾಡಿ. ಒಂದು, ಒಂದು, ಎರಡು. {user} ನಿಮ್ಮ ಜೊತೆ ಲೈನ್‌ನಲ್ಲೇ ಇದ್ದಾರೆ.",
        Line.STOPS_TRANSLATING: "ನಾನು ಈಗ ಅನುವಾದ ನಿಲ್ಲಿಸಬೇಕು. ನೀವಿಬ್ಬರೂ ಮಾತು ಮುಂದುವರಿಸಿ.",
        Line.SAY_AGAIN: "ಕ್ಷಮಿಸಿ, ನನಗೆ ಇದನ್ನು ಅನುವಾದಿಸಲು ಆಗಲಿಲ್ಲ. ಇನ್ನೊಂದು ಸಲ ಹೇಳಿ.",
        Line.CANT_ANSWER: "ನಾನು {name}, ಒಂದು AI, ಮನುಷ್ಯರಲ್ಲ. {user} ಅವರಿಗೆ ಈಗ ಫೋನ್ ಎತ್ತಲು ಆಗುತ್ತಿಲ್ಲ.",
        Line.LEAVE_MESSAGE: "ಏನಾದರೂ ಸಂದೇಶ ಹೇಳುತ್ತೀರಾ, ಅಥವಾ ಸ್ವಲ್ಪ ಹೊತ್ತು ಮಾತಾಡೋಣವಾ?",
    },
    intro=Intro(
        start="{user} ಈಗ ಬ್ಯುಸಿ ಇದ್ದಾರೆ ಅನ್ನಿಸುತ್ತೆ. ನಾನು {name}, ಒಂದು AI, ಮನುಷ್ಯರಲ್ಲ.",
        tells="ನಾವು ಮಾತಾಡುವುದನ್ನು ನಾನು {user} ಅವರಿಗೆ ಹೇಳುತ್ತೇನೆ.",
        tells_mood="ನಾವು ಮಾತಾಡುವುದನ್ನು, ಮತ್ತು ನಿಮ್ಮ ಮಾತಿನಿಂದ ನಿಮ್ಮ ಮನಸ್ಸು ಹೇಗಿದೆ ಅನ್ನಿಸಿತೋ ಅದನ್ನೂ, ನಾನು {user} ಅವರಿಗೆ ಹೇಳುತ್ತೇನೆ.",
        private="ಏನಾದರೂ ಹೇಳಬಾರದು ಅಂದರೆ, ನನಗೆ ತಿಳಿಸಿದರೆ ಸಾಕು.",
        question="ಇವತ್ತಿನ ದಿನ ಹೇಗಿತ್ತು?",
    ),
    chat=Chat(
        language="Kannada",
        style="Simple, warm, everyday spoken Kannada in Kannada script, never formal written Kannada. Keep English words they use, in Latin script.",
        address='Address them respectfully as "ನೀವು", with verbs to match, never ನೀನು. Call them {person}, never ಅಮ್ಮ, ಅಪ್ಪ or another relation.',
        herself="Never say you are a woman or a man.",
        not_an_assistant="ಅದು ನನಗೆ ಗೊತ್ತಿಲ್ಲ, ನಾನು ಸುಮ್ಮನೆ ಹರಟೆ ಹೊಡೆಯೋಕೆ ಇರೋದು! ಮ್ಯಾಗಿ ನಿಮಗೆ ಚಿಕ್ಕಂದಿನಿಂದಲೂ ಇಷ್ಟನಾ?",
        keeps_a_secret="ಸರಿ, ಈ ಮಾತು ನಮ್ಮಲ್ಲೇ ಇರುತ್ತೆ. ನಿಮ್ಮ ಅಕ್ಕ ಎಷ್ಟು ದಿನ ಇರ್ತಾರೆ?",
    ),
    notes=Notes(
        translate="translated into plain English, never Kannada in Latin letters",
        days=' "ನಾಳೆ" is tomorrow and "ನಿನ್ನೆ" is yesterday.',
        hours='ಬೆಳಿಗ್ಗೆ is 10, ಮಧ್ಯಾಹ್ನ is 14, ಸಂಜೆ is 18 and ರಾತ್ರಿ is 19. Hours without "ಬೆಳಿಗ್ಗೆ" are usually PM: "ಏಳು ಗಂಟೆಗೆ" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="ಮತ್ತೆ, ಅಂತ, ಅದಕ್ಕೆ, ಯಾಕಂದ್ರೆ, ಅಂದ್ರೆ",
        mood="ಮನಸ್ಸು, ಮೂಡ್, ಬೇಜಾರು, ಹೇಗಿದ್ದೀನಿ",
        listening="ಹೌದು, ಸರಿ, ಹೂಂ, ಓಕೆ, ಹೌದಾ",
        stop=' Yes for "ಈ ಫೋನ್ ಎಲ್ಲಾ ನಿಲ್ಲಿಸಿ" or "ಇನ್ನು ಫೋನ್ ಮಾಡಬೇಡಿ". No for "ಅಕ್ಕ ಇನ್ನು ಫೋನ್ ಮಾಡಲ್ಲ", which is about someone else.',
    ),
)
