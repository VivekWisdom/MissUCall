"""Does a time, date or amount survive live translation? Ten made-up sentences in each language.

English is given in words, as Saaras writes it. The others have digits, as Saaras writes those.

Usage: uv run --project backend scripts/eval_numbers.py [--language ta] [--show]
Not during live calls: Sarvam limits requests.
"""

import argparse
import asyncio
import collections
import logging
import statistics
import time

from missucall.core.language import Language
from missucall.core.numbers import days_in, found_in, in_digits, names_part_of_day
from missucall.sarvam import translate, voice

APART = 0.45  # seconds between requests: faster than this, 105B stops answering
ENGLISH = [
    "I'll call you at a quarter to nine.",
    "The train is at a quarter past nine.",
    "Come on Monday at half past ten.",
    "The doctor said to come on the fourteenth.",
    "Please send me five hundred rupees.",
    "Take the medicine at eight in the morning and at nine at night.",
    "I paid twelve hundred rupees on the twenty first.",
    "Wait for me on Friday until six thirty.",
    "Papa turns seventy two on Sunday.",
    "The bus leaves at ten to five.",
]
# The numbers and the weekday (Monday is 0) that have to come out of each line above.
EXPECTED = [
    ({"8", "45"}, None),
    ({"9", "15"}, None),
    ({"10", "30"}, 0),
    ({"14"}, None),
    ({"500"}, None),
    ({"8", "9"}, None),
    ({"1200", "21"}, None),
    ({"6", "30"}, 4),
    ({"72"}, 6),
    ({"4", "50"}, None),
]
OTHERS = {
    Language.HINDI: """मैं 8:45 बजे फ़ोन करूँगी।
ट्रेन 9:15 बजे की है।
सोमवार को 10:30 बजे आना।
डॉक्टर ने 14 तारीख को बुलाया है।
मुझे ₹500 भेज देना।
दवाई सुबह 8:00 बजे और रात को 9:00 बजे लेना।
मैंने 21 तारीख को ₹1200 दिए थे।
शुक्रवार को 6:30 बजे तक मेरा इंतज़ार करना।
पापा रविवार को 72 साल के हो जाएँगे।
बस 4:50 पर निकलती है।""",
    Language.BENGALI: """আমি 8:45-টায় ফোন করব।
Train 9:15-টায়।
সোমবার 10:30-টায় এসো।
ডাক্তার 14 তারিখে যেতে বলেছেন।
আমাকে ₹500 পাঠিয়ে দিও।
ওষুধটা সকাল 8:00-টায় আর রাত 9:00-টায় খেয়ো।
আমি 21 তারিখে ₹1200 দিয়েছিলাম।
শুক্রবার 6:30-টা পর্যন্ত আমার জন্য অপেক্ষা কোরো।
বাবা রবিবার 72 বছরে পড়বেন।
বাস 4:50-এ ছাড়ে।""",
    Language.TAMIL: """நான் 8:45 மணிக்கு போன் பண்றேன்.
Train 9:15 மணிக்கு.
திங்கட்கிழமை 10:30 மணிக்கு வா.
டாக்டர் 14ஆம் தேதி வர சொன்னார்.
எனக்கு 500 ரூபாய் அனுப்பு.
மருந்தை காலையில 8:00 மணிக்கும் ராத்திரி 9:00 மணிக்கும் சாப்பிடு.
நான் 21ஆம் தேதி 1200 ரூபாய் குடுத்தேன்.
வெள்ளிக்கிழமை 6:30 மணி வரைக்கும் எனக்காக காத்திரு.
அப்பாவுக்கு ஞாயிற்றுக்கிழமை 72 வயசு ஆகுது.
பஸ் 4:50 மணிக்கு கிளம்பும்.""",
    Language.TELUGU: """నేను 8:45 గంటలకి ఫోన్ చేస్తాను.
రైలు 9:15 గంటలకి.
సోమవారం 10:30 గంటలకి రా.
డాక్టర్ 14వ తారీఖున రమ్మన్నారు.
నాకు ₹500 పంపించు.
మందు పొద్దున 8:00 గంటలకి, రాత్రి 9:00 గంటలకి వేసుకో.
నేను 21వ తారీఖున ₹1200 ఇచ్చాను.
శుక్రవారం 6:30 గంటల వరకు నా కోసం ఆగు.
నాన్నకి ఆదివారం 72 ఏళ్ళు నిండుతాయి.
బస్సు 4:50 గంటలకి బయలుదేరుతుంది.""",
    Language.KANNADA: """ನಾನು 8:45ಕ್ಕೆ ಫೋನ್ ಮಾಡ್ತೀನಿ.
ರೈಲು 9:15ಕ್ಕೆ.
ಸೋಮವಾರ 10:30ಕ್ಕೆ ಬಾ.
ಡಾಕ್ಟರ್ 14ನೇ ತಾರೀಖು ಬರೋಕೆ ಹೇಳಿದ್ದಾರೆ.
ನನಗೆ ₹500 ಕಳಿಸು.
ಮಾತ್ರೆ ಬೆಳಿಗ್ಗೆ 8:00 ಗಂಟೆಗೆ ಮತ್ತೆ ರಾತ್ರಿ 9:00 ಗಂಟೆಗೆ ತಗೋ.
ನಾನು 21ನೇ ತಾರೀಖು ₹1200 ಕೊಟ್ಟೆ.
ಶುಕ್ರವಾರ 6:30ರ ತನಕ ನನಗೋಸ್ಕರ ಕಾಯಿ.
ಅಪ್ಪನಿಗೆ ಭಾನುವಾರ 72 ವರ್ಷ ತುಂಬುತ್ತೆ.
ಬಸ್ 4:50ಕ್ಕೆ ಹೊರಡುತ್ತೆ.""",
    Language.MALAYALAM: """ഞാൻ 8:45-ന് വിളിക്കാം.
ട്രെയിൻ 9:15-നാണ്.
തിങ്കളാഴ്ച 10:30-ന് വാ.
ഡോക്ടർ 14-ാം തീയതി വരാൻ പറഞ്ഞു.
എനിക്ക് ₹500 അയച്ചു തരണം.
മരുന്ന് രാവിലെ 8:00 മണിക്കും രാത്രി 9:00 മണിക്കും കഴിക്കണം.
ഞാൻ 21-ാം തീയതി ₹1200 കൊടുത്തു.
വെള്ളിയാഴ്ച 6:30 വരെ എനിക്കുവേണ്ടി കാത്തിരിക്കണം.
അച്ഛന് ഞായറാഴ്ച 72 വയസ്സാകും.
ബസ് 4:50-ന് പുറപ്പെടും.""",
    Language.MARATHI: """मी 8:45 वाजता फोन करेन.
ट्रेन 9:15 वाजता आहे.
सोमवारी 10:30 वाजता ये.
डॉक्टरांनी 14 तारखेला बोलावलंय.
मला ₹500 पाठव.
औषध सकाळी 8:00 वाजता आणि रात्री 9:00 वाजता घे.
मी 21 तारखेला ₹1200 दिले.
शुक्रवारी 6:30 वाजेपर्यंत माझी वाट बघ.
बाबा रविवारी 72 वर्षांचे होतील.
बस 4:50 वाजता सुटते.""",
    Language.GUJARATI: """હું 8:45 વાગ્યે ફોન કરીશ.
ટ્રેન 9:15 વાગ્યે છે.
સોમવારે 10:30 વાગ્યે આવજે.
ડૉક્ટરે 14 તારીખે બોલાવ્યા છે.
મને ₹500 મોકલી દેજે.
દવા સવારે 8:00 વાગ્યે અને રાત્રે 9:00 વાગ્યે લેજે.
મેં 21 તારીખે ₹1200 આપ્યા હતા.
શુક્રવારે 6:30 વાગ્યા સુધી મારી રાહ જોજે.
પપ્પા રવિવારે 72 વર્ષના થશે.
બસ 4:50 વાગ્યે ઊપડે છે.""",
    Language.PUNJABI: """ਮੈਂ 8:45 ਵਜੇ ਫ਼ੋਨ ਕਰਾਂਗੀ।
ਟ੍ਰੇਨ 9:15 ਵਜੇ ਹੈ।
ਸੋਮਵਾਰ ਨੂੰ 10:30 ਵਜੇ ਆਈਂ।
ਡਾਕਟਰ ਨੇ 14 ਤਰੀਕ ਨੂੰ ਬੁਲਾਇਆ ਹੈ।
ਮੈਨੂੰ ₹500 ਭੇਜ ਦੇਈਂ।
ਦਵਾਈ ਸਵੇਰੇ 8:00 ਵਜੇ ਅਤੇ ਰਾਤ ਨੂੰ 9:00 ਵਜੇ ਲਈਂ।
ਮੈਂ 21 ਤਰੀਕ ਨੂੰ ₹1200 ਦਿੱਤੇ ਸੀ।
ਸ਼ੁੱਕਰਵਾਰ ਨੂੰ 6:30 ਵਜੇ ਤੱਕ ਮੇਰੀ ਉਡੀਕ ਕਰੀਂ।
ਪਾਪਾ ਐਤਵਾਰ ਨੂੰ 72 ਸਾਲ ਦੇ ਹੋ ਜਾਣਗੇ।
ਬੱਸ 4:50 ਵਜੇ ਚੱਲਦੀ ਹੈ।""",
    Language.ODIA: """ମୁଁ 8:45ଟାରେ ଫୋନ କରିବି।
ଟ୍ରେନ 9:15ଟାରେ ଅଛି।
ସୋମବାର 10:30ଟାରେ ଆସ।
ଡାକ୍ତର 14 ତାରିଖରେ ଡାକିଛନ୍ତି।
ମୋତେ ₹500 ପଠାଇଦିଅ।
ଔଷଧ ସକାଳ 8:00ଟାରେ ଆଉ ରାତି 9:00ଟାରେ ଖାଇବ।
ମୁଁ 21 ତାରିଖରେ ₹1200 ଦେଇଥିଲି।
ଶୁକ୍ରବାର 6:30ଟା ପର୍ଯ୍ୟନ୍ତ ମୋତେ ଅପେକ୍ଷା କର।
ବାପା ରବିବାର 72 ବର୍ଷର ହେବେ।
ବସ୍ 4:50ଟାରେ ଛାଡ଼େ।""",
}


class Steps(logging.Handler):
    """Counts how often the first model's answer was not used, and why."""

    def __init__(self) -> None:
        super().__init__()
        self.seen: collections.Counter[str] = collections.Counter()

    def emit(self, record: logging.LogRecord) -> None:
        self.seen[record.getMessage()] += 1


async def main(languages: list[Language], show: bool) -> None:
    sarvam, steps = voice.client(), Steps()
    logger = logging.getLogger("missucall.translate")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    logger.addHandler(steps)
    turn = iter(range(10_000))

    async def one(source: Language, target: Language, line: str, expected) -> dict:
        await asyncio.sleep(next(turn) * APART)
        started = time.perf_counter()
        text = await translate.live(
            sarvam, source, target, line, "mother", user_speaks=source is Language.ENGLISH
        )
        took = time.perf_counter() - started
        found = {"way": (source, target), "line": line, "text": text, "took": took}
        if text is None:
            return found | {"result": "not translated"}
        numbers, day = expected
        # A weekday the check doesn't recognise is for the reader: --show prints it.
        days = days_in(text, target)
        good = found_in(in_digits(text, target)) == numbers and (not days or days == {day})
        good = good and names_part_of_day(text, target) == (numbers == {"8", "9"})
        return found | {"result": "right" if good else "WRONG", "no_day": day and not days}

    work = []
    for language in languages:
        for line, other, expected in zip(
            ENGLISH, OTHERS[language].splitlines(), EXPECTED, strict=True
        ):
            work.append(one(Language.ENGLISH, language, line, expected))
            work.append(one(language, Language.ENGLISH, other, expected))
    results = await asyncio.gather(*work)
    for way in dict.fromkeys(result["way"] for result in results):
        mine = [result for result in results if result["way"] == way]
        count = {
            name: sum(result["result"] == name for result in mine)
            for name in ("right", "not translated", "WRONG")
        }
        middle = statistics.median(result["took"] for result in mine)
        longest = max(result["took"] for result in mine)
        print(f"{way[0]} > {way[1]}: {count}  {middle:.2f} s, longest {longest:.2f} s")
        for result in mine:
            if show or result["result"] != "right" or result.get("no_day"):
                print(f"    {result['result']}: {result['line']} -> {result['text']}")
    right = sum(result["result"] == "right" for result in results)
    wrong = sum(result["result"] == "WRONG" for result in results)
    print(f"{right} of {len(results)} right, {wrong} wrong, the rest asked to be said again")
    print("a model's answer was not used:", dict(steps.seen) or "never")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--language", type=Language, choices=list(OTHERS))
    parser.add_argument("--show", action="store_true", help="print every sentence")
    chosen = parser.parse_args()
    logging.basicConfig(level=logging.ERROR)
    asyncio.run(main([chosen.language] if chosen.language else list(OTHERS), chosen.show))
