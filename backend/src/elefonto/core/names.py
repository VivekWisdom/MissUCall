"""Takes the names of a circle out of what the user said, before it goes to an agent at Sarvam.

"काव्या को गुरुवार तक समय नहीं" becomes "P1 को गुरुवार तक समय नहीं", also when the name was saved as
"Kavya". Words are compared by their sound, whatever script they are in. If two people could be
meant, nothing is replaced and the user is asked. A name that isn't in the circle can't be known
here, so it stays: `/privacy` says so. No network here.
"""
# ruff: noqa: SIM905  the word lists read better as text

import re
import unicodedata
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from .decisions import TO_HINDI

# --- how a word sounds, roughly

_CONSONANTS = dict(
    zip(
        "कखगघङचछजझञटठडढणतथदधनऩपफबभमयरऱलळऴवशषसह",
        "kkggnccjjnttddnttddnnppbbmyrrlllvsssh",
        strict=True,
    )
)
_VOWELS = dict(zip("अआइईउऊऋएऐऍऎओऔऑऒ", "aaiiuureeeeoooo", strict=True))
_SIGNS = dict(zip("ािीुूृेैॅॆोौॉॊ", "aiiuureeeeoooo", strict=True))
_NASAL, _NO_VOWEL = "ंँ", "्"
# Two letters that are one sound come first.
_LATIN = {
    "chh": "c", "ch": "c", "kh": "k", "gh": "g", "jh": "j", "th": "t", "dh": "d", "ph": "p",
    "bh": "b", "sh": "s", "zh": "l", "ck": "k", "aa": "a", "ee": "i", "oo": "u", "ai": "e",
    "au": "o", "x": "ks", "q": "k", "w": "v", "f": "p", "z": "j", "c": "k",
}  # fmt: skip


@dataclass(frozen=True)
class _Sound:
    letter: str
    ends: int  # where it ends in the word as written


def _sounds(word: str) -> list[_Sound]:
    found: list[_Sound] = []

    def add(letters: str, ends: int) -> None:
        for letter in letters:
            if found and found[-1].letter == letter:
                found[-1] = _Sound(letter, ends)  # a double letter sounds the same
            else:
                found.append(_Sound(letter, ends))

    at, plain = 0, word.lower().translate(TO_HINDI)
    if len(plain) != len(word):  # a few capitals become two letters
        plain = word.translate(TO_HINDI)
    while at < len(plain):
        char, after = plain[at], plain[at + 1 : at + 2]
        if char in _CONSONANTS:
            add(_CONSONANTS[char], at + 1)
            if after == "\u093c":  # the dot under a letter
                at, after = at + 1, plain[at + 2 : at + 3]
            if after not in _SIGNS and after != _NO_VOWEL and after:
                add("a", at + 1)
        elif char in _VOWELS or char in _SIGNS:
            add((_VOWELS | _SIGNS)[char], at + 1)
        elif char in _NASAL:
            add("n", at + 1)
        elif char == _NO_VOWEL and found:
            found[-1] = _Sound(found[-1].letter, at + 1)
        elif "a" <= (bare := unicodedata.normalize("NFD", char)[0]) <= "z":
            if pair := next((one for one in _LATIN if plain.startswith(one, at)), None):
                add(_LATIN[pair], at + len(pair))
                at += len(pair)
                continue
            last_y = bare == "y" and not ("a" <= after <= "z")
            add("i" if last_y else bare, at + 1)
        at += 1
    return found


def _heard(word: str) -> str:
    return "".join(one.letter for one in _sounds(word))


_WEAK = "aeiou"
_ALIKE = {
    frozenset(pair): cost
    for cost, pairs in {
        0.2: "ei ou yi cj",
        0.25: "kg td pb bv",
        0.3: "ae ai ao au eo eu io iu cs vu",
        0.35: "js",
        0.4: "jy rd nm",
        0.5: "rl",
    }.items()
    for pair in pairs.split()
}


def _skip(letter: str) -> float:
    if letter == "a":
        return 0.2
    return 0.35 if letter in "eiouyh" else 1.0


def _far(one: str, other: str) -> float:
    """How different two words sound. 0 is the same."""
    before = [0.0]
    for letter in other:
        before.append(before[-1] + _skip(letter))
    for mine in one:
        row = [before[0] + _skip(mine)]
        for n, theirs in enumerate(other):
            change = 0 if mine == theirs else _ALIKE.get(frozenset((mine, theirs)), 1.0)
            row.append(min(before[n] + change, before[n + 1] + _skip(mine), row[n] + _skip(theirs)))
        before = row
    return before[-1]


def _near(name: str, said: str) -> float | None:
    """None if it can't be this name. A short one has to fit better: "roz" isn't Raj."""
    if not name or not said:
        return None
    if name[0] != said[0] and _ALIKE.get(frozenset((name[0], said[0])), 1.0) > 0.35:
        return None
    share = _far(name, said) / len(name)
    return share if share <= (0.12 if len(name) > 3 else 0.07) else None


# --- words around a name

# What our languages add to the end of a name: "to", "of", "with", "from" and "ji".
_ENDINGS = {
    _heard(one)
    for one in (
        "को ने का की के जी से ला चा ची चे च्या शी नी ना हून कडे साठी "
        "কে র এর য়ের দা দি দের "
        "ને નો નું ની ના થી એ ભાઈ બેન "
        "ਨੂੰ ਦਾ ਦੀ ਦੇ ਨੇ "
        "ଙ୍କୁ ଙ୍କ ଙ୍କର କୁ ର "
        "க்கு வுக்கு உக்கு யை வை ஐ இன் வின் யின் ஆல் ஓட வோட கிட்ட விடம் இடம் "
        "కి కు కోసం ని ను తో గారు గారికి గారి "
        "ಗೆ ಯನ್ನು ನ್ನು ಅನ್ನು ಯ ನ ನಿಗೆ ಅವರಿಗೆ ಅವರು "
        "ക്ക് യ്ക്ക് ന് നെ യെ ന്റെ യുടെ ഉടെ ഓട് യോട് എ ഇന് ഇനെ ഇന്റെ"
    ).split()
}
_LATIN_ENDINGS = {
    _heard(one)
    for one in "s ji ko ne ki ke ku la kku ukku vukku garu gaaru yude inte bhai ben".split()
}

# Everyday words that sound like common names: "mine" and Meena, "roz" and Raj.
_EVERYDAY = set(
    """
    a an and any are at away be busy but by call calls can could day days do does down even evening
    every for free from give go going has have he her hers him his i if in is it its just keep last
    late let like make many may me mine more morning my near never next no none not now of off on
    one only or our out please said say she so some soon take takes talk than that the their them
    then there these they this till time to today tomorrow until us wants was we week well when who
    will with work would yes you your
    monday tuesday wednesday thursday friday saturday sunday
    aaj ab abhi agle aur baat baad baje bahut bhi busy chahiye din do dopahar ek fir gaya gayi hai
    hain ho hoga hum humein iss isse jab jaise ka kab kaam kal karo karna karne kar karega karegi
    ke ki kisi ko koi kuch lekin main mai mera mere meri mujhe mujhko nahi nahin ne pe par phir raat
    rahe rahega rahegi raho roz sab sakta sakti samay se shaam shaniwar somwar mangalwar budhwar
    guruwar shukrawar raviwar itwar subah tak tab the thi tha to toh wala wale wo woh ya yeh
    """.split()
) | set(
    """
    आज अब अभी और कब कल का की के को काम करो करना करने कर करेगा करेगी में मैं मेरा मेरी मेरे मुझे नहीं
    तक तो था थी थे दिन दो दोपहर बात बाद भी रहे रहेगा रहेगी रोज़ रोज वह वो यह ये या शाम सब समय से सुबह
    है हैं हो हम हमें ने पर माना सोमवार मंगलवार बुधवार गुरुवार शुक्रवार शनिवार रविवार
    """.split()
)

# The same for the other languages, and more of Hindi. "I" and "to me" matter most: "আমি" sounds like
# Mammi, "ನನಗೆ" and "ഞാൻ" like Nani, and then a sentence about the user would be about her.
_EVERYDAY |= set(
    """
    aap aapka aapko ami amake amar amra apna apne bahar ennoda enakku enikku ente gaon ghar hafta
    hafte hamara hamare hamari hu hun humara humko mainu maine majha majhe majhi mala mane mara mari
    maru maza maze mi mora mote mujhse naan naku naaku nan nanage nanu nenu njaan njan parso phone
    tum tumhe unhe unka unki unko uska uske uski usko
    अगला अगले आप आपका आपकी आपके आपको इनको इसको इस इसे उनका उनकी उनके उनको उन्हें उस उसका उसकी उसके
    उसको उसे एक कुछ कॉल कोई कौन क्या गांव गाँव घर टाइम तुम तुम्हारा तुम्हें दोनों परसों फिर फोन फ़ोन
    बाहर मना माने मुझको मुझसे मैंने लिए सारे हफ्ता हफ्ते हफ़्ता हफ़्ते हमको हमारा हमारी हमारे हूँ हूं
    आठवडा आठवड्यात आणि आपण आपल्याला आमचा आमची आमचे आम्हाला आम्ही आहे आहेत उद्या करू करेन करेल गाव
    गावाला गावी गावात घरी जमणार जमेल ती तिचा तिला तुझा तुझी तुम्ही तुम्हाला तुला तू ते त्या त्याचा
    त्याला त्यांचा त्यांची त्यांचे त्यांना दिवस दुपारी नको नाही परवा पर्यंत बाहेर बोलायला मला माझं
    माझा माझी माझे माझ्या मी या रात्री वेळ सकाळी सगळे संध्याकाळी सर्व हा ही हे
    আজ আপনার আপনি আমরা আমাকে আমাদের আমায় আমার আমি আর আছে এই ওই ওকে ওদের ওর ওরা কথা করব করবে করুক কল
    কাল গ্রামে জন্য তাকে তাদের তার তারা তাঁকে তাঁর তিনি তুমি তোমাকে তোমার থাকবে দিন দিনে দুপুরে না নেই
    পরশু পর্যন্ত পারব পারবে পারবো ফোন বাইরে বাড়ি বিকেলে ব্যস্ত রাতে সকালে সঙ্গে সন্ধ্যায় সপ্তাহে সব
    সময় সাথে সে হবে
    அது அந்த அவங்க அவங்களுக்கு அவர் அவருக்கு அவள் அவளுக்கு அவன் அவனுக்கு இது இந்த இரவு இல்ல இல்லை
    இன்று இன்னைக்கு உங்க உன் ஊர் ஊர்ல எங்களுக்கு எல்லாம் என் எனக்கு என்னால என்னை என்னோட கால் காலை
    காலையில சாயங்காலம் நமக்கு நம்ம நா நாங்க நாங்கள் நாள் நாளை நாளைக்கு நான் நீ நீங்க நேரம் நேரமே பண்ண
    பண்ணட்டும் பேச மட்டும் மதியம் மாலை மாலையில முடியாது முடியும் வரை வரைக்கும் வாரம் வீட்ல வேணும் வேண்டாம்
    అతను అతనికి అది ఆ ఆమె ఆమెకు ఆయన ఆయనకు ఇది ఈ ఈరోజు ఉదయం ఊరు ఊళ్లో ఎల్లుండి కాదు కాల్ కాల్స్ కుదరదు
    కుదురుతుంది కొన్ని చేస్తాడు చేస్తాను చేస్తుంది తను నన్ను నా నాకు నాతో నీ నీకు నువ్వు నేను మధ్యాహ్నం మన
    మనకు మా మాకు మీ మీకు మీరు మేము రాత్రి రేపు రోజు రోజులు లేదు లేను వరకు వారం వారికి వారు వాళ్లకి వాళ్లు
    వాళ్ళు సమయం సాయంత్రం
    ಅದು ಅವನಿಗೆ ಅವನು ಅವರ ಅವರಿಗೆ ಅವರು ಅವಳಿಗೆ ಅವಳು ಆ ಆಗಲ್ಲ ಆಗುತ್ತೆ ಇಂದು ಇದು ಇಲ್ಲ ಇವತ್ತು ಈ ಊರಲ್ಲಿ ಊರು ಎಲ್ಲ ಎಲ್ಲಾ
    ಕಾಲ್ ದಿನ ನನಗೆ ನನ್ನ ನನ್ನನ್ನು ನನ್ನಿಂದ ನಮಗೆ ನಮ್ಮ ನಾಡಿದ್ದು ನಾನು ನಾಳೆ ನಾವು ನಿನಗೆ ನಿಮಗೆ ನಿಮ್ಮ ನೀನು ನೀವು ಬೆಳಿಗ್ಗೆ
    ಬೇಕು ಬೇಡ ಮಧ್ಯಾಹ್ನ ಮನೆ ಮನೆಯಲ್ಲಿ ಮಾಡಲಿ ಮಾಡ್ತಾರೆ ಮಾಡ್ತೀನಿ ರಾತ್ರಿ ವರೆಗೆ ವಾರ ಸಂಜೆ ಸಮಯ
    അത് അദ്ദേഹം അവൻ അവന് അവർ അവർക്ക് അവരുടെ അവൾ അവൾക്ക് ആ ആഴ്ച ഇത് ഇന്ന് ഇല്ല ഈ എനിക്ക് എന്നെ എന്റെ എല്ലാം
    കോളുകൾ കോൾ ചെയ്യാം ചെയ്യും ഞങ്ങൾ ഞങ്ങൾക്ക് ഞാൻ ദിവസം നമുക്ക് നമ്മൾ നമ്മുടെ നാട്ടിൽ നാളെ നിങ്ങൾ നിങ്ങൾക്ക് നീ
    പറ്റില്ല പറ്റും മറ്റന്നാൾ യാത്ര രാത്രി രാവിലെ വരെ വീട്ടിൽ വേണം വേണ്ട വൈകുന്നേരം സമയം
    અઠવાડિયું અઠવાડિયે અને અમને અમારા અમારું અમે આ આજે આપણે એ એને કરવી કરશે કરી કરીશ કામ કામમાં કાલે ગામ
    ઘરે છે તને તમને તમારું તમે તું તે તેને તેમને તેઓ દિવસ નથી નહીં પરમદિવસે ફાવશે ફાવે બધા બધું બપોરે
    બહાર બહારગામ મને મારા મારાથી મારી મારું મારે મારો રાત્રે લઈશ વાત સમય સવારે સાંજે સુધી હું
    ਅਸੀਂ ਅਤੇ ਅੱਜ ਇਸ ਇਹ ਉਸ ਉਸਨੂੰ ਉਹ ਉਹਨਾਂ ਉਹਨੂੰ ਉਨ੍ਹਾਂ ਕਰ ਕਰਨੀ ਕਰੇਗਾ ਕਰੇਗੀ ਕੋਲ ਕੱਲ ਕੱਲ੍ਹ ਘਰ ਗੱਲ ਟਾਈਮ
    ਤੁਸੀਂ ਤੁਹਾਡਾ ਤੁਹਾਨੂੰ ਤੂੰ ਤੇ ਤੈਨੂੰ ਤੱਕ ਦਿਨ ਦੁਪਹਿਰੇ ਨਹੀਂ ਪਰਸੋਂ ਪਿੰਡ ਬਾਹਰ ਮੇਰਾ ਮੇਰੀ ਮੇਰੀਆਂ ਮੇਰੇ ਮੈਂ
    ਮੈਨੂੰ ਰਾਤ ਸਭ ਸਮਾਂ ਸਵੇਰੇ ਸ਼ਾਮ ਸਾਡਾ ਸਾਡੀ ਸਾਡੇ ਸਾਨੂੰ ਸਾਰੇ ਹਨ ਹਫ਼ਤਾ ਹਫ਼ਤੇ ਹੈ
    ଅଛନ୍ତି ଅଛି ଆଜି ଆପଣ ଆପଣଙ୍କ ଆମକୁ ଆମର ଆମେ ଏ ଏବଂ ଏହା ଏହି ଓ କଥା କରିବ କରିବି କାଲି ଗାଁ ଗାଁକୁ ଘରେ ତାଙ୍କ
    ତାଙ୍କର ତାଙ୍କୁ ତାର ତୁ ତୁମର ତୁମେ ଦିନ ନାହିଁ ପଅରଦିନ ପର୍ଯ୍ୟନ୍ତ ବାହାରେ ମୁଁ ମୋ ମୋତେ ମୋର ରାତିରେ ସକାଳେ
    ସନ୍ଧ୍ୟାରେ ସପ୍ତାହ ସପ୍ତାହରେ ସବୁ ସମୟ ସେ ସେମାନେ ସେମାନଙ୍କୁ ହେବ
    """.split()
)
_EVERYDAY = {unicodedata.normalize("NFC", one) for one in _EVERYDAY}  # as `hide` reads them

# "Ravivar" is Sunday, not Ravi. Many languages write them alike, with endings of their own.
_WEEKDAYS = [
    _heard(one) for one in "ravivar somvar mangalvar budhvar guruvar shukravar shanivar".split()
]

# How people call the ones they are related to. A word may mean more than one: "nana" is a
# grandfather in Hindi and a father in Telugu.
_FAMILY = {
    "mother": "mother mom mum mummy mommy mammi maa mama amma ammi mataji माँ मां मम्मी अम्मा অম্মা মা "
    "মাকে ମା બા મમ્મી ਮਾਂ ਮੰਮੀ அம்மா అమ్మ ಅಮ್ಮ അമ്മ",
    "father": "father dad daddy papa pappa pitaji baba abbu appa nanna bapuji achan पापा पिताजी बाबा "
    "বাবা ବାପା પપ્પા ਪਾਪਾ ਪਿਤਾ அப்பா నాన్న ಅಪ್ಪ അച്ഛൻ",
    "grandmother": "grandmother grandma granny nani dadi dida thakuma ajji aaji paati ammamma "
    "नानी दादी आजी দিদা ঠাকুমা ଆଈ નાની દાદી ਨਾਨੀ ਦਾਦੀ பாட்டி అమ్మమ్మ నానమ్మ ಅಜ್ಜಿ അമ്മൂമ്മ",
    "grandfather": "grandfather grandpa nana dada dadaji nanaji dadu thatha ajoba tatayya ajja "
    "नाना दादा दादाजी नानाजी आजोबा দাদু ଅଜା નાના દાદા ਨਾਨਾ ਦਾਦਾ தாத்தா తాతయ్య ಅಜ್ಜ അപ്പൂപ്പൻ",
    "sister": "sister didi behen behan akka tai बहन दीदी दिदि ताई দিদি বোন ଅପା બહેન ਭੈਣ அக்கா అక్క ಅಕ್ಕ "
    "ചേച്ചി",
    "brother": "brother bhaiya bhai anna भाई भैया দাদা ভাই ଭାଇ ભાઈ ਭਰਾ அண்ணா అన్నయ్య ಅಣ್ಣ ചേട്ടൻ",
    "wife": "wife पत्नी",
    "husband": "husband पति",
    "son": "son beta बेटा",
    "daughter": "daughter beti बेटी",
    "aunt": "aunt aunty chachi mausi bua चाची मौसी बुआ",
    "uncle": "uncle chacha mama mamaji चाचा मामा",
}
_BY_SOUND: dict[str, set[str]] = {}
for _relation, _words in _FAMILY.items():
    for _word in _words.split():
        _BY_SOUND.setdefault(_heard(_word), set()).add(_relation)
# Not a name alone: "Sunita Aunty" is one person, "Aunty" could be several.
_TITLES = {_heard(one) for one in "aunty uncle bhai ben ji didi mr mrs dr आंटी अंकल भाई जी".split()}

_JOINERS = "\u200c\u200d"
_WORD = re.compile(rf"[^\W\d_](?:[^\W\d_]|[\u0300-\u036f\u0900-\u0d7f{_JOINERS}])*")
_NUMBER = re.compile(r"\+?\d{7,}|\+?\d(?:[\s().-]{0,2}\d){8,}")
_ADDRESS = re.compile(r"\S+@\S+|https?://\S+")


@dataclass(frozen=True)
class Known:
    """Someone in the circle."""

    label: str
    name: str
    relation: str = ""  # only for the ones who are called


@dataclass(frozen=True)
class Hidden:
    text: str
    # A word that could mean several people, and their labels. Then the text must not be sent.
    unclear: str | None = None
    could_be: tuple[str, ...] = ()


def _phrases(name: str) -> list[tuple[str, ...]]:
    """The whole name, and each word of it that names them alone."""
    words = _WORD.findall(unicodedata.normalize("NFC", name))
    heard = [_heard(one) for one in words]
    alone = [(one,) for one in heard if len(one) > 1 and one not in _TITLES]
    return [tuple(heard), *([] if len(heard) == 1 else alone)]


def _stems(word: str) -> Iterable[tuple[str, int, float]]:
    """The word, and what is left of it without an ending: how it sounds, where that stops, and a
    little against the shorter ones."""
    sounds = _sounds(word)
    heard = "".join(one.letter for one in sounds)
    yield heard, len(word), 0.0
    endings = _LATIN_ENDINGS if word.isascii() else _ENDINGS
    for cut in range(3, len(sounds)):
        if heard[cut:] in endings:
            yield heard[:cut], sounds[cut - 1].ends, 0.02


def _fits(phrase: tuple[str, ...], words: Sequence[str]) -> tuple[float, int] | None:
    """How well these words are that name, and where the name stops in the last one."""
    total = 0.0
    for name, word in zip(phrase[:-1], words[:-1], strict=True):
        near = _near(name, _heard(word))
        if near is None:
            return None
        total += near
    ends = [
        (near + more, stop)
        for heard, stop, more in _stems(words[-1])
        if (near := _near(phrase[-1], heard)) is not None
    ]
    if not ends:
        return None
    near, stop = min(ends)
    return total + near, stop


def _is_weekday(word: str) -> bool:
    heard = _heard(word)
    return any(_near(day, heard[: len(day)]) is not None for day in _WEEKDAYS)


def _starts_like(phrase: tuple[str, ...], word: str) -> bool:
    """Perhaps the name with an ending we don't know, or another name: "Kavita" beside Kavi."""
    name, heard = phrase[0], _heard(word)
    near = _near(name, heard[: len(name)]) if len(name) > 3 and len(heard) > len(name) else None
    return len(phrase) == 1 and near is not None and near <= 0.07


def said_as(word: str) -> str:
    """One word in the form that an answer to "Who is ...?" refers to."""
    return _heard(unicodedata.normalize("NFC", word))


def hide(said: str, known: Sequence[Known], meant: Mapping[str, str] | None = None) -> Hidden:
    """`meant` has the user's answers: which label a word stands for."""
    meant = meant or {}
    text = _ADDRESS.sub("…", _NUMBER.sub("…", unicodedata.normalize("NFC", said)))
    found = list(_WORD.finditer(text))
    words = [one.group() for one in found]
    names = [(one.label, one.name, _phrases(one.name)) for one in known]
    exact = {part.casefold() for one in known for part in _WORD.findall(one.name)}
    longest = max((len(each) for _, _, phrases in names for each in phrases), default=1)

    put: list[tuple[int, int, str]] = []  # from, to, label
    at, is_name = 0, [False] * len(words)
    while at < len(words):
        fits: dict[str, tuple[float, int]] = {}
        size = 1
        for size in range(min(longest, len(words) - at), 0, -1):
            part = words[at : at + size]
            everyday = part[0].casefold() in _EVERYDAY or _is_weekday(part[0])
            if size == 1 and everyday and part[0].casefold() not in exact:
                same = sorted(one for one, _, all_ in names if (_heard(part[0]),) in all_)
                if not same:
                    continue
                if meant.get(said_as(part[0])) not in same:  # "তারা" is "they", and Tara
                    return Hidden(text, part[0], tuple(same))
            for label, _, phrases in names:
                scores = [
                    score
                    for phrase in phrases
                    if len(phrase) == size and (score := _fits(phrase, part))
                ]
                if scores:
                    fits[label] = min(scores)
            if fits:
                break
            if size == 1:
                alike = {
                    one for one, _, all_ in names if any(_starts_like(p, part[0]) for p in all_)
                }
                if alike and (label := meant.get(said_as(part[0]))) in alike:
                    fits[label] = (0.0, len(part[0]))
                elif alike:
                    return Hidden(text, part[0], tuple(sorted(alike)))
        if not fits:
            at += 1
            continue
        start, last = found[at].start(), found[at + size - 1]
        spoken = text[start : last.end()]
        label = _choose(fits, meant.get(said_as(spoken)))
        if label is None:  # written just as one of them is saved, with or without an ending
            as_saved = [
                one.label
                for one in known
                if one.label in fits
                and text[start : last.start() + fits[one.label][1]].casefold()
                in {one.name.casefold(), *map(str.casefold, _WORD.findall(one.name))}
            ]
            label = as_saved[0] if len(as_saved) == 1 else None
        if label is None:
            return Hidden(text, spoken, tuple(sorted(fits)))
        put.append((start, last.start() + fits[label][1], label))
        is_name[at : at + size] = [True] * size
        at += size

    for at, word in enumerate(words):  # "Papa", when nobody is called that
        beside = is_name[max(0, at - 1) : at + 2]
        if any(beside) or word.casefold() in _EVERYDAY:
            continue
        for heard, stop, _ in _stems(word):
            relations = _BY_SOUND.get(heard, set())
            those = {one.label: (0.0, stop) for one in known if one.relation in relations}
            if those:
                label = _choose(those, meant.get(said_as(word)))
                if label is None:
                    return Hidden(text, word, tuple(sorted(those)))
                put.append((found[at].start(), found[at].start() + stop, label))
                break

    for start, end, label in sorted(put, reverse=True):
        rest = text[end:]
        joined = "-" if rest[:1] and _WORD.match(f"a{rest[0]}").end() > 1 else ""
        text = f"{text[:start]}{label}{joined}{rest.lstrip(_JOINERS)}"
    text = re.sub(r"\b([PC]\d+)(?: \1\b)+", r"\1", text)
    return Hidden(text)


def _choose(fits: Mapping[str, object], answer: str | None) -> str | None:
    """The one that is meant, or None if it could be more than one."""
    if answer in fits:
        return answer
    return next(iter(fits)) if len(fits) == 1 else None
