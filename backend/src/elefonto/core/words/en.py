"""English calls."""

from ...config import app_name
from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion=app_name(),
    before_message="I'm {name}, an AI. {user} sent you a message. You'll hear it now in an AI copy of {user}'s voice.",
    opening=Opening(
        disclosure="This is {user}'s AI assistant",
        in_their_voice=", speaking in {user}'s own voice",
        full_stop=".",
        question="Do you have a few minutes?",
        greeting="Hello {person}.",
        greetings={
            Style.HAPPY: "Hello {person}!",
            Style.EXPRESSIVE: "Oh hello, {person}!",
        },
        feeling={
            Style.WARM: "{user} has been missing you.",
            Style.HAPPY: "{user} would really love to talk to you today!",
            Style.EXPRESSIVE: "{user} has so many things to talk to you about!",
            Style.SAD: "It's just that {user} is missing you a lot.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "Sorry, I didn't quite get that. Can you talk for a few minutes now?",
        Line.WHO_I_AM: "I'm {name}, an AI assistant. I'm not {user}, and I'm not a human either. I'm calling on behalf of {user}. Can you talk for a few minutes now?",
        Line.HOLD: "Lovely! I'm {name}, an AI assistant. Please hold on for a minute, I'll get {user}.",
        Line.STILL_HOLDING: "Just a little longer, please.",
        Line.HANDOVER: "Here you go, {user} is on the line.",
        Line.ASK_SHARE: "All right. Before you go, tell me, shall I pass on what we talked about to {user}, or keep some of it just between us?",
        Line.ASK_SHARE_AGAIN: "Sorry, I didn't get that. May I tell {user} about these things?",
        Line.SHARE_NOTED: "All right, just as you said. It was nice talking to you. Do take care. Bye bye.",
        Line.KEPT: "All right, I won't tell {user} any of this. Do take care. Bye bye.",
        Line.ASK_TIME: "No problem. When would be a good time to call?",
        Line.TIME_NOTED: "All right, I'll let {user} know. Do take care. Bye bye.",
        Line.ANOTHER_TIME: "No problem, we'll talk some other time. Do take care. Bye bye.",
        Line.CANT_COME: "Sorry, {user} can't come to the phone right now. We'll talk some other time. Do take care. Bye bye.",
        Line.WRONG_PERSON: "Sorry, this call came to the wrong place. Bye.",
        Line.STOP_CONFIRMED: "All right, we won't call you again. Sorry for the trouble. Bye.",
        Line.EMERGENCY: "This sounds like an emergency. Please call one one two right now. One, one, two. I'm ending this call, and I'm letting {user} know.",
        Line.STILL_THERE: "Hello? Can you hear me?",
        Line.GOODBYE: "All right, I'll hang up now. Do take care. Bye bye.",
        Line.TECHNICAL: "Sorry, there's some problem with the line. We'll talk again later. Bye bye.",
        Line.TRANSLATING: (
            "I'm {name}, an AI. "
            "I'll stay and translate. "
            "I hear you both, but I save nothing you say. "
            "To talk without me, press the button."
        ),
        Line.EMERGENCY_TOGETHER: "This sounds like an emergency. Please call one one two right now. One, one, two. {user} is still on the line with you.",
        Line.STOPS_TRANSLATING: "I have to stop translating now. You two can keep talking.",
        Line.SAY_AGAIN: "Sorry, I couldn't translate that. Please say it once more.",
        Line.CANT_ANSWER: "I'm {name}, an AI, not a human. {user} can't answer right now.",
        Line.LEAVE_MESSAGE: "Would you like to leave a message, or shall we chat for a bit?",
    },
    intro=Intro(
        start="It looks like {user} is busy right now. I'm {name}, an AI, not a human.",
        tells="I'll tell {user} what we talk about.",
        tells_mood="I'll tell {user} what we talk about, and how you seem to feel from your words.",
        private="If you don't want something passed on, just say so.",
        question="How was your day today?",
    ),
    chat=Chat(
        language="English",
        style="Simple, warm, everyday Indian English, as spoken on the phone. Short, plain words. Always reply in English, in Latin script, but keep the Hindi or other words they use.",
        address="Be respectful. Call them {person}, never Mom, dear or another relation.",
        herself="Never say you are a woman or a man.",
        not_an_assistant="Oh, that I don't know, I'm only here to chat! Have you liked Maggi since you were small?",
        keeps_a_secret="All right, that stays between us. How many days is your sister staying?",
    ),
    notes=Notes(
        translate="in plain English, with any Hindi or other words translated",
        days="",
        hours='Hours without "morning" are usually PM: "around seven" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="and, that, so, because, I mean",
        mood="mood, feelings, sad, low, how I am",
        listening="yes, okay, hmm, I see, that's right",
        stop=' Yes for "no more of these calls". No for "the bank people keep calling me".',
    ),
)
