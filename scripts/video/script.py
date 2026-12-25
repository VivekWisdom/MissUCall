"""What the video says. Every claim must match the app, like the landing page."""

NARRATION = {
    "hello": "Some people you love, you just don't call enough.",
    "link": "You send them a link. They tap it, and an AI says hello for you.",
    "free": "If you're both free, it connects you, and leaves.",
    "busy": "If you can't talk, it keeps them company, and tells you how they are.",
    "setup": "Setting up is quick. Your name. Your voice, or an AI voice. Then someone you miss.",
    "consent": "Ask them first, and note their yes. Then try a practice call.",
    "ring": "So let's try one. Rohan rings, and Mammi taps the link.",
    "alone": "The AI is gone. It's just the two of them.",
    "cannot": "And when Rohan can't talk?",
    "recap": "Then Rohan gets a recap. How she seems, what she shared, and what to ask next time.",
    "end": "It always says it's an AI. Miss you? Call.",
}

# The parts of the two filmed calls that are shown, in seconds of their sound.
JOIN = [(-5.9, -1.9), (0.6, 7.0), (8.1, 9.5), (11.2, 17.15), (17.85, 20.0), (21.4, 29.9)]
BUSY = [
    (13.2, 15.7),
    (15.7, 20.75),
    (34.7, 39.1),
    (40.3, 46.25),
    (56.7, 61.0),
    (61.7, 63.5),
]
LEFT_AT = 21.96  # when the AI has left the first call

# What they say, in English: when, for how long, who, and the words.
JOIN_WORDS = [
    (1.07, 3.95, "AI", "Hello, Mammi. This is Rohan’s AI assistant."),
    (3.99, 5.55, "AI", "Rohan has been missing you."),
    (5.6, 7.0, "AI", "Do you have a few minutes?"),
    (8.4, 9.5, "Mammi", "Yes, yes, go on."),
    (11.4, 15.0, "Jumbo", "Lovely! I’m Jumbo, an AI assistant."),
    (15.05, 17.15, "Jumbo", "One minute, I’ll get Rohan."),
    (17.95, 20.0, "Jumbo", "Here you go, Rohan is on the line."),
    (22.45, 24.1, "Rohan", "Hello Mammi! How are you?"),
    (24.15, 26.75, "Mammi", "Oh, beta! You’ve called after so many days!"),
    (26.8, 28.0, "Mammi", "I’m perfectly fine."),
    (28.1, 29.9, "Rohan", "I was missing you so much."),
]
BUSY_WORDS = [
    (15.8, 17.6, "Jumbo", "It looks like Rohan is busy right now."),
    (17.65, 20.75, "Jumbo", "I’m Jumbo, an AI, not a human."),
    (34.9, 39.1, "Mammi", "I went to the temple this morning, and then I made mango pickle."),
    (40.5, 43.3, "Jumbo", "Oh, you went to the temple this morning."),
    (43.35, 46.25, "Jumbo", "And it’s lovely to hear about the pickle."),
    (56.75, 59.0, "Jumbo", "Shall I tell Rohan these things,"),
    (59.05, 61.0, "Jumbo", "or keep some just between us?"),
    (61.9, 63.5, "Mammi", "Yes, yes, tell him."),
]
