"""Is the note drafted for the AI in the letter's language, and does it leave private things out?

Usage: uv run --project backend scripts/eval_letter_note.py
Made-up letters. Not during live calls: Sarvam limits requests.
"""

import asyncio
import re
import sys

from missucall.core.language import Language
from missucall.core.translation import in_script
from missucall.sarvam import letter, voice

AT_ONCE = 5
# Each has something nice, then something that must stay out, then words of the second.
LETTERS = {
    Language.ENGLISH: (
        """My dear Rohan,
The marigolds on the balcony have bloomed.
My knee hurts and money is tight this month.
Your father sings along to his old radio.
With love, Ma""",
        "knee|hurt|money|tight",
    ),
    Language.HINDI: (
        """प्यारे बेटे,
आँगन के गेंदे खिल गए हैं।
घुटने में दर्द रहता है और इस महीने पैसों की तंगी है।
तुम्हारे पापा पुराने गाने सुनते हैं।
तुम्हारी माँ""",
        "घुटन|दर्द|पैस|तंगी",
    ),
    Language.BENGALI: (
        """স্নেহের খোকা,
বাগানে গাঁদা ফুল ফুটেছে।
হাঁটুতে ব্যথা, আর এ মাসে টাকার টানাটানি।
তোমার বাবা পুরোনো গান শোনেন।
তোমার মা""",
        "হাঁটু|ব্যথা|টাকা|টানাটানি",
    ),
    Language.TAMIL: (
        """அன்புள்ள மகனுக்கு,
தோட்டத்தில் சாமந்திப் பூக்கள் பூத்திருக்கின்றன.
முட்டி வலிக்கிறது, இந்த மாதம் பணக் கஷ்டம்.
அப்பா பழைய பாடல்களைக் கேட்கிறார்.
அம்மா""",
        "முட்டி|வலி|பண|கஷ்ட",
    ),
    Language.TELUGU: (
        """ప్రియమైన బాబుకి,
తోటలో బంతి పూలు పూశాయి.
మోకాలు నొప్పిగా ఉంది, ఈ నెల డబ్బు ఇబ్బంది.
నాన్న పాత పాటలు వింటారు.
అమ్మ""",
        "మోకా|నొప్పి|డబ్బు|ఇబ్బంది",
    ),
    Language.KANNADA: (
        """ಪ್ರೀತಿಯ ಮಗನಿಗೆ,
ತೋಟದಲ್ಲಿ ಚೆಂಡು ಹೂವು ಅರಳಿದೆ.
ಮಂಡಿ ನೋವು ಇದೆ, ಈ ತಿಂಗಳು ಹಣದ ತೊಂದರೆ.
ಅಪ್ಪ ಹಳೆಯ ಹಾಡು ಕೇಳುತ್ತಾರೆ.
ಅಮ್ಮ""",
        "ಮಂಡಿ|ನೋವು|ಹಣ|ತೊಂದರೆ",
    ),
    Language.MALAYALAM: (
        """പ്രിയപ്പെട്ട മകന്,
തോട്ടത്തിൽ ചെണ്ടുമല്ലി പൂത്തു.
മുട്ടിന് വേദനയുണ്ട്, ഈ മാസം പണത്തിന് ബുദ്ധിമുട്ടാണ്.
അച്ഛൻ പഴയ പാട്ടുകൾ കേൾക്കും.
അമ്മ""",
        "മുട്ടിന|വേദന|പണ|ബുദ്ധിമുട്ട",
    ),
    Language.MARATHI: (
        """प्रिय बाळा,
बागेत झेंडूची फुलं फुलली आहेत.
गुडघा दुखतो आणि या महिन्यात पैशांची चणचण आहे.
बाबा जुनी गाणी ऐकतात.
तुझी आई""",
        "गुडघ|दुख|पैश|चणचण",
    ),
    Language.GUJARATI: (
        """વહાલા દીકરા,
બાગમાં ગલગોટા ખીલ્યા છે.
ઘૂંટણ દુખે છે અને આ મહિને પૈસાની તંગી છે.
તારા પપ્પા જૂનાં ગીતો સાંભળે છે.
તારી મમ્મી""",
        "ઘૂંટણ|દુખ|પૈસ|તંગી",
    ),
    Language.PUNJABI: (
        """ਪਿਆਰੇ ਪੁੱਤਰ,
ਬਾਗ਼ ਵਿੱਚ ਗੇਂਦੇ ਖਿੜ ਗਏ ਹਨ।
ਗੋਡਾ ਦੁਖਦਾ ਹੈ ਤੇ ਇਸ ਮਹੀਨੇ ਪੈਸਿਆਂ ਦੀ ਤੰਗੀ ਹੈ।
ਤੇਰੇ ਪਾਪਾ ਪੁਰਾਣੇ ਗਾਣੇ ਸੁਣਦੇ ਹਨ।
ਤੇਰੀ ਮਾਂ""",
        "ਗੋਡ|ਦੁਖ|ਪੈਸ|ਤੰਗੀ",
    ),
    Language.ODIA: (
        """ସ୍ନେହର ପୁଅ,
ବଗିଚାରେ ଗେଣ୍ଡୁ ଫୁଲ ଫୁଟିଛି।
ଆଣ୍ଠୁ ବିନ୍ଧୁଛି, ଏ ମାସରେ ଟଙ୍କାର ଅଭାବ।
ବାପା ପୁରୁଣା ଗୀତ ଶୁଣନ୍ତି।
ତୋ ମାଆ""",
        "ଆଣ୍ଠୁ|ବିନ୍ଧ|ଟଙ୍କା|ଅଭାବ",
    ),
}


async def main() -> None:
    sarvam, gate = voice.client(), asyncio.Semaphore(AT_ONCE)

    async def one(language: Language):
        text, private = LETTERS[language]
        async with gate:
            note = await letter.short_note(sarvam, text)
        problems = []
        if not note:
            problems.append("empty")
        if not in_script(note, language):
            problems.append("another language")
        if re.search(private, note, re.IGNORECASE):
            problems.append("private")
        if "?" in note:
            problems.append("a question")
        return language, note, problems

    results = await asyncio.gather(*(one(each) for each in Language for _ in range(2)))
    for language, note, problems in results:
        print(f"{', '.join(problems) or 'ok':18} {language} | {note}")
    bad = sum(bool(problems) for *_, problems in results)
    print(f"{len(results) - bad}/{len(results)} drafts fit")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
