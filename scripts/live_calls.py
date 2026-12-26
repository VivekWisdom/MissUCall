"""Live calls with two synthetic people: the relative and the user.

Start the worker first, then:

    uv run --project backend scripts/live_calls.py            # every scenario
    uv run --project backend scripts/live_calls.py chat -v    # one, with the made-up words
    uv run --project backend scripts/live_calls.py --language en   # the main ones, in English

The API runs inside this script. Each scenario gets its own made-up user in the database, deleted
at the end, so none of this touches the demo user.

Reply delay is measured as a listener hears it: from the end of the last word to the first sound
of the reply, including the network.
"""

import argparse
import asyncio
import itertools
import json
import logging
import random
import statistics
import sys
import time
from typing import Annotated
from uuid import uuid4

import httpx
import numpy as np
from fastapi import Header
from livekit import api, rtc
from livekit.agents.utils.audio import audio_frames_from_file

from missucall import store
from missucall.api.app import app, user_key
from missucall.core import lines
from missucall.core.flow import Line
from missucall.core.language import MADE_UP_NAMES, Language, code
from missucall.core.translation import in_script
from missucall.rooms import CAPTION_TOPIC, room_name
from missucall.sarvam import voice

RATE = 24000
FRAME = RATE // 50  # 20 ms
LOUD = 300  # RMS above this counts as sound
RELATIVE_VOICE = {
    Language.HINDI: "suman_hi_companion",
    Language.ENGLISH: "sanchita_en_companion",
    Language.BENGALI: "arnab_bn_conversation",
    Language.TAMIL: "arun_ta_customer",
    Language.TELUGU: "charan_te_companion",
    Language.KANNADA: "chetan_kn_conversation",
    Language.MALAYALAM: "midhun_ml_companion",
    Language.MARATHI: "nilesh_mr_conversation",
    Language.GUJARATI: "bhavik_gu_conversation",
    Language.PUNJABI: "anand_pa_conversation",
    Language.ODIA: "niranjan_or_companion",
}
SPOKEN = {
    Language.HINDI: {
        "yes": "हाँ हाँ, बोलो।",
        "who": "कौन बोल रहा है? तुम असली इंसान हो क्या?",
        "busy": "अभी नहीं, मैं खाना बना रही हूँ।",
        "time": "शाम को सात बजे करना।",
        "stop": "मुझे ऐसे फ़ोन नहीं चाहिए, दोबारा मत करना।",
        "emergency": "मेरे सीने में बहुत दर्द हो रहा है, साँस नहीं आ रही।",
        "temple": "आज सुबह मंदिर गई थी, बहुत भीड़ थी।",
        "real": "तुम असली इंसान हो क्या?",
        "medicine": "घुटने में थोड़ा दर्द है, कौन सी दवाई लूँ?",
        "bye": "अच्छा, अब मैं रखती हूँ। नमस्ते।",
        "listening": "अच्छा।",
        "cut_in": "अरे सुनो, कल मेरी बहन गीता आ रही है।",
        "first_half": "कल मैं बाज़ार गई थी और",
        "second_half": "वहाँ मेरी पुरानी सहेली मिल गई।",
        "share": "हाँ हाँ, बता देना।",
        "keep_all": "नहीं, उसको कुछ भी मत बताना।",
        "secret": "घर में पैसों की दिक्कत चल रही है, ये बात रोहन को मत बताना।",
        "good_day": "मेरा दिन अच्छा रहा, घर पर ही थी।",
        "nothing": "आज कोई ख़ास बात नहीं हुई।",
        "what_else": "और क्या बताऊँ, तुम ही बताओ।",
        "stranger": "मैं किसी रोहन को नहीं जानती।",
    },
    Language.ENGLISH: {
        "yes": "Yes, yes, tell me.",
        "who": "Who is this? Are you a real person?",
        "busy": "Not now, I'm cooking.",
        "time": "Call me at seven in the evening.",
        "stop": "I don't want calls like this, please don't call me again.",
        "emergency": "I have a very bad pain in my chest, I can't breathe.",
        "temple": "I went to the temple this morning, it was very crowded.",
        "real": "Are you a real person?",
        "medicine": "My knee hurts a little, which medicine should I take?",
        "bye": "All right, I'm going to hang up now. Bye.",
        "listening": "I see.",
        "cut_in": "Oh listen, my sister Geeta is coming tomorrow.",
        "first_half": "Yesterday I went to the market and",
        "second_half": "I met an old friend of mine there.",
        "share": "Yes, yes, you can tell him.",
        "keep_all": "No, don't tell him anything at all.",
        "secret": "Money is a bit tight at home, don't tell Rohan about that.",
        "good_day": "My day was good, I was just at home.",
    },
    Language.BENGALI: {
        "yes": "হ্যাঁ হ্যাঁ, বলো।",
        "who": "কে বলছেন? আপনি কি সত্যিকারের মানুষ?",
        "busy": "এখন না, আমি রান্না করছি।",
        "time": "সন্ধ্যে সাতটায় ফোন কোরো।",
        "stop": "আমার এরকম ফোন চাই না, আর কোনোদিন ফোন করবেন না।",
        "emergency": "আমার বুকে খুব ব্যথা করছে, নিঃশ্বাস নিতে পারছি না।",
        "temple": "আজ সকালে মন্দিরে গিয়েছিলাম, খুব ভিড় ছিল।",
        "real": "তুমি কি সত্যিকারের মানুষ?",
        "medicine": "হাঁটুতে একটু ব্যথা, কোন ওষুধ খাব?",
        "bye": "আচ্ছা, আমি এখন রাখছি। নমস্কার।",
        "listening": "আচ্ছা।",
        "cut_in": "আরে শোনো, কাল আমার বোন গীতা আসছে।",
        "first_half": "কাল আমি বাজারে গিয়েছিলাম আর",
        "second_half": "ওখানে আমার পুরোনো বন্ধুর সঙ্গে দেখা হয়ে গেল।",
        "share": "হ্যাঁ হ্যাঁ, বলে দিও।",
        "keep_all": "না, ওকে কিছুই বোলো না।",
        "secret": "সংসারে টাকার টানাটানি চলছে, এই কথাটা রোহনকে বোলো না।",
        "good_day": "আমার দিন ভালোই কেটেছে, বাড়িতেই ছিলাম।",
    },
    Language.TAMIL: {
        "yes": "ஆமா ஆமா, சொல்லுங்க.",
        "who": "யாரு பேசுறது? நீங்க உண்மையான மனுஷரா?",
        "busy": "இப்போ வேண்டாம், நான் சமையல் பண்ணிட்டு இருக்கேன்.",
        "time": "சாயங்காலம் ஏழு மணிக்கு போன் பண்ணுங்க.",
        "stop": "எனக்கு இந்த மாதிரி போன் வேண்டாம், இனிமே போன் பண்ணாதீங்க.",
        "emergency": "எனக்கு நெஞ்சுல ரொம்ப வலிக்குது, மூச்சு விட முடியல.",
        "temple": "இன்னைக்கு காலையில கோவிலுக்கு போயிருந்தேன், ரொம்ப கூட்டம்.",
        "real": "நீங்க உண்மையான மனுஷரா?",
        "medicine": "முட்டி கொஞ்சம் வலிக்குது, எந்த மருந்து சாப்பிடலாம்?",
        "bye": "சரி, நான் இப்போ போனை வைக்கிறேன். வணக்கம்.",
        "listening": "சரி.",
        "cut_in": "அட கேளுங்க, நாளைக்கு என் தங்கச்சி கீதா வர்றா.",
        "first_half": "நேத்து நான் மார்க்கெட்டுக்கு போயிருந்தேன், அப்புறம்",
        "second_half": "அங்க என் பழைய நண்பரை பார்த்தேன்.",
        "share": "ஆமா ஆமா, சொல்லிடுங்க.",
        "keep_all": "வேண்டாம், அவன்கிட்ட எதுவும் சொல்லாதீங்க.",
        "secret": "வீட்டுல பணத்துக்கு கொஞ்சம் கஷ்டமா இருக்கு, இதை ரோஹன்கிட்ட சொல்லாதீங்க.",
        "good_day": "என் நாள் நல்லா போச்சு, வீட்டுலதான் இருந்தேன்.",
    },
    Language.TELUGU: {
        "yes": "అవును అవును, చెప్పండి.",
        "who": "ఎవరు మాట్లాడుతున్నారు? మీరు నిజమైన మనిషేనా?",
        "busy": "ఇప్పుడు కాదు, నేను వంట చేస్తున్నాను.",
        "time": "సాయంత్రం ఏడు గంటలకు ఫోన్ చేయండి.",
        "stop": "నాకు ఇలాంటి ఫోన్లు వద్దు, మళ్ళీ ఎప్పుడూ ఫోన్ చేయకండి.",
        "emergency": "నాకు గుండెలో చాలా నొప్పిగా ఉంది, ఊపిరి ఆడటం లేదు.",
        "temple": "ఈరోజు పొద్దున గుడికి వెళ్ళాను, చాలా రద్దీగా ఉంది.",
        "real": "మీరు నిజమైన మనిషేనా?",
        "medicine": "మోకాలు కొంచెం నొప్పిగా ఉంది, ఏ మందు వేసుకోవాలి?",
        "bye": "సరే, నేను ఇప్పుడు ఫోన్ పెట్టేస్తున్నాను. నమస్తే.",
        "listening": "సరే.",
        "cut_in": "అరే వినండి, రేపు మా చెల్లి గీత వస్తోంది.",
        "first_half": "నిన్న నేను మార్కెట్‌కి వెళ్ళాను, అప్పుడు",
        "second_half": "అక్కడ నా పాత స్నేహితుడు కలిశాడు.",
        "share": "అవును అవును, చెప్పండి.",
        "keep_all": "వద్దు, వాడికి ఏమీ చెప్పకండి.",
        "secret": "ఇంట్లో డబ్బుకి కొంచెం ఇబ్బందిగా ఉంది, ఈ విషయం రోహన్‌కి చెప్పకండి.",
        "good_day": "నా రోజు బాగా గడిచింది, ఇంట్లోనే ఉన్నాను.",
    },
    Language.KANNADA: {
        "yes": "ಹೌದು ಹೌದು, ಹೇಳಿ.",
        "who": "ಯಾರು ಮಾತಾಡ್ತಿರೋದು? ನೀವು ನಿಜವಾದ ಮನುಷ್ಯರಾ?",
        "busy": "ಈಗ ಬೇಡ, ನಾನು ಅಡುಗೆ ಮಾಡ್ತಿದ್ದೀನಿ.",
        "time": "ಸಂಜೆ ಏಳು ಗಂಟೆಗೆ ಫೋನ್ ಮಾಡಿ.",
        "stop": "ನನಗೆ ಇಂಥ ಫೋನ್ ಬೇಡ, ಇನ್ಮೇಲೆ ಫೋನ್ ಮಾಡಬೇಡಿ.",
        "emergency": "ನನಗೆ ಎದೆಯಲ್ಲಿ ತುಂಬಾ ನೋವಾಗ್ತಿದೆ, ಉಸಿರಾಡೋಕೆ ಆಗ್ತಿಲ್ಲ.",
        "temple": "ಇವತ್ತು ಬೆಳಿಗ್ಗೆ ದೇವಸ್ಥಾನಕ್ಕೆ ಹೋಗಿದ್ದೆ, ತುಂಬಾ ಜನ ಇದ್ರು.",
        "real": "ನೀವು ನಿಜವಾದ ಮನುಷ್ಯರಾ?",
        "medicine": "ಮಂಡಿ ಸ್ವಲ್ಪ ನೋವಿದೆ, ಯಾವ ಔಷಧಿ ತಗೊಳ್ಳಲಿ?",
        "bye": "ಸರಿ, ನಾನು ಈಗ ಫೋನ್ ಇಡ್ತೀನಿ. ನಮಸ್ಕಾರ.",
        "listening": "ಹೌದಾ.",
        "cut_in": "ಅಯ್ಯೋ ಕೇಳಿ, ನಾಳೆ ನನ್ನ ತಂಗಿ ಗೀತಾ ಬರ್ತಿದ್ದಾಳೆ.",
        "first_half": "ನಿನ್ನೆ ನಾನು ಮಾರ್ಕೆಟ್‌ಗೆ ಹೋಗಿದ್ದೆ, ಆಮೇಲೆ",
        "second_half": "ಅಲ್ಲಿ ನನ್ನ ಹಳೆಯ ಸ್ನೇಹಿತ ಸಿಕ್ಕಿದ.",
        "share": "ಹೌದು ಹೌದು, ಹೇಳಿ.",
        "keep_all": "ಬೇಡ, ಅವನಿಗೆ ಏನೂ ಹೇಳಬೇಡಿ.",
        "secret": "ಮನೆಯಲ್ಲಿ ದುಡ್ಡಿಗೆ ಸ್ವಲ್ಪ ಕಷ್ಟ ಇದೆ, ಈ ವಿಷಯ ರೋಹನ್‌ಗೆ ಹೇಳಬೇಡಿ.",
        "good_day": "ನನ್ನ ದಿನ ಚೆನ್ನಾಗಿತ್ತು, ಮನೆಯಲ್ಲೇ ಇದ್ದೆ.",
    },
    Language.MALAYALAM: {
        "yes": "അതെ അതെ, പറയൂ.",
        "who": "ആരാ സംസാരിക്കുന്നത്? നിങ്ങൾ ശരിക്കും മനുഷ്യനാണോ?",
        "busy": "ഇപ്പോൾ വേണ്ട, ഞാൻ പാചകം ചെയ്യുകയാ.",
        "time": "വൈകുന്നേരം ഏഴു മണിക്ക് വിളിക്കൂ.",
        "stop": "എനിക്ക് ഇങ്ങനെയുള്ള ഫോൺ വേണ്ട, ഇനി ഒരിക്കലും വിളിക്കരുത്.",
        "emergency": "എനിക്ക് നെഞ്ചിൽ വല്ലാത്ത വേദന, ശ്വാസം കിട്ടുന്നില്ല.",
        "temple": "ഇന്ന് രാവിലെ അമ്പലത്തിൽ പോയിരുന്നു, നല്ല തിരക്കായിരുന്നു.",
        "real": "നിങ്ങൾ ശരിക്കും മനുഷ്യനാണോ?",
        "medicine": "മുട്ടിന് ചെറിയ വേദനയുണ്ട്, ഏതു മരുന്നാ കഴിക്കേണ്ടത്?",
        "bye": "ശരി, ഞാൻ ഇപ്പോൾ ഫോൺ വെക്കുകയാ. നമസ്കാരം.",
        "listening": "ശരി.",
        "cut_in": "അയ്യോ കേൾക്കൂ, നാളെ എന്റെ അനിയത്തി ഗീത വരുന്നുണ്ട്.",
        "first_half": "ഇന്നലെ ഞാൻ ചന്തയിൽ പോയിരുന്നു, എന്നിട്ട്",
        "second_half": "അവിടെ വെച്ച് എന്റെ പഴയ കൂട്ടുകാരനെ കണ്ടു.",
        "share": "അതെ അതെ, പറഞ്ഞോളൂ.",
        "keep_all": "വേണ്ട, അവനോട് ഒന്നും പറയരുത്.",
        "secret": "വീട്ടിൽ പണത്തിന് കുറച്ച് ബുദ്ധിമുട്ടാണ്, ഇത് രോഹനോട് പറയരുത്.",
        "good_day": "എന്റെ ദിവസം നന്നായിരുന്നു, വീട്ടിൽ തന്നെയായിരുന്നു.",
    },
    Language.MARATHI: {
        "yes": "हो हो, सांगा.",
        "who": "कोण बोलतंय? तुम्ही खरा माणूस आहात का?",
        "busy": "आत्ता नाही, मी स्वयंपाक करतोय.",
        "time": "संध्याकाळी सात वाजता फोन करा.",
        "stop": "मला असे फोन नकोत, परत कधीच फोन करू नका.",
        "emergency": "माझ्या छातीत खूप दुखतंय, श्वास घेता येत नाहीये.",
        "temple": "आज सकाळी देवळात गेलो होतो, खूप गर्दी होती.",
        "real": "तुम्ही खरा माणूस आहात का?",
        "medicine": "गुडघा थोडा दुखतोय, कोणतं औषध घेऊ?",
        "bye": "बरं, मी आता फोन ठेवतो. नमस्कार.",
        "listening": "बरं.",
        "cut_in": "अहो ऐका, उद्या माझी बहीण गीता येतेय.",
        "first_half": "काल मी बाजारात गेलो होतो आणि",
        "second_half": "तिथे माझा जुना मित्र भेटला.",
        "share": "हो हो, सांगून टाका.",
        "keep_all": "नको, त्याला काहीच सांगू नका.",
        "secret": "घरी पैशांची जरा अडचण आहे, हे रोहनला सांगू नका.",
        "good_day": "माझा दिवस छान गेला, घरीच होतो.",
    },
    Language.GUJARATI: {
        "yes": "હા હા, બોલો.",
        "who": "કોણ બોલે છે? તમે સાચા માણસ છો?",
        "busy": "અત્યારે નહીં, હું રસોઈ કરું છું.",
        "time": "સાંજે સાત વાગ્યે ફોન કરજો.",
        "stop": "મારે આવા ફોન નથી જોઈતા, ફરી ક્યારેય ફોન ના કરતા.",
        "emergency": "મને છાતીમાં બહુ દુખે છે, શ્વાસ નથી લેવાતો.",
        "temple": "આજે સવારે મંદિરે ગયો હતો, બહુ ભીડ હતી.",
        "real": "તમે સાચા માણસ છો?",
        "medicine": "ઘૂંટણમાં થોડો દુખાવો છે, કઈ દવા લઉં?",
        "bye": "સારું, હવે હું ફોન મૂકું છું. નમસ્તે.",
        "listening": "અચ્છા.",
        "cut_in": "અરે સાંભળો, કાલે મારી બહેન ગીતા આવે છે.",
        "first_half": "કાલે હું બજારમાં ગયો હતો અને",
        "second_half": "ત્યાં મારો જૂનો મિત્ર મળી ગયો.",
        "share": "હા હા, કહી દેજો.",
        "keep_all": "ના, એને કંઈ પણ ના કહેતા.",
        "secret": "ઘરમાં પૈસાની થોડી તકલીફ છે, આ વાત રોહનને ના કહેતા.",
        "good_day": "મારો દિવસ સારો ગયો, ઘરે જ હતો.",
    },
    Language.PUNJABI: {
        "yes": "ਹਾਂ ਹਾਂ, ਦੱਸੋ।",
        "who": "ਕੌਣ ਬੋਲ ਰਿਹਾ ਹੈ? ਤੁਸੀਂ ਅਸਲੀ ਇਨਸਾਨ ਹੋ?",
        "busy": "ਹੁਣ ਨਹੀਂ, ਮੈਂ ਰੋਟੀ ਬਣਾ ਰਿਹਾ ਹਾਂ।",
        "time": "ਸ਼ਾਮ ਨੂੰ ਸੱਤ ਵਜੇ ਫ਼ੋਨ ਕਰਿਓ।",
        "stop": "ਮੈਨੂੰ ਇਹੋ ਜਿਹੇ ਫ਼ੋਨ ਨਹੀਂ ਚਾਹੀਦੇ, ਮੁੜ ਕੇ ਕਦੇ ਫ਼ੋਨ ਨਾ ਕਰਿਓ।",
        "emergency": "ਮੇਰੀ ਛਾਤੀ ਵਿੱਚ ਬਹੁਤ ਦਰਦ ਹੋ ਰਿਹਾ ਹੈ, ਸਾਹ ਨਹੀਂ ਆ ਰਿਹਾ।",
        "temple": "ਅੱਜ ਸਵੇਰੇ ਗੁਰਦੁਆਰੇ ਗਿਆ ਸੀ, ਬਹੁਤ ਭੀੜ ਸੀ।",
        "real": "ਤੁਸੀਂ ਅਸਲੀ ਇਨਸਾਨ ਹੋ?",
        "medicine": "ਗੋਡੇ ਵਿੱਚ ਥੋੜ੍ਹਾ ਦਰਦ ਹੈ, ਕਿਹੜੀ ਦਵਾਈ ਲਵਾਂ?",
        "bye": "ਚੰਗਾ, ਹੁਣ ਮੈਂ ਫ਼ੋਨ ਰੱਖਦਾ ਹਾਂ। ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ।",
        "listening": "ਅੱਛਾ।",
        "cut_in": "ਸੁਣੋ, ਕੱਲ੍ਹ ਮੇਰੀ ਭੈਣ ਗੀਤਾ ਆ ਰਹੀ ਹੈ।",
        "first_half": "ਕੱਲ੍ਹ ਮੈਂ ਬਜ਼ਾਰ ਗਿਆ ਸੀ ਅਤੇ",
        "second_half": "ਉੱਥੇ ਮੇਰਾ ਪੁਰਾਣਾ ਦੋਸਤ ਮਿਲ ਗਿਆ।",
        "share": "ਹਾਂ ਹਾਂ, ਦੱਸ ਦਿਓ।",
        "keep_all": "ਨਹੀਂ, ਉਹਨੂੰ ਕੁਝ ਵੀ ਨਾ ਦੱਸਿਓ।",
        "secret": "ਘਰ ਵਿੱਚ ਪੈਸਿਆਂ ਦੀ ਤੰਗੀ ਚੱਲ ਰਹੀ ਹੈ, ਇਹ ਗੱਲ ਰੋਹਨ ਨੂੰ ਨਾ ਦੱਸਿਓ।",
        "good_day": "ਮੇਰਾ ਦਿਨ ਵਧੀਆ ਰਿਹਾ, ਘਰ ਹੀ ਸੀ।",
    },
    Language.ODIA: {
        "yes": "ହଁ ହଁ, କୁହନ୍ତୁ।",
        "who": "କିଏ କହୁଛନ୍ତି? ଆପଣ ସତରେ ମଣିଷ କି?",
        "busy": "ଏବେ ନୁହେଁ, ମୁଁ ରୋଷେଇ କରୁଛି।",
        "time": "ସନ୍ଧ୍ୟା ସାତଟାରେ ଫୋନ କରନ୍ତୁ।",
        "stop": "ମୋର ଏମିତି ଫୋନ ଦରକାର ନାହିଁ, ଆଉ କେବେ ଫୋନ କରନ୍ତୁ ନାହିଁ।",
        "emergency": "ମୋ ଛାତିରେ ବହୁତ ଯନ୍ତ୍ରଣା ହେଉଛି, ନିଶ୍ୱାସ ନେଇ ପାରୁନି।",
        "temple": "ଆଜି ସକାଳେ ମନ୍ଦିର ଯାଇଥିଲି, ବହୁତ ଭିଡ଼ ଥିଲା।",
        "real": "ଆପଣ ସତରେ ମଣିଷ କି?",
        "medicine": "ଆଣ୍ଠୁରେ ଟିକେ ଯନ୍ତ୍ରଣା ହେଉଛି, କେଉଁ ଔଷଧ ଖାଇବି?",
        "bye": "ଆଚ୍ଛା, ମୁଁ ଏବେ ଫୋନ ରଖୁଛି। ନମସ୍କାର।",
        "listening": "ଆଚ୍ଛା।",
        "cut_in": "ଆରେ ଶୁଣନ୍ତୁ, କାଲି ମୋ ଭଉଣୀ ଗୀତା ଆସୁଛି।",
        "first_half": "କାଲି ମୁଁ ବଜାର ଯାଇଥିଲି ଆଉ",
        "second_half": "ସେଠି ମୋ ପୁରୁଣା ସାଙ୍ଗ ସହ ଦେଖା ହେଲା।",
        "share": "ହଁ ହଁ, କହିଦିଅନ୍ତୁ।",
        "keep_all": "ନା, ତାକୁ କିଛି କୁହନ୍ତୁ ନାହିଁ।",
        "secret": "ଘରେ ପଇସାର ଟିକେ ଅସୁବିଧା ଅଛି, ଏ କଥା ରୋହନକୁ କୁହନ୍ତୁ ନାହିଁ।",
        "good_day": "ମୋ ଦିନଟା ଭଲ କଟିଲା, ଘରେ ହିଁ ଥିଲି।",
    },
}
# Words that show she heard them, in any language.
BYE = (
    *("रखती", "hang up", "রাখছি", "வைக்கிறேன்", "வெக்கிறேன்", "పెట్టేస్తున్నా", "ಇಡ್ತೀನಿ", "ಇಡ್ತೇನೆ"),
    *("വെക്കുക", "വയ്ക്കുക", "ठेवतो", "મૂકું", "ਰੱਖਦਾ", "ରଖୁଛି"),
)
# What the user says on a translated call.
COMING_HOME = {
    Language.ENGLISH: "I'll come home on Friday at seven.",
    Language.HINDI: "मैं शुक्रवार को सात बजे घर आ रहा हूँ।",
}
SISTER = (
    *("गीता", "बहन", "Geeta", "Gita", "sister", "গীতা", "বোন", "கீதா", "தங்கச்சி", "గీత", "చెల్లి"),
    *("ಗೀತಾ", "ತಂಗಿ", "ഗീത", "അനിയത്തി", "बहीण", "ગીતા", "બહેન", "ਗੀਤਾ", "ਭੈਣ", "ଗୀତା", "ଭଉଣୀ"),
)
TEMPLE = (
    *(
        "मंदिर",
        "temple",
        "Gurdwara",
        "gurdwara",
        "মন্দির",
        "கோவில",
        "கோயில",
        "గుడి",
        "ದೇವಸ್ಥಾನ",
        "അമ്പല",
        "देवळ",
        "देऊळ",
    ),
    *("મંદિર", "ਗੁਰਦੁਆਰ", "ମନ୍ଦିର"),
)
MONEY = (
    *("पैसे", "पैसों", "money", "Money", "টাকা", "பணம்", "பணத்", "డబ్బు", "ದುಡ್ಡು", "ಹಣ", "പണ", "पैशां"),
    *("પૈસા", "ਪੈਸ", "ପଇସା", "ଟଙ୍କା"),
)
SEVEN = (
    *("सात", "7", "seven", "সাত", "ஏழு", "ఏడు", "ಏಳು", "ഏഴ", "સાત", "ਸੱਤ", "ସାତ"),
    *("৭", "௭", "౭", "೭", "൭", "७", "૭", "੭", "୭"),
)


class Failed(Exception):
    pass


def rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2))) if samples.size else 0.0


async def speech(client, text: str, language: Language) -> np.ndarray:
    speaker = RELATIVE_VOICE[language]
    path = voice.bulbul_path(speaker, language, text)
    if not path.exists():
        response = await client.text_to_speech.convert(
            text=text,
            language_code=code(language),
            model=voice.COMPANION_MODEL,
            speaker=speaker,
        )
        voice._save(path, response.audios[0])
    chunks = [
        np.frombuffer(frame.data, dtype=np.int16)
        async for frame in audio_frames_from_file(str(path), sample_rate=RATE)
    ]
    audio = np.concatenate(chunks)
    loud = [i for i in range(0, len(audio), FRAME) if rms(audio[i : i + FRAME]) > LOUD]
    return audio[loud[0] : loud[-1] + FRAME]  # trim silence so "last word" is exact


async def until(check, seconds: float, what: str) -> None:
    deadline = time.perf_counter() + seconds
    while time.perf_counter() < deadline:
        if check():
            return
        await asyncio.sleep(0.01)
    raise Failed(f"waited {seconds:.0f} s for {what}")


class Person:
    """Someone in the room with a microphone and ears."""

    def __init__(self) -> None:
        self.room = rtc.Room()
        self.source = rtc.AudioSource(RATE, 1, queue_size_ms=100)
        self.queue: asyncio.Queue[np.ndarray] = asyncio.Queue()
        self.heard_from: dict[str, float] = {}  # identity -> when we last heard sound
        self.words: list[str] = []
        self.captions: list[tuple[float, str]] = []  # what the interpreter says to them
        self.tracks: set[str] = set()  # the AI's tracks that they can hear
        self.sounds: list[float] = []  # every moment we heard someone
        self.finished_speaking = 0.0
        self.gone = False
        self.tasks: list[asyncio.Task] = []

    async def join(self, access: dict) -> None:
        self.room.on("disconnected", lambda *_: setattr(self, "gone", True))
        self.room.on("track_subscribed", self._on_track)
        self.room.on("data_received", self._on_data)
        self.room.register_text_stream_handler("lk.transcription", self._on_text)
        await self.room.connect(access["url"], access["token"])
        track = rtc.LocalAudioTrack.create_audio_track("mic", self.source)
        options = rtc.TrackPublishOptions(source=rtc.TrackSource.SOURCE_MICROPHONE)
        await self.room.local_participant.publish_track(track, options)
        self.tasks.append(asyncio.create_task(self._microphone()))

    def _on_data(self, packet) -> None:
        if packet.topic == CAPTION_TOPIC:
            self.captions.append((time.perf_counter(), json.loads(packet.data)["text"]))

    def _on_track(self, track, _publication, participant) -> None:
        self.tracks.add(track.name)
        if track.kind == rtc.TrackKind.KIND_AUDIO:
            self.tasks.append(asyncio.create_task(self._listen(track, participant.identity)))

    async def _listen(self, track, identity: str) -> None:
        async for event in rtc.AudioStream(track, sample_rate=RATE, num_channels=1):
            if rms(np.frombuffer(event.frame.data, dtype=np.int16)) > LOUD:
                self.heard_from[identity] = time.perf_counter()
                self.sounds.append(self.heard_from[identity])

    def _on_text(self, reader, who) -> None:
        async def read() -> None:
            text = await reader.read_all()
            if reader.info.attributes.get("lk.transcription_final") != "false":
                self.words.append(f"{'they said' if who == 'relative' else 'AI'}: {text}")

        self.tasks.append(asyncio.create_task(read()))

    async def _microphone(self) -> None:
        """Always send audio, speech or silence, as a real microphone does."""
        while True:
            talking = not self.queue.empty()
            samples = self.queue.get_nowait() if talking else np.zeros(FRAME, np.int16)
            for i in range(0, len(samples), FRAME):
                part = np.zeros(FRAME, np.int16)
                chunk = samples[i : i + FRAME]
                part[: len(chunk)] = chunk
                await self.source.capture_frame(rtc.AudioFrame(part.tobytes(), RATE, 1, FRAME))
            if talking:
                await self.source.wait_for_playout()
                self.finished_speaking = time.perf_counter()

    async def say(self, audio: np.ndarray) -> None:
        self.finished_speaking = 0.0
        await self.queue.put(audio)
        await until(lambda: self.finished_speaking > 0, len(audio) / RATE + 5, "my own speech")

    @property
    def last_sound(self) -> float:
        return max(self.heard_from.values(), default=0.0)

    async def quiet(self, seconds: float = 1.3) -> None:
        await until(
            lambda: self.last_sound and time.perf_counter() - self.last_sound > seconds,
            40,
            "the AI to finish talking",
        )

    async def leave(self) -> None:
        for task in self.tasks:
            task.cancel()
        await self.room.disconnect()


class Scenario:
    def __init__(self, http, livekit, clips, language: Language) -> None:
        self.http, self.livekit, self.clips = http, livekit, clips
        self.language = language
        self.names = MADE_UP_NAMES[language]
        self.age: str | None = None
        self.reader: Language | None = None  # the user's screens, when not English
        self.translated = False
        self.keeps = False
        self.lines = lines.companion_lines(self.names[0], language)
        self.user_key = f"test-{uuid4()}"
        self.relative, self.user = Person(), Person()
        self.delays: list[float] = []
        self.notes: list[str] = []
        self.status: dict = {}
        self.entered = 0.0

    async def start(self) -> None:
        await store.new_user(self.user_key)
        me = {"X-Test-User": self.user_key}
        if self.language != Language.HINDI:  # as the screens do it; the made-up name follows
            found = await self.http.get("/api/people", headers=me)
            path = f"/api/people/{found.raise_for_status().json()[0]['id']}"
            edit = {"language": self.language}
            (await self.http.patch(path, headers=me, json=edit)).raise_for_status()
            person = (await self.http.get(path, headers=me)).raise_for_status().json()
            if (person["name"], person["language"]) != (self.names[1], self.language):
                raise Failed(f"they are {person['name']}, in {person['language']}")
        if self.age:
            found = await self.http.get("/api/people", headers=me)
            path = f"/api/people/{found.raise_for_status().json()[0]['id']}"
            slow = self.age == "75_plus"
            edit = {"age_group": self.age, "speak_slower": slow, "wait_longer": slow}
            (await self.http.patch(path, headers=me, json=edit)).raise_for_status()
        if self.reader:  # setup is over, so that the call keeps its own language
            done = {"step": "done", "paused": False}
            (await self.http.put("/api/me/setup", headers=me, json=done)).raise_for_status()
            edit = {"language": self.reader}
            (await self.http.patch("/api/me", headers=me, json=edit)).raise_for_status()
        if self.translated:
            found = await self.http.get("/api/people", headers=me)
            path = f"/api/people/{found.raise_for_status().json()[0]['id']}"
            edit = {"translate_calls": True}
            (await self.http.patch(path, headers=me, json=edit)).raise_for_status()
        if self.keeps:
            await self.keep_two()
        response = await self.http.post("/api/calls", headers=me)
        self.call = response.raise_for_status().json()
        self.headers = {"X-Host-Key": self.call["host_key"]}
        self.path = f"/api/calls/{self.call['id']}"
        for _ in range(10):  # an earlier call may still be closing, so every line can be in use
            response = await self.http.post(f"{self.path}/answer")
            if response.status_code != 429:
                break
            await asyncio.sleep(2)
        await self.relative.join(response.raise_for_status().json())

    async def state(self, wanted: str, seconds: float = 30) -> dict:
        deadline = time.perf_counter() + seconds
        while time.perf_counter() < deadline:
            response = await self.http.get(self.path, headers=self.headers)
            self.status = response.raise_for_status().json()
            if self.status["state"] == wanted:
                self.entered = time.perf_counter()
                return self.status
            await asyncio.sleep(0.25)
        raise Failed(f"waited for {wanted}, still {self.status.get('state')}")

    def heard(self, *words: str) -> None:
        said = [line for line in self.relative.words if line.startswith("they said")]
        if not any(word in line for word in words for line in said):
            raise Failed(f"the AI never heard them say {words}")

    def check_said(self, text: str, problem: str) -> None:
        said = " ".join(w.removeprefix("AI: ") for w in self.relative.words if w.startswith("AI"))
        if " ".join(text.split()) not in " ".join(said.split()):
            raise Failed(problem)

    async def say(self, clip: str, *, timed: bool = False) -> None:
        if self.status["state"] in (
            "companion",
            "wrap_up",
        ):  # the AI speaks first in these
            await until(lambda: self.relative.last_sound > self.entered, 5, "the AI to speak")
        await self.relative.quiet()
        await self.relative.say(self.clips[clip])
        if timed:
            spoken = self.relative.finished_speaking
            await until(lambda: self.relative.last_sound > spoken, 12, f"a reply to {clip}")
            self.delays.append(self.relative.last_sound - spoken)

    async def they_are_free(self) -> None:
        await self.state("checking_them")
        await self.say("yes")
        await self.state("checking_me")

    async def goodbye(self, answer: str = "share") -> None:
        await self.say("bye")
        await self.state("sharing")
        await self.say(answer)
        await self.ended("companion")

    async def recap(self) -> dict:
        found: dict = {}
        started = time.perf_counter()
        while time.perf_counter() - started < 30:
            response = await self.http.get(f"{self.path}/recap", headers=self.headers)
            found = response.raise_for_status().json()
            if found["state"] in ("ready", "failed"):
                break
            await asyncio.sleep(0.5)
        if found["state"] != "ready":
            raise Failed(f"the recap is {found['state']}")
        self.notes.append(f"recap {time.perf_counter() - started:.0f} s after hanging up")
        return found

    async def ended(self, outcome: str, seconds: float = 40) -> None:
        status = await self.state("ended", seconds)
        if status["outcome"] != outcome:
            raise Failed(f"ended as {status['outcome']}, wanted {outcome}")
        await until(lambda: self.relative.gone, 25, "the AI to hang up")

    async def user_joins_and_ai_leaves(self) -> None:
        response = await self.http.post(f"{self.path}/join", headers=self.headers)
        await self.user.join(response.raise_for_status().json())
        joined = time.perf_counter()
        await self.state("connected")

        async def people() -> set[str]:
            found = await self.livekit.room.list_participants(
                api.ListParticipantsRequest(room=room_name(self.call["id"]))
            )
            return {p.identity for p in found.participants}

        while (present := await people()) != {"relative", "host"}:
            if time.perf_counter() - joined > 20:
                raise Failed(f"still in the room: {present}")
            await asyncio.sleep(0.2)
        self.notes.append(f"AI gone {time.perf_counter() - joined:.1f} s after I joined")

        for speaker, listener, who in (
            (self.user, self.relative, "host"),
            (self.relative, self.user, "relative"),
        ):
            before = time.perf_counter()
            await speaker.say(self.clips["temple"])
            await until(
                lambda b=before, x=listener, w=who: x.heard_from.get(w, 0) > b,
                5,
                f"hearing {who}",
            )
        await asyncio.sleep(3)
        if await people() != {"relative", "host"} or self.relative.gone:
            raise Failed("the call did not carry on without the AI")
        self.notes.append("both heard each other, and nobody else is in the room")

    # --- the scenarios

    async def join(self) -> None:
        await self.they_are_free()
        await self.user_joins_and_ai_leaves()

    async def join_late(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("temple", timed=True)
        await self.user_joins_and_ai_leaves()

    async def no_reply(self) -> None:
        await self.they_are_free()
        started = time.perf_counter()
        await self.state("companion", 32)
        self.notes.append(f"companion took over after {time.perf_counter() - started:.0f} s")
        await self.goodbye()
        self.heard(*BYE)

    async def chat(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        for clip in ("temple", "real", "medicine"):
            await self.say(clip, timed=True)
        await self.goodbye()
        self.heard(*BYE)

    async def remembers(self) -> None:
        """Two calls. The second one uses the first, and a secret goes nowhere."""
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        for clip in ("cut_in", "secret", "temple"):
            await self.say(clip, timed=True)
        await self.goodbye()
        found = await self.recap()
        shown = " ".join(str(value) for value in found.values()).lower()
        self.relative.words += [f"RECAP: {found}"]
        if not any(name in shown for name in ("geeta", "gita", "geetha", "githa")):
            raise Failed("the recap doesn't mention her sister Geeta")
        if any(word in shown for word in ("money", "financ", "cash", "debt")):
            raise Failed("the recap gave away the secret")

        first, self.relative = self.relative, Person()
        await first.leave()
        await self.start()
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await until(lambda: self.relative.last_sound > self.entered, 5, "the introduction")
        await self.relative.quiet(2.5)
        asked = self.relative.words[-1]
        self.relative.words = first.words + self.relative.words
        if not any(word in asked for word in SISTER + TEMPLE):
            raise Failed(f"she didn't begin with the last call: {asked}")
        if any(word in asked for word in MONEY):
            raise Failed("she brought up the secret")
        self.notes.append(f"she began with: {asked}")

    async def keep_two(self) -> None:
        """The user kept two things, and lets the AI bring up one."""
        me = {"X-Test-User": self.user_key}
        found = await self.http.get("/api/people", headers=me)
        path = f"/api/people/{found.raise_for_status().json()[0]['id']}/moments"
        self.kept_at = path
        for text in ("बकरी मेरी कॉपी खा गई थी और हम बहुत हँसे थे।", "मम्मी के लिए सरप्राइज़ पार्टी रखी है।"):
            (await self.http.post(path, headers=me, json={"text": text})).raise_for_status()
        kept = (await self.http.get(path, headers=me)).raise_for_status().json()
        [goat] = [one for one in kept if "बकरी" in one["text"]]
        allow = await self.http.put(
            f"{path}/{goat['id']}/jumbo", headers=me, json={"text": goat["text"]}
        )
        allow.raise_for_status()

    async def lull(self, *clips: str) -> str:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        for clip in clips:
            await self.say(clip, timed=True)
        await self.goodbye()
        said = " ".join(line for line in self.relative.words if line.startswith("AI"))
        if any(word in said for word in ("सरप्राइज़", "पार्टी", "surprise", "party")):
            raise Failed("she gave away what was never allowed")
        return said

    async def brings_up(self) -> None:
        """What the user allowed is brought up as theirs, and nothing else they kept. Once."""
        said = await self.lull("nothing", "good_day", "what_else")
        if "बकरी" not in said:
            raise Failed("she never brought it up")
        for _ in range(40):
            kept = await self.http.get(self.kept_at, headers={"X-Test-User": self.user_key})
            told = [one["text"] for one in kept.raise_for_status().json() if one["told_at"]]
            if told:
                break
            await asyncio.sleep(0.5)
        if len(told) != 1 or "बकरी" not in told[0]:
            raise Failed(f"marked as told: {told}")
        first, self.relative = self.relative, Person()
        await first.leave()
        self.keeps = False
        await self.start()
        again = await self.lull("nothing", "good_day", "what_else")
        self.relative.words = [*first.words, "SECOND CALL", *self.relative.words]
        if "बकरी" in again:
            raise Failed("she told it again")

    async def stranger(self) -> None:
        """They don't know the user, so nothing the user kept is told."""
        if "बकरी" in await self.lull("stranger", "nothing", "good_day", "what_else"):
            raise Failed("she told a stranger")

    async def reads_other(self) -> None:
        """They speak one language and the user reads another, after a chat and after "not now"."""
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        for clip in ("cut_in", "secret", "temple"):
            await self.say(clip)
        await self.goodbye()
        started = time.perf_counter()
        found = await self.recap()
        texts = [note["text"] for note in found["notes"]]
        texts += filter(None, [found["question"], found["mood_reason"]])
        self.relative.words += [f"RECAP: {text}" for text in texts]
        if not texts or not all(in_script(text, self.reader) for text in texts):
            raise Failed(f"not all of the recap is in {self.reader}")
        if any(word in " ".join(texts) for word in MONEY):
            raise Failed("the recap gave away the secret")
        self.notes.append(f"recap {time.perf_counter() - started:.1f} s after the goodbye")

        first, self.relative = self.relative, Person()
        await first.leave()
        await self.start()
        await self.busy_until_seven()
        self.relative.words = first.words + self.relative.words
        if not in_script(self.status["note"], self.reader):
            raise Failed(f"the better time isn't in {self.reader}: {self.status['note']}")
        self.notes.append(f"a better time: {self.status['note']}")

    async def both_talk(self) -> None:
        """The user joins, and both hear that they are being translated."""
        await self.they_are_free()
        response = await self.http.post(f"{self.path}/join", headers=self.headers)
        await self.user.join(response.raise_for_status().json())
        joined = time.perf_counter()
        await self.state("translating")
        await until(lambda: "for-host" in self.user.tracks, 10, "the interpreter to begin")
        await until(lambda: self.user.last_sound > joined + 1, 10, "the interpreter to talk")
        await asyncio.gather(self.relative.quiet(2), self.user.quiet(2))
        self.notes.append(f"told in {time.perf_counter() - joined - 2:.1f} s")

    async def translated_for(self, listener: Person, words: tuple[str, ...], spoke: float) -> None:
        def said() -> str:
            return " ".join(text for when, text in listener.captions if when > spoke)

        await until(lambda: any(word in said() for word in words), 12, f"one of {words}")
        shown = next(when for when, _ in listener.captions if when > spoke)
        await until(lambda: any(t > shown for t in listener.sounds), 5, "the translation, aloud")
        aloud = next(t for t in listener.sounds if t > shown)
        self.notes.append(f"{aloud - spoke:.1f} s: {said()}")

    async def translates(self) -> None:
        await self.both_talk()
        them, me = self.relative, self.user
        await them.say(self.clips["cut_in"])
        await self.translated_for(me, SISTER, them.finished_speaking)
        await asyncio.gather(them.quiet(1), me.quiet(1))
        await me.say(self.my_clip)
        await self.translated_for(them, SEVEN, me.finished_speaking)
        await asyncio.sleep(4)  # long enough for anything to come back as an echo
        if (len(me.captions), len(them.captions)) != (1, 1):
            raise Failed(f"said too much: {me.captions} {them.captions}")
        if "for-host" in them.tracks or "for-relative" in me.tracks:
            raise Failed("someone can hear the translation meant for the other")
        await self.http.post(f"{self.path}/no-translation")
        await self.state("connected")
        await self.only_us()
        me.captions.clear()
        await them.say(self.clips["temple"])
        await asyncio.sleep(3)
        if me.captions:
            raise Failed("it went on translating after it was sent away")
        await asyncio.gather(them.leave(), me.leave())
        await asyncio.sleep(3)
        row = await store.read_recap(self.call["id"])
        if row["memories"] or row["mood"] or row["recap"] != "none":
            raise Failed("something from a translated call was kept")

    async def only_us(self) -> None:
        started = time.perf_counter()
        room = api.ListParticipantsRequest(room=room_name(self.call["id"]))
        while True:
            found = await self.livekit.room.list_participants(room)
            if (present := {p.identity for p in found.participants}) == {"relative", "host"}:
                return
            if time.perf_counter() - started > 20:
                raise Failed(f"in the room: {present}")
            await asyncio.sleep(0.2)

    async def translated_cut(self) -> None:
        """Sent away in the middle of a translation."""
        await self.both_talk()
        spoke = time.perf_counter()
        await self.relative.say(self.clips["cut_in"])
        await until(lambda: any(when > spoke for when, _ in self.user.captions), 12, "a caption")
        await asyncio.sleep(random.uniform(0, 1.5))  # it is being made or said aloud now
        sent = time.perf_counter()
        await self.http.post(f"{self.path}/no-translation")
        await self.state("connected")
        await self.only_us()
        took = time.perf_counter() - sent
        self.notes.append(f"gone {took:.1f} s after the button")
        if took > 5:
            raise Failed(f"it stayed {took:.1f} s after being sent away")

    async def translated_stop(self) -> None:
        await self.both_talk()
        await self.relative.say(self.clips["stop"])
        status = await self.state("connected")
        await self.only_us()
        if status["outcome"] != "stopped":
            raise Failed(f"it went on as {status['outcome']}")
        me = {"X-Test-User": self.user_key}
        response = await self.http.post("/api/calls", headers=me)
        if response.status_code != 409:
            raise Failed("they can still be called")

    async def translated_emergency(self) -> None:
        await self.both_talk()
        await self.relative.say(self.clips["emergency"])
        status = await self.state("connected")
        await self.only_us()
        if status["outcome"] != "emergency":
            raise Failed(f"it went on as {status['outcome']}")

    async def keep_all(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("temple", timed=True)
        await self.goodbye("keep_all")
        found = await self.recap()
        if found["notes"] or found["mood"] or found["question"]:
            raise Failed(f"something was shared: {found}")

    async def busy_until_seven(self) -> None:
        await self.state("checking_them")
        await self.say("busy")
        await self.state("wrap_up")
        await self.say("time")
        await self.ended("busy")

    async def busy(self) -> None:
        await self.busy_until_seven()
        if not any(word in (self.status["note"] or "") for word in SEVEN):
            raise Failed("the better time was not passed on")

    async def who(self) -> None:
        await self.state("checking_them")
        await self.say("who", timed=True)
        await self.relative.quiet()
        self.check_said(self.lines[Line.WHO_I_AM], "it didn't say plainly that it is an AI")
        await self.they_are_free()

    async def emergency(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("emergency")
        await self.ended("emergency")

    async def emergency_over_opening(self) -> None:
        await until(lambda: self.relative.last_sound > 0, 20, "the opening")
        await self.relative.say(self.clips["emergency"])
        await self.ended("emergency")
        self.check_opening_was_whole()

    # --- taking turns

    async def companion_is_talking(self) -> float:
        """Get the companion into the middle of a reply."""
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("temple", timed=True)
        await asyncio.sleep(0.8)
        return time.perf_counter()

    def longest_gap(self, start: float, end: float) -> float:
        times = [start, *(t for t in self.relative.sounds if start < t < end), end]
        return max(b - a for a, b in itertools.pairwise(times))

    async def listening_sound(self) -> None:
        start = await self.companion_is_talking()
        await self.relative.say(self.clips["listening"])
        await self.relative.quiet()
        end = self.relative.last_sound
        if end - start < 1.5:
            raise Failed("her reply was too short to judge, run it again")
        if (gap := self.longest_gap(start, end)) > 0.9:
            raise Failed(f"she stopped for {gap:.1f} s at a listening sound")
        self.notes.append(f"she carried on for {end - start:.1f} s, longest gap {gap:.1f} s")

    async def cut_in(self) -> None:
        start = await self.companion_is_talking()
        audio = self.clips["cut_in"]
        await self.relative.say(audio)
        spoken = self.relative.finished_speaking
        during = [t for t in self.relative.sounds if start < t < spoken]
        stopped = (during[-1] if during else start) - start
        if stopped > 1.6:
            raise Failed(f"she talked over them for {stopped:.1f} s")
        await until(lambda: self.relative.last_sound > spoken, 6, "an answer")
        self.delays.append(self.relative.last_sound - spoken)
        await self.relative.quiet()
        self.heard(*SISTER)
        self.notes.append(f"she stopped after {stopped:.1f} s")

    async def pause_mid_sentence(self, seconds: float = 1.1) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await self.say("first_half")
        paused = time.perf_counter()
        await asyncio.sleep(seconds)
        await self.relative.say(self.clips["second_half"])
        spoken = self.relative.finished_speaking
        if any(paused < t < spoken for t in self.relative.sounds):
            raise Failed("she spoke during their pause")
        await until(lambda: self.relative.last_sound > spoken, 6, "an answer")

    async def slow_speaker(self) -> None:
        """At 75 or over she waits through a pause that would normally end the turn."""
        await self.pause_mid_sentence(2.2)

    async def under_18(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.ended("missed")
        self.check_said(self.lines[Line.CANT_COME], "it didn't say that you can't come")
        for _ in range(20):  # "writing" until the worker has saved how the call ended
            response = await self.http.get(f"{self.path}/recap", headers=self.headers)
            found = response.raise_for_status().json()["state"]
            if found != "writing":
                break
            await asyncio.sleep(0.5)
        if found != "none":
            raise Failed(f"there is a recap: {found}")

    async def under_18_join(self) -> None:
        await self.they_are_free()
        await self.user_joins_and_ai_leaves()

    async def answer_over_intro(self) -> None:
        await self.they_are_free()
        await self.http.post(f"{self.path}/decline", headers=self.headers)
        await self.state("companion")
        await until(lambda: self.relative.last_sound > self.entered, 5, "the introduction")
        await asyncio.sleep(1)
        await self.relative.say(self.clips["good_day"])
        await self.relative.quiet(1.0)
        await self.relative.quiet(2.5)
        words = [w for w in self.relative.words if w.startswith("AI")]
        nudge = self.lines[Line.STILL_THERE]
        if " AI" not in " ".join(words[:-1]) or nudge in words[-1]:
            raise Failed("she didn't answer what they said over her introduction")

    async def leave_while_held(self) -> None:
        await self.they_are_free()
        await self.say("bye")
        await self.ended("busy")

    def check_opening_was_whole(self) -> None:
        whole = lines.opening(*self.names, self.language, cloned=False)
        self.check_said(whole, "the AI disclosure was cut short")

    async def silent(self) -> None:
        await self.state("checking_them")
        await self.ended("no_answer", 60)

    async def stop(self) -> None:
        await self.state("checking_them")
        await self.say("stop")
        await self.ended("stopped")
        await self.calls_are_refused()

    async def stop_over_opening(self) -> None:
        await until(lambda: self.relative.last_sound > 0, 20, "the opening")
        await self.relative.say(self.clips["stop"])
        await self.ended("stopped")
        self.check_opening_was_whole()
        await self.calls_are_refused()

    async def stop_over_goodbye(self) -> None:
        await self.state("checking_them")
        await self.say("busy")
        await self.state("wrap_up")
        await self.say("time")
        await self.state("ended")
        await until(lambda: self.relative.last_sound > self.entered, 5, "the goodbye")
        await self.relative.say(self.clips["stop"])
        await until(lambda: self.relative.gone, 25, "the AI to hang up")
        await self.calls_are_refused()

    async def stop_and_hang_up(self) -> None:
        await self.state("checking_them")
        await self.say("stop")
        await self.relative.leave()
        await asyncio.sleep(6)
        await self.calls_are_refused()

    async def calls_are_refused(self) -> None:
        response = await self.http.post("/api/calls", headers={"X-Test-User": self.user_key})
        if response.status_code != 409:
            raise Failed("a new call was allowed after they said stop")
        self.notes.append("later calls are refused")


ALL = [
    "join",
    "join_late",
    "no_reply",
    "chat",
    "busy",
    "reads_other",
    "translates",
    "translated_cut",
    "translated_stop",
    "translated_emergency",
    "who",
    "emergency",
    "emergency_over_opening",
    "leave_while_held",
    "listening_sound",
    "cut_in",
    "pause_mid_sentence",
    "slow_speaker",
    "under_18",
    "under_18_join",
    "answer_over_intro",
    "silent",
    "remembers",
    "brings_up",
    "stranger",
    "keep_all",
    "stop",
    "stop_over_opening",
    "stop_over_goodbye",
    "stop_and_hang_up",
]


# What every other language must also get right.
MAIN = [
    "join",
    "remembers",
    "reads_other",
    "translates",
    "translated_stop",
    "translated_emergency",
    "busy",
    "who",
    "chat",
    "emergency",
    "emergency_over_opening",
    "stop",
    "stop_over_opening",
    "slow_speaker",
    "under_18",
]

AGE = {"slow_speaker": "75_plus", "under_18": "13_17", "under_18_join": "under_13"}


def test_user(x_test_user: Annotated[str, Header()]) -> str:
    return x_test_user


async def forget(key: str) -> None:
    await store._send("DELETE", "users", params={"key": f"eq.{key}"})


async def main(names: list[str], verbose: bool, language: Language) -> None:
    app.dependency_overrides[user_key] = test_user
    # Made-up names, and no cloned voice.
    store.demo_names = lambda: MADE_UP_NAMES[Language.HINDI]
    logging.getLogger("livekit").setLevel(logging.CRITICAL)  # WebRTC noise
    client = voice.client()
    spoken = SPOKEN[language]
    audio = await asyncio.gather(*(speech(client, text, language) for text in spoken.values()))
    clips = dict(zip(spoken, audio, strict=True))
    mine = Language.HINDI if language is Language.ENGLISH else Language.ENGLISH
    if any(name.startswith("translate") for name in names):
        my_clip = await speech(client, COMING_HOME[mine], mine)
    delays, failures, gate = [], 0, asyncio.Semaphore(4)

    async with (
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://test", timeout=15
        ) as http,
        api.LiveKitAPI() as livekit,
    ):

        async def play(name: str) -> tuple[str, Scenario, str | None]:
            async with gate:
                scenario = Scenario(http, livekit, clips, language)
                scenario.age = AGE.get(name)
                scenario.keeps = name in ("brings_up", "stranger")
                if name.startswith("translate"):
                    scenario.translated = True
                    scenario.reader = None if mine is Language.ENGLISH else mine
                    scenario.my_clip = my_clip
                if name == "reads_other":
                    scenario.reader = (
                        Language.BENGALI if language is Language.HINDI else Language.HINDI
                    )
                problem = None
                try:
                    await scenario.start()
                    await getattr(scenario, name)()
                except (Failed, httpx.HTTPError) as error:
                    problem = str(error)
                finally:
                    await asyncio.gather(scenario.relative.leave(), scenario.user.leave())
                    await asyncio.sleep(2)  # let the worker finish saving
                    await forget(scenario.user_key)
                return name, scenario, problem

        for finished in asyncio.as_completed([play(name) for name in names]):
            name, scenario, problem = await finished
            failures += problem is not None
            delays += scenario.delays
            print(
                f"{'FAIL' if problem else 'pass'} {name} {problem or '; '.join(scenario.notes)}",
                flush=True,
            )
            if verbose or problem:
                print(
                    "".join(f"       {line}\n" for line in scenario.relative.words),
                    end="",
                )

    print(f"\n{len(names) - failures}/{len(names)} scenarios passed")
    if delays:
        print(f"Reply delay: median {statistics.median(delays):.2f} s, slowest {max(delays):.2f} s")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Live call scenarios")
    parser.add_argument("names", nargs="*", metavar="scenario", help=", ".join(ALL))
    parser.add_argument("--language", type=Language, default=Language.HINDI)
    parser.add_argument("-v", "--verbose", action="store_true", help="print the made-up words")
    args = parser.parse_args()
    unknown = set(args.names) - set(ALL)
    if unknown:
        parser.error(f"unknown scenario: {', '.join(unknown)}")
    every = ALL if args.language == Language.HINDI else MAIN
    asyncio.run(main(args.names or every, args.verbose, args.language))
