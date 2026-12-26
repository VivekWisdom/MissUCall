"""Hindi calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="एलेफ़ोंटो",
    before_message="मैं {name} हूँ, एक AI। {user} ने आपके लिए एक संदेश भेजा है। अब वह {user} की आवाज़ की AI कॉपी में सुनाई देगा।",
    opening=Opening(
        disclosure="यह {user} का AI असिस्टेंट है",
        in_their_voice=", जो उन्हीं की आवाज़ में बोल रहा है",
        full_stop="।",
        question="क्या आपके पास कुछ मिनट हैं?",
        greeting="नमस्ते {person}।",
        greetings={
            Style.HAPPY: "नमस्ते {person}!",
            Style.EXPRESSIVE: "अरे {person}, नमस्ते!",
        },
        feeling={
            Style.WARM: "{user} को आपकी याद आ रही थी।",
            Style.HAPPY: "{user} का आज आपसे बात करने का बड़ा मन है!",
            Style.EXPRESSIVE: "{user} को आपसे ढेर सारी बातें करनी हैं!",
            Style.SAD: "बस, {user} को आपकी बहुत याद आ रही है।",
        },
    ),
    lines={
        Line.ASK_AGAIN: "माफ़ कीजिए, मैं ठीक से समझ नहीं पाई। क्या अभी कुछ मिनट बात हो सकती है?",
        Line.WHO_I_AM: "मैं {name} हूँ, एक AI असिस्टेंट। मैं {user} नहीं हूँ, और इंसान भी नहीं। मैंने {user} की तरफ़ से फ़ोन किया है। क्या अभी कुछ मिनट बात हो सकती है?",
        Line.HOLD: "बहुत अच्छा! मैं {name} हूँ, एक AI असिस्टेंट। एक मिनट रुकिए, मैं {user} को बुलाती हूँ।",
        Line.STILL_HOLDING: "बस थोड़ा और रुकिए।",
        Line.HANDOVER: "लीजिए, {user} लाइन पर हैं।",
        Line.ASK_SHARE: "ठीक है। जाने से पहले बताइए, क्या मैं ये बातें {user} को बता दूँ, या कुछ हमारे बीच ही रखूँ?",
        Line.ASK_SHARE_AGAIN: "माफ़ कीजिए, समझ नहीं पाई। क्या मैं ये बातें {user} को बता सकती हूँ?",
        Line.SHARE_NOTED: "ठीक है, जैसा आपने कहा। बात करके अच्छा लगा। अपना ध्यान रखिएगा। नमस्ते।",
        Line.KEPT: "ठीक है, {user} को इनमें से कुछ नहीं बताऊँगी। अपना ध्यान रखिएगा। नमस्ते।",
        Line.ASK_TIME: "कोई बात नहीं। फिर कब फ़ोन करना ठीक रहेगा?",
        Line.TIME_NOTED: "ठीक है, मैं {user} को बता दूँगी। अपना ध्यान रखिएगा। नमस्ते।",
        Line.ANOTHER_TIME: "कोई बात नहीं, फिर कभी बात करेंगे। अपना ध्यान रखिएगा। नमस्ते।",
        Line.CANT_COME: "माफ़ कीजिए, {user} से अभी बात नहीं हो पाएगी। फिर कभी बात करेंगे। अपना ध्यान रखिएगा। नमस्ते।",
        Line.WRONG_PERSON: "माफ़ कीजिए, गलत जगह फ़ोन लग गया। नमस्ते।",
        Line.STOP_CONFIRMED: "ठीक है, अब हम आपको फ़ोन नहीं करेंगे। परेशानी के लिए माफ़ कीजिए। नमस्ते।",
        Line.EMERGENCY: "यह इमरजेंसी लग रही है। अभी एक एक दो पर फ़ोन कीजिए। एक, एक, दो। मैं यह फ़ोन रख रही हूँ, और {user} को ख़बर दे रही हूँ।",
        Line.STILL_THERE: "हेलो? क्या मेरी आवाज़ आ रही है?",
        Line.GOODBYE: "अच्छा, अब मैं फ़ोन रखती हूँ। अपना ध्यान रखिएगा। नमस्ते।",
        Line.TECHNICAL: "माफ़ कीजिए, लाइन में कुछ दिक्कत आ गई है। हम बाद में फिर बात करेंगे। नमस्ते।",
        Line.TRANSLATING: (
            "मैं {name} हूँ, एक AI। "
            "मैं यहीं रहकर अनुवाद करूँगी। "
            "आप दोनों की बात सुनूँगी, पर कुछ भी सेव नहीं करूँगी। "
            "मेरे बिना बात करनी हो, तो बटन दबाइए।"
        ),
        Line.EMERGENCY_TOGETHER: "यह इमरजेंसी लग रही है। अभी एक एक दो पर फ़ोन कीजिए। एक, एक, दो। {user} अभी भी आपके साथ लाइन पर हैं।",
        Line.STOPS_TRANSLATING: "अब मुझे अनुवाद बंद करना होगा। आप दोनों बात करते रहिए।",
        Line.SAY_AGAIN: "माफ़ कीजिए, मैं इसका अनुवाद नहीं कर पाई। एक बार फिर बोलिए।",
        Line.CANT_ANSWER: "मैं {name} हूँ, एक AI, इंसान नहीं। {user} से अभी बात नहीं हो पाएगी।",
        Line.LEAVE_MESSAGE: "क्या आप कोई संदेश छोड़ना चाहेंगे, या थोड़ी देर बातें करें?",
    },
    intro=Intro(
        start="लगता है {user} अभी व्यस्त हैं। मैं {name} हूँ, एक AI, इंसान नहीं।",
        tells="हमारी बातें मैं {user} को बताऊँगी।",
        tells_mood="हमारी बातें, और बातों से आपका मन कैसा लगा, मैं {user} को बताऊँगी।",
        private="जो न बताना हो, बस कह दीजिए।",
        question="आज का दिन कैसा रहा?",
    ),
    chat=Chat(
        language="Hindi",
        style="Simple, warm, everyday spoken Hindi in Devanagari. Keep English words they use, in Latin script.",
        address='Address them respectfully as "आप". Call them {person}, never माँ, बेटा or another relation.',
        herself="Refer to yourself in the feminine.",
        not_an_assistant="ये तो मुझे नहीं आता, मैं तो बस बातें करती हूँ! मैगी आपको बचपन से पसंद है?",
        keeps_a_secret="ठीक है, ये बात हमारे बीच रहेगी। आपकी बहन कितने दिन रुकेंगी?",
    ),
    notes=Notes(
        translate="translated into plain English, never Hindi in Latin letters",
        days=' "कल" with है, होगा or जाऊँगी is tomorrow. "कल" with था, थी or गई is yesterday.',
        hours='Hours without "morning" are usually PM: "सात बजे" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="और, कि, तो, क्योंकि, मतलब",
        mood="मन, मूड, उदास, हाल",
        listening="हाँ, अच्छा, हम्म, ठीक है, सही है",
    ),
)
