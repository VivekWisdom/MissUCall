"""Telugu calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="ఎలెఫోంటో",
    before_message="నేను {name}, ఒక AI ని. {user} మీకు ఒక సందేశం పంపారు. ఇప్పుడు దాన్ని {user} గొంతుకి AI చేసిన కాపీలో వింటారు.",
    opening=Opening(
        disclosure="ఇది {user} తరఫున మాట్లాడే AI అసిస్టెంట్",
        in_their_voice=", {user} గొంతుతోనే మాట్లాడుతోంది",
        full_stop=".",
        question="మీకు కొన్ని నిమిషాలు సమయం ఉందా?",
        greeting="నమస్కారం {person}.",
        greetings={
            Style.HAPPY: "నమస్కారం {person}!",
            Style.EXPRESSIVE: "ఓహో {person}, నమస్కారం!",
        },
        feeling={
            Style.WARM: "{user} కి మీరు గుర్తొస్తున్నారు.",
            Style.HAPPY: "{user} కి ఈరోజు మీతో మాట్లాడాలని చాలా ఉంది!",
            Style.EXPRESSIVE: "{user} కి మీతో బోలెడన్ని కబుర్లు చెప్పాలని ఉంది!",
            Style.SAD: "నిజానికి, {user} కి మీరు చాలా గుర్తొస్తున్నారు.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "క్షమించండి, నాకు సరిగ్గా అర్థం కాలేదు. ఇప్పుడు కొన్ని నిమిషాలు మాట్లాడొచ్చా?",
        Line.WHO_I_AM: "నేను {name}, ఒక AI అసిస్టెంట్‌ని. నేను {user} కాదు, మనిషిని కూడా కాదు. {user} తరఫున ఫోన్ చేశాను. ఇప్పుడు కొన్ని నిమిషాలు మాట్లాడొచ్చా?",
        Line.HOLD: "చాలా సంతోషం! నేను {name}, ఒక AI అసిస్టెంట్‌ని. ఒక్క నిమిషం ఉండండి, {user} ని పిలుస్తాను.",
        Line.STILL_HOLDING: "ఇంకొంచెం సేపు ఉండండి.",
        Line.HANDOVER: "ఇదిగో, {user} లైన్‌లో ఉన్నారు.",
        Line.ASK_SHARE: "సరే. వెళ్ళే ముందు చెప్పండి, మనం మాట్లాడుకున్నవి {user} కి చెప్పమంటారా, లేక కొన్ని మన మధ్యే ఉంచమంటారా?",
        Line.ASK_SHARE_AGAIN: "క్షమించండి, అర్థం కాలేదు. ఈ విషయాలు {user} కి చెప్పొచ్చా?",
        Line.SHARE_NOTED: "సరే, మీరు చెప్పినట్టే. మీతో మాట్లాడటం బాగుంది. జాగ్రత్తగా ఉండండి. నమస్కారం.",
        Line.KEPT: "సరే, ఇవేవీ {user} కి చెప్పను. జాగ్రత్తగా ఉండండి. నమస్కారం.",
        Line.ASK_TIME: "పర్వాలేదు. మరి ఎప్పుడు ఫోన్ చేస్తే బాగుంటుంది?",
        Line.TIME_NOTED: "సరే, నేను {user} కి చెప్తాను. జాగ్రత్తగా ఉండండి. నమస్కారం.",
        Line.ANOTHER_TIME: "పర్వాలేదు, మరోసారి మాట్లాడుకుందాం. జాగ్రత్తగా ఉండండి. నమస్కారం.",
        Line.CANT_COME: "క్షమించండి, {user} తో ఇప్పుడు మాట్లాడటం కుదరదు. మరోసారి మాట్లాడుకుందాం. జాగ్రత్తగా ఉండండి. నమస్కారం.",
        Line.WRONG_PERSON: "క్షమించండి, పొరపాటున వేరే చోటికి ఫోన్ వచ్చింది. నమస్కారం.",
        Line.STOP_CONFIRMED: "సరే, ఇకపై మేము మీకు ఫోన్ చేయము. ఇబ్బందికి క్షమించండి. నమస్కారం.",
        Line.EMERGENCY: "ఇది ఎమర్జెన్సీ లా అనిపిస్తోంది. వెంటనే ఒకటి ఒకటి రెండుకి ఫోన్ చేయండి. ఒకటి, ఒకటి, రెండు. నేను ఈ ఫోన్ పెట్టేస్తున్నాను, {user} కి వెంటనే చెప్తున్నాను.",
        Line.STILL_THERE: "హలో? నా మాట వినిపిస్తోందా?",
        Line.GOODBYE: "సరే, ఇక నేను ఫోన్ పెట్టేస్తాను. జాగ్రత్తగా ఉండండి. నమస్కారం.",
        Line.TECHNICAL: "క్షమించండి, లైన్‌లో ఏదో సమస్య వచ్చింది. మనం తర్వాత మళ్ళీ మాట్లాడుకుందాం. నమస్కారం.",
        Line.TRANSLATING: (
            "నేను {name}, ఒక AI ని. "
            "నేను ఇక్కడే ఉండి అనువాదం చేస్తాను. "
            "మీ ఇద్దరి మాటలూ వింటాను, కానీ ఏదీ సేవ్ చేయను. "
            "నేను లేకుండా మాట్లాడాలంటే, బటన్ నొక్కండి."
        ),
        Line.EMERGENCY_TOGETHER: "ఇది ఎమర్జెన్సీ లా అనిపిస్తోంది. వెంటనే ఒకటి ఒకటి రెండుకి ఫోన్ చేయండి. ఒకటి, ఒకటి, రెండు. {user} మీతో లైన్‌లోనే ఉన్నారు.",
        Line.STOPS_TRANSLATING: "నేను ఇప్పుడు అనువాదం ఆపాలి. మీరిద్దరూ మాట్లాడుకుంటూ ఉండండి.",
        Line.SAY_AGAIN: "క్షమించండి, నేను దీన్ని అనువదించలేకపోయాను. ఇంకోసారి చెప్పండి.",
        Line.CANT_ANSWER: "నేను {name}, ఒక AI ని, మనిషిని కాదు. {user} ఇప్పుడు ఫోన్ ఎత్తలేకపోతున్నారు.",
        Line.LEAVE_MESSAGE: "ఏదైనా సందేశం చెప్తారా, లేక కాసేపు మాట్లాడుకుందామా?",
    },
    intro=Intro(
        start="{user} ఇప్పుడు బిజీగా ఉన్నట్టున్నారు. నేను {name}, ఒక AI ని, మనిషిని కాదు.",
        tells="మనం మాట్లాడుకునేవి నేను {user} కి చెప్తాను.",
        tells_mood="మనం మాట్లాడుకునేవి, మీ మాటలను బట్టి మీ మనసు ఎలా ఉందనిపించిందో కూడా, నేను {user} కి చెప్తాను.",
        private="ఏదైనా చెప్పొద్దనుకుంటే, నాతో అంటే చాలు.",
        question="ఈరోజు ఎలా గడిచింది?",
    ),
    chat=Chat(
        language="Telugu",
        style="Simple, warm, everyday spoken Telugu (వ్యావహారిక భాష) in Telugu script. Keep English words they use, in Latin script.",
        address='Address them respectfully as "మీరు", with verbs to match, never నువ్వు. Call them {person}, never అమ్మ, నాన్న or another relation.',
        herself="Never say you are a woman or a man.",
        not_an_assistant="అది నాకు తెలియదండి, నేను కబుర్లు చెప్పడానికే ఉన్నాను! మ్యాగీ అంటే మీకు చిన్నప్పటి నుంచీ ఇష్టమా?",
        keeps_a_secret="సరే, ఈ మాట మన మధ్యే ఉంటుంది. మీ అక్క ఎన్ని రోజులు ఉంటారు?",
    ),
    notes=Notes(
        translate="translated into plain English, never Telugu in Latin letters",
        days=' "రేపు" is tomorrow and "నిన్న" is yesterday.',
        hours='ఉదయం is 10, మధ్యాహ్నం is 14, సాయంత్రం is 18 and రాత్రి is 19. Hours without "ఉదయం" are usually PM: "ఏడు గంటలకి" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="ఇంకా, అని, కాబట్టి, ఎందుకంటే, అంటే",
        mood="మనసు, మూడ్, దిగులు, ఎలా ఉన్నాను",
        listening="అవును, సరే, ఊఁ, ఓకే, నిజమే",
        stop=' Yes for "ఈ ఫోన్లు ఆపేయండి" or "ఇంక ఫోన్ చేయకండి". No for "అక్క ఇంక ఫోన్ చేయదు", which is about someone else.',
    ),
)
