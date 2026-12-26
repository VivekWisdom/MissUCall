"""Gujarati calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="એલેફોન્ટો",
    before_message="હું {name} છું, એક AI. {user} તરફથી તમારા માટે એક સંદેશો આવ્યો છે. હવે એ {user}ના અવાજની AI કૉપીમાં સાંભળશો.",
    opening=Opening(
        disclosure="આ {user}નો AI આસિસ્ટન્ટ છે",
        in_their_voice=", જે {user}ના જ અવાજમાં બોલે છે",
        full_stop=".",
        question="તમારી પાસે થોડી મિનિટ છે?",
        greeting="નમસ્તે {person}.",
        greetings={
            Style.HAPPY: "નમસ્તે {person}!",
            Style.EXPRESSIVE: "અરે {person}, નમસ્તે!",
        },
        feeling={
            Style.WARM: "{user}ને તમારી યાદ આવતી હતી.",
            Style.HAPPY: "{user}ને આજે તમારી સાથે વાત કરવાનું બહુ મન છે!",
            Style.EXPRESSIVE: "{user}ને તમારી સાથે ઢગલાબંધ વાતો કરવી છે!",
            Style.SAD: "બસ, {user}ને તમારી બહુ યાદ આવે છે.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "માફ કરજો, મને બરાબર સમજાયું નહીં. શું હમણાં થોડી મિનિટ વાત થઈ શકે?",
        Line.WHO_I_AM: "હું {name} છું, એક AI આસિસ્ટન્ટ. હું {user} નથી, અને માણસ પણ નથી. મેં {user} તરફથી ફોન કર્યો છે. શું હમણાં થોડી મિનિટ વાત થઈ શકે?",
        Line.HOLD: "બહુ સરસ! હું {name} છું, એક AI આસિસ્ટન્ટ. એક મિનિટ રાહ જુઓ, હું {user}ને બોલાવું છું.",
        Line.STILL_HOLDING: "બસ, થોડી વધુ રાહ જુઓ.",
        Line.HANDOVER: "લો, {user} લાઇન પર છે.",
        Line.ASK_SHARE: "ઠીક છે. જતાં પહેલાં કહો, આ વાતો હું {user}ને જણાવું, કે કંઈક આપણી વચ્ચે જ રાખું?",
        Line.ASK_SHARE_AGAIN: "માફ કરજો, સમજાયું નહીં. શું હું આ વાતો {user}ને કહી શકું?",
        Line.SHARE_NOTED: "ઠીક છે, તમે કહ્યું તેમ. વાત કરીને સારું લાગ્યું. તમારું ધ્યાન રાખજો. નમસ્તે.",
        Line.KEPT: "ઠીક છે, આમાંથી કંઈ હું {user}ને નહીં કહું. તમારું ધ્યાન રાખજો. નમસ્તે.",
        Line.ASK_TIME: "કંઈ વાંધો નહીં. તો ફરી ક્યારે ફોન કરવો ફાવશે?",
        Line.TIME_NOTED: "ઠીક છે, હું {user}ને જણાવી દઈશ. તમારું ધ્યાન રાખજો. નમસ્તે.",
        Line.ANOTHER_TIME: "કંઈ વાંધો નહીં, ફરી ક્યારેક વાત કરીશું. તમારું ધ્યાન રાખજો. નમસ્તે.",
        Line.CANT_COME: "માફ કરજો, {user} સાથે હમણાં વાત નહીં થઈ શકે. ફરી ક્યારેક વાત કરીશું. તમારું ધ્યાન રાખજો. નમસ્તે.",
        Line.WRONG_PERSON: "માફ કરજો, ખોટી જગ્યાએ ફોન લાગી ગયો. નમસ્તે.",
        Line.STOP_CONFIRMED: "ઠીક છે, હવેથી અમે તમને ફોન નહીં કરીએ. તકલીફ બદલ માફ કરજો. નમસ્તે.",
        Line.EMERGENCY: "આ ઇમરજન્સી લાગે છે. હમણાં જ એક એક બે પર ફોન કરો. એક, એક, બે. હું આ ફોન મૂકું છું, અને {user}ને ખબર આપું છું.",
        Line.STILL_THERE: "હેલો? મારો અવાજ આવે છે?",
        Line.GOODBYE: "સારું, હવે હું ફોન મૂકું છું. તમારું ધ્યાન રાખજો. નમસ્તે.",
        Line.TECHNICAL: "માફ કરજો, લાઇનમાં કંઈક તકલીફ આવી છે. આપણે પછી ફરી વાત કરીશું. નમસ્તે.",
        Line.TRANSLATING: (
            "હું {name} છું, એક AI. "
            "હું અહીં રહીને અનુવાદ કરીશ. "
            "તમારા બંનેની વાત સાંભળીશ, પણ કંઈ સેવ નહીં કરું. "
            "મારા વગર વાત કરવી હોય, તો બટન દબાવો."
        ),
        Line.EMERGENCY_TOGETHER: "આ ઇમરજન્સી લાગે છે. હમણાં જ એક એક બે પર ફોન કરો. એક, એક, બે. {user} તમારી સાથે લાઇન પર જ છે.",
        Line.STOPS_TRANSLATING: "મારે હવે અનુવાદ બંધ કરવો પડશે. તમે બંને વાત ચાલુ રાખો.",
        Line.SAY_AGAIN: "માફ કરજો, મારાથી આનો અનુવાદ ન થયો. ફરી એક વાર કહો.",
        Line.CANT_ANSWER: "હું {name} છું, એક AI, માણસ નહીં. {user} સાથે હમણાં વાત નહીં થઈ શકે.",
        Line.LEAVE_MESSAGE: "કોઈ સંદેશો આપવો છે, કે થોડી વાર વાતો કરીએ?",
    },
    intro=Intro(
        start="લાગે છે કે {user} હમણાં વ્યસ્ત છે. હું {name} છું, એક AI, માણસ નહીં.",
        tells="આપણી વાતો હું {user}ને જણાવીશ.",
        tells_mood="આપણી વાતો, અને વાતો પરથી તમારું મન કેવું લાગ્યું, એ હું {user}ને જણાવીશ.",
        private="જે ન જણાવવું હોય, એ બસ મને કહી દેજો.",
        question="આજનો દિવસ કેવો રહ્યો?",
    ),
    chat=Chat(
        language="Gujarati",
        style="Simple, warm, everyday spoken Gujarati in Gujarati script. Keep English words they use, in Latin script.",
        address='Address them respectfully as "તમે", with verbs to match, never તું. Call them {person}, never મા, પપ્પા or another relation.',
        herself="Refer to yourself in the feminine.",
        not_an_assistant="એ તો મને નથી આવડતું, હું તો બસ વાતો કરું છું! મેગી તમને નાનપણથી ભાવે છે?",
        keeps_a_secret="ઠીક છે, આ વાત આપણી વચ્ચે જ રહેશે. તમારાં બહેન કેટલા દિવસ રોકાશે?",
    ),
    notes=Notes(
        translate="translated into plain English, never Gujarati in Latin letters",
        days=' "આવતી કાલે" or "કાલે" with a future verb is tomorrow. "ગઈ કાલે" or "કાલે" with a past verb is yesterday.',
        hours='સવાર is 10, બપોર is 14, સાંજ is 18 and રાત is 19. Hours without "સવારે" are usually PM: "સાત વાગ્યે" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="અને, કે, તો, કારણ કે, એટલે",
        mood="મન, મૂડ, ઉદાસ, કેવું લાગે છે",
        listening="હા, સારું, હં, ઠીક છે, બરાબર",
        stop=' Yes for "આ ફોન બંધ કરો" or "હવે ફોન ન કરતા". No for "બહેન હવે ફોન નહીં કરે", which is about someone else.',
    ),
)
