"""What the video says. Every claim must match the app, like the landing page."""

from elefonto.config import app_name

NAME = app_name()

NARRATION = {
    "week": "You always mean to call. Then a busy week gets in the way.",
    "hello": f"{NAME} helps you call the ones you miss.",
    "link": "You send them a link. They tap it, and an AI says hello for you.",
    "free": "If you're both free, it connects you, and leaves.",
    "busy": "If you can't talk, it keeps them company, and tells you how they are.",
    "setup": "Setting up is quick. Your name. Your voice, or an AI voice. Then someone you miss.",
    "consent": "Ask them first, and note their yes. Then try a practice call.",
    "ring": "So let's try one. Rohan rings, and Mammi taps the link.",
    "alone": "The AI is gone. It's just the two of them.",
    "cannot": "And when Rohan can't talk?",
    "recap": "Then Rohan gets a recap. How she seems, what she shared, and what to ask next time.",
    "end": f"It always says it's an AI. {NAME}. Call the ones you miss.",
}

# The days of the landing page's week whose thoughts are shown, from 0 for Monday.
WEEK = [0, 1, 3, 5]

# The parts of the two filmed calls that are shown, in seconds of their sound.
JOIN = [(-7.6, -3.5), (0.65, 7.1), (8.2, 9.6), (11.6, 16.6), (17.8, 19.9), (21.6, 29.9)]
BUSY = [
    (13.2, 15.25),
    (15.9, 20.6),
    (33.5, 38.3),
    (41.9, 45.0),
    (51.95, 56.5),
    (57.4, 58.95),
]
LEFT_AT = 22.1  # when the AI has left the first call

# What they say, in English: when, for how long, who, and the words.
JOIN_WORDS = [
    (1.0, 3.95, "AI", "Hello, Mammi. This is Rohan’s AI assistant."),
    (4.05, 5.6, "AI", "Rohan has been missing you."),
    (5.65, 7.1, "AI", "Do you have a few minutes?"),
    (8.2, 9.6, "Mammi", "Yes, yes, go on."),
    (11.6, 15.55, NAME, f"Lovely! I’m {NAME}, an AI assistant."),
    (15.6, 16.6, NAME, "One minute, please."),
    (17.8, 19.9, NAME, "Here you go, Rohan is on the line."),
    (22.6, 24.3, "Rohan", "Hello Mammi! How are you?"),
    (24.33, 26.85, "Mammi", "Oh, beta! You’ve called after so many days!"),
    (26.9, 28.15, "Mammi", "I’m perfectly fine."),
    (28.2, 29.9, "Rohan", "I was missing you so much."),
]
BUSY_WORDS = [
    (15.9, 17.6, NAME, "It looks like Rohan is busy right now."),
    (17.65, 20.6, NAME, f"I’m {NAME}, an AI, not a human."),
    (33.5, 38.3, "Mammi", "I went to the temple this morning, and then I made carrot halwa."),
    (41.9, 45.0, NAME, "Did it take a lot of carrots, or just a few?"),
    (51.95, 54.5, NAME, "Shall I tell Rohan these things,"),
    (54.55, 56.5, NAME, "or keep some just between us?"),
    (57.4, 58.95, "Mammi", "Yes, yes, tell him."),
]
