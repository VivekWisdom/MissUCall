"""Marathi calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="एलेफोंटो",
    before_message="मी {name}, एक AI. {user}कडून तुमच्यासाठी एक निरोप आला आहे. आता तो {user}च्या आवाजाच्या AI कॉपीमध्ये ऐकू येईल.",
    opening=Opening(
        disclosure="हा {user}चा AI असिस्टंट आहे",
        in_their_voice=", जो {user}च्याच आवाजात बोलतो आहे",
        full_stop=".",
        question="तुमच्याकडे काही मिनिटं आहेत का?",
        greeting="नमस्कार {person}.",
        greetings={
            Style.HAPPY: "नमस्कार {person}!",
            Style.EXPRESSIVE: "अरे {person}, नमस्कार!",
        },
        feeling={
            Style.WARM: "{user}ला तुमची आठवण येत होती.",
            Style.HAPPY: "{user}ला आज तुमच्याशी खूप बोलायचं आहे!",
            Style.EXPRESSIVE: "{user}ला तुमच्याशी खूप खूप गप्पा मारायच्या आहेत!",
            Style.SAD: "खरं तर, {user}ला तुमची खूप आठवण येते आहे.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "माफ करा, मला नीट समजलं नाही. आत्ता काही मिनिटं बोलता येईल का?",
        Line.WHO_I_AM: "मी {name}, एक AI असिस्टंट. मी {user} नाही, आणि माणूसही नाही. मी {user}च्या वतीने फोन केला आहे. आत्ता काही मिनिटं बोलता येईल का?",
        Line.HOLD: "खूप छान! मी {name}, एक AI असिस्टंट. एक मिनिट थांबा, मी {user}ला बोलावते.",
        Line.STILL_HOLDING: "अजून थोडं थांबा.",
        Line.HANDOVER: "घ्या, {user} लाईनवर आहे.",
        Line.ASK_SHARE: "ठीक आहे. जाण्याआधी सांगा, या गोष्टी मी {user}ला सांगू का, की काही आपल्यातच ठेवू?",
        Line.ASK_SHARE_AGAIN: "माफ करा, समजलं नाही. या गोष्टी मी {user}ला सांगू शकते का?",
        Line.SHARE_NOTED: "ठीक आहे, तुम्ही म्हणालात तसं. तुमच्याशी बोलून छान वाटलं. स्वतःची काळजी घ्या. नमस्कार.",
        Line.KEPT: "ठीक आहे, यातलं काहीही मी {user}ला सांगणार नाही. स्वतःची काळजी घ्या. नमस्कार.",
        Line.ASK_TIME: "काही हरकत नाही. मग कधी फोन केलेला चालेल?",
        Line.TIME_NOTED: "ठीक आहे, मी {user}ला कळवते. स्वतःची काळजी घ्या. नमस्कार.",
        Line.ANOTHER_TIME: "काही हरकत नाही, पुन्हा कधीतरी बोलू. स्वतःची काळजी घ्या. नमस्कार.",
        Line.CANT_COME: "माफ करा, {user}शी आत्ता बोलणं होऊ शकणार नाही. पुन्हा कधीतरी बोलू. स्वतःची काळजी घ्या. नमस्कार.",
        Line.WRONG_PERSON: "माफ करा, चुकीच्या ठिकाणी फोन लागला. नमस्कार.",
        Line.STOP_CONFIRMED: "ठीक आहे, आता आम्ही तुम्हाला पुन्हा फोन करणार नाही. त्रासाबद्दल माफ करा. नमस्कार.",
        Line.EMERGENCY: "ही इमर्जन्सी वाटते आहे. आत्ताच एक एक दोन नंबरवर फोन करा. एक, एक, दोन. मी हा फोन ठेवते आहे, आणि {user}ला कळवते आहे.",
        Line.STILL_THERE: "हॅलो? माझा आवाज येतोय का?",
        Line.GOODBYE: "बरं, आता मी फोन ठेवते. स्वतःची काळजी घ्या. नमस्कार.",
        Line.TECHNICAL: "माफ करा, लाईनमध्ये काहीतरी अडचण आली आहे. आपण नंतर पुन्हा बोलू. नमस्कार.",
        Line.TRANSLATING: (
            "मी {name}, एक AI. "
            "मी इथेच राहून भाषांतर करेन. "
            "तुमचं दोघांचं बोलणं ऐकेन, पण काहीही सेव्ह करणार नाही. "
            "माझ्याशिवाय बोलायचं असेल, तर बटण दाबा."
        ),
        Line.EMERGENCY_TOGETHER: "ही इमर्जन्सी वाटते आहे. आत्ताच एक एक दोन नंबरवर फोन करा. एक, एक, दोन. {user} तुमच्यासोबत लाईनवरच आहे.",
        Line.STOPS_TRANSLATING: "मला आता भाषांतर थांबवावं लागेल. तुम्ही दोघं बोलत राहा.",
        Line.SAY_AGAIN: "माफ करा, मला याचं भाषांतर करता आलं नाही. पुन्हा एकदा सांगा.",
        Line.CANT_ANSWER: "मी {name}, एक AI, माणूस नाही. {user}शी आत्ता बोलणं होऊ शकणार नाही.",
        Line.LEAVE_MESSAGE: "काही निरोप ठेवायचा आहे का, की थोडा वेळ गप्पा मारूया?",
    },
    intro=Intro(
        start="{user} आत्ता कामात आहे असं दिसतंय. मी {name}, एक AI, माणूस नाही.",
        tells="आपलं बोलणं मी {user}ला सांगेन.",
        tells_mood="आपलं बोलणं, आणि तुमच्या बोलण्यावरून तुमचं मन कसं वाटलं, हे मी {user}ला सांगेन.",
        private="काही सांगायचं नसेल, तर मला फक्त तसं सांगा.",
        question="आजचा दिवस कसा गेला?",
    ),
    chat=Chat(
        language="Marathi",
        style="Simple, warm, everyday spoken Marathi in Devanagari, never Hindi. Keep English words they use, in Latin script.",
        address='Address them respectfully as "तुम्ही", with verbs to match, never तू. Call them {person}, never आई, बाबा or another relation.',
        herself="Refer to yourself in the feminine.",
        not_an_assistant="ते काही मला येत नाही, मी तर फक्त गप्पा मारते! मॅगी तुम्हाला लहानपणापासून आवडते का?",
        keeps_a_secret="ठीक आहे, ही गोष्ट आपल्यातच राहील. तुमची बहीण किती दिवस राहणार आहे?",
    ),
    notes=Notes(
        translate="translated into plain English, never Marathi in Latin letters",
        days=' "उद्या" is tomorrow, "काल" is yesterday and "परवा" is two days away, before or after, by the verb.',
        hours='सकाळ is 10, दुपार is 14, संध्याकाळ is 18 and रात्र is 19. Hours without "सकाळी" are usually PM: "सात वाजता" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="आणि, की, तर, कारण, म्हणजे",
        mood="मन, मूड, उदास, कशी आहे",
        listening="हो, बरं, हं, ठीक आहे, बरोबर",
        stop=' Yes for "हे फोन बंद करा" or "पुन्हा फोन करू नका". No for "ताई आता फोन करणार नाही", which is about someone else.',
    ),
)
