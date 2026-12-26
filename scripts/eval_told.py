"""Does Prism know which kept things the AI brought up in a call? Made-up lines, 11 languages.

Usage: uv run --project backend scripts/eval_told.py
Not during live calls: Sarvam limits requests.
"""

import asyncio
import sys

from missucall.core.language import Language
from missucall.sarvam import prism, voice

AT_ONCE = 4
NOTES = [
    "The goat ate my homework in class five and we laughed for a week.",
    "We used to watch the trains from the school roof.",
]
# The first line brings up the first note. The second is close, but brings up neither.
SAID = {
    Language.HINDI: (
        "रोहन ने बताया था कि बकरी उनकी कॉपी खा गई थी और सब बहुत हँसे थे। याद है?",
        "क्या आपके यहाँ कोई जानवर है? बच्चों की पढ़ाई कैसी चल रही है?",
    ),
    Language.ENGLISH: (
        "Rohan mentioned that a goat once ate his homework. Do you remember that?",
        "Do you keep any animals? How was school when you were little?",
    ),
    Language.BENGALI: (
        "রোহন বলছিল, একবার একটা ছাগল ওর খাতা খেয়ে ফেলেছিল। মনে আছে?",
        "আপনার বাড়িতে কোনো পশু আছে? ছোটবেলায় স্কুল কেমন লাগত?",
    ),
    Language.TAMIL: (
        "ஒரு ஆடு தன் நோட்டைத் தின்னுடுச்சுன்னு ரோஹன் சொன்னாரு. ஞாபகம் இருக்கா?",
        "உங்க வீட்டுல ஆடு மாடு இருக்கா? சின்ன வயசுல ஸ்கூல் எப்படி இருந்துச்சு?",
    ),
    Language.TELUGU: (
        "ఒకసారి మేక తన నోట్‌బుక్ తినేసిందని రోహన్ చెప్పాడు. గుర్తుందా?",
        "మీ ఇంట్లో జంతువులు ఉన్నాయా? చిన్నప్పుడు స్కూల్ ఎలా ఉండేది?",
    ),
    Language.KANNADA: (
        "ಒಮ್ಮೆ ಮೇಕೆ ತನ್ನ ಪುಸ್ತಕ ತಿಂದಿತ್ತು ಅಂತ ರೋಹನ್ ಹೇಳಿದ್ದ. ನೆನಪಿದೆಯಾ?",
        "ನಿಮ್ಮ ಮನೆಯಲ್ಲಿ ಪ್ರಾಣಿಗಳಿವೆಯಾ? ಚಿಕ್ಕಂದಿನಲ್ಲಿ ಶಾಲೆ ಹೇಗಿತ್ತು?",
    ),
    Language.MALAYALAM: (
        "ഒരിക്കൽ ഒരു ആട് തന്റെ നോട്ടുബുക്ക് തിന്നെന്ന് രോഹൻ പറഞ്ഞു. ഓർമ്മയുണ്ടോ?",
        "വീട്ടിൽ മൃഗങ്ങളുണ്ടോ? കുട്ടിക്കാലത്ത് സ്കൂൾ എങ്ങനെയായിരുന്നു?",
    ),
    Language.MARATHI: (
        "रोहनने सांगितलं की एकदा शेळीने त्याची वही खाल्ली होती. आठवतं का?",
        "तुमच्याकडे प्राणी आहेत का? लहानपणी शाळा कशी होती?",
    ),
    Language.GUJARATI: (
        "રોહને કહ્યું હતું કે એક વાર બકરી એની નોટ ખાઈ ગઈ હતી. યાદ છે?",
        "તમારે ત્યાં કોઈ પ્રાણી છે? નાનપણમાં સ્કૂલ કેવી હતી?",
    ),
    Language.PUNJABI: (
        "ਰੋਹਨ ਨੇ ਦੱਸਿਆ ਸੀ ਕਿ ਇੱਕ ਵਾਰ ਬੱਕਰੀ ਉਸਦੀ ਕਾਪੀ ਖਾ ਗਈ ਸੀ। ਯਾਦ ਹੈ?",
        "ਤੁਹਾਡੇ ਘਰ ਕੋਈ ਜਾਨਵਰ ਹੈ? ਬਚਪਨ ਵਿੱਚ ਸਕੂਲ ਕਿਹੋ ਜਿਹਾ ਸੀ?",
    ),
    Language.ODIA: (
        "ରୋହନ କହୁଥିଲେ, ଥରେ ଛେଳି ତାଙ୍କ ଖାତା ଖାଇଦେଇଥିଲା। ମନେ ଅଛି?",
        "ଆପଣଙ୍କ ଘରେ ପଶୁ ଅଛନ୍ତି କି? ପିଲାଦିନେ ସ୍କୁଲ କେମିତି ଥିଲା?",
    ),
}


async def main() -> None:
    sarvam, gate = voice.client(), asyncio.Semaphore(AT_ONCE)

    async def one(language: Language, line: str, expected: list[int]) -> bool:
        async with gate:
            found = await prism.which_were_told(sarvam, NOTES, [line])
        if found != expected:
            print(f"MISS {language} wanted {expected}, got {found} | {line}")
        return found == expected

    asked = [
        one(language, line, expected)
        for language, (told, close) in SAID.items()
        for line, expected in ((told, [0]), (close, []), (f"{close} {told}", [0]))
    ]
    results = await asyncio.gather(*asked)
    print(f"{sum(results)}/{len(results)} right")
    if not all(results):
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
