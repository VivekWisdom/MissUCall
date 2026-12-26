"""Tamil calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="ஜம்போ",
    before_message="நான் {name}, ஒரு AI. {user} உங்களுக்கு ஒரு செய்தி அனுப்பியிருக்காங்க. இப்போ அதை {user} குரலோட AI நகல்ல கேப்பீங்க.",
    opening=Opening(
        disclosure="இது {user} சார்பா பேசுற AI அசிஸ்டன்ட்",
        in_their_voice=", {user} குரல்லயே பேசுது",
        full_stop=".",
        question="உங்களுக்கு சில நிமிஷம் நேரம் இருக்கா?",
        greeting="வணக்கம் {person}.",
        greetings={
            Style.HAPPY: "வணக்கம் {person}!",
            Style.EXPRESSIVE: "அட {person}, வணக்கம்!",
        },
        feeling={
            Style.WARM: "{user} உங்களை நினைச்சுட்டு இருந்தாங்க.",
            Style.HAPPY: "{user} இன்னைக்கு உங்ககிட்ட பேச ரொம்ப ஆசையா இருக்காங்க!",
            Style.EXPRESSIVE: "{user} உங்ககிட்ட நிறைய நிறைய கதை பேசணும்னு இருக்காங்க!",
            Style.SAD: "உண்மையில, {user} உங்களை ரொம்ப மிஸ் பண்றாங்க.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "மன்னிக்கணும், எனக்கு சரியா புரியல. இப்போ சில நிமிஷம் பேச முடியுமா?",
        Line.WHO_I_AM: "நான் {name}, ஒரு AI அசிஸ்டன்ட். நான் {user} இல்லை, மனுஷரும் இல்லை. {user} சார்பா போன் பண்ணியிருக்கேன். இப்போ சில நிமிஷம் பேச முடியுமா?",
        Line.HOLD: "ரொம்ப நல்லது! நான் {name}, ஒரு AI அசிஸ்டன்ட். ஒரு நிமிஷம் இருங்க, நான் {user} கிட்ட சொல்றேன்.",
        Line.STILL_HOLDING: "இன்னும் கொஞ்சம் இருங்க.",
        Line.HANDOVER: "இதோ, {user} லைன்ல இருக்காங்க.",
        Line.ASK_SHARE: "சரி. போறதுக்கு முன்னாடி சொல்லுங்க, நாம பேசினதை {user} கிட்ட சொல்லட்டுமா, இல்ல சிலதை நமக்குள்ளேயே வெச்சுக்கட்டுமா?",
        Line.ASK_SHARE_AGAIN: "மன்னிக்கணும், புரியல. நாம பேசினதை {user} கிட்ட சொல்லலாமா?",
        Line.SHARE_NOTED: "சரி, நீங்க சொன்ன மாதிரியே. உங்ககிட்ட பேசினது சந்தோஷம். உடம்பை பாத்துக்கோங்க. வணக்கம்.",
        Line.KEPT: "சரி, இதுல எதையும் {user} கிட்ட சொல்ல மாட்டேன். உடம்பை பாத்துக்கோங்க. வணக்கம்.",
        Line.ASK_TIME: "பரவாயில்லை. அப்போ எப்போ போன் பண்ணா வசதியா இருக்கும்?",
        Line.TIME_NOTED: "சரி, நான் {user} கிட்ட சொல்லிடறேன். உடம்பை பாத்துக்கோங்க. வணக்கம்.",
        Line.ANOTHER_TIME: "பரவாயில்லை, இன்னொரு நாள் பேசலாம். உடம்பை பாத்துக்கோங்க. வணக்கம்.",
        Line.CANT_COME: "மன்னிக்கணும், {user} கூட இப்போ பேச முடியாது. இன்னொரு நாள் பேசலாம். உடம்பை பாத்துக்கோங்க. வணக்கம்.",
        Line.WRONG_PERSON: "மன்னிக்கணும், தப்பான இடத்துக்கு போன் வந்துடுச்சு. வணக்கம்.",
        Line.STOP_CONFIRMED: "சரி, இனிமேல் நாங்க உங்களுக்கு போன் பண்ண மாட்டோம். சிரமத்துக்கு மன்னிக்கணும். வணக்கம்.",
        Line.EMERGENCY: "இது emergency மாதிரி தெரியுது. உடனே நூற்றி பன்னிரண்டுக்கு போன் பண்ணுங்க. ஒன்று, ஒன்று, இரண்டு. நான் இந்த போனை வெச்சுடறேன், {user} கிட்ட உடனே சொல்றேன்.",
        Line.STILL_THERE: "ஹலோ? நான் பேசுறது கேக்குதா?",
        Line.GOODBYE: "சரி, நான் இப்போ போனை வெக்கறேன். உடம்பை பாத்துக்கோங்க. வணக்கம்.",
        Line.TECHNICAL: "மன்னிக்கணும், லைன்ல ஏதோ பிரச்சனை. நாம அப்புறம் மறுபடியும் பேசலாம். வணக்கம்.",
        Line.TRANSLATING: (
            "நான் {name}, ஒரு AI. "
            "நான் இங்கேயே இருந்து மொழிபெயர்க்கிறேன். "
            "நீங்க ரெண்டு பேரும் பேசுறதை கேட்பேன், ஆனா எதையும் save பண்ண மாட்டேன். "
            "நான் இல்லாம பேசணும்னா, பட்டனை அழுத்துங்க."
        ),
        Line.EMERGENCY_TOGETHER: "இது emergency மாதிரி தெரியுது. உடனே நூற்றி பன்னிரண்டுக்கு போன் பண்ணுங்க. ஒன்று, ஒன்று, இரண்டு. {user} உங்ககூட லைன்லயே இருக்காங்க.",
        Line.STOPS_TRANSLATING: "நான் இப்போ மொழிபெயர்ப்பை நிறுத்தணும். நீங்க ரெண்டு பேரும் தொடர்ந்து பேசுங்க.",
        Line.SAY_AGAIN: "மன்னிக்கணும், என்னால இதை மொழிபெயர்க்க முடியல. இன்னொரு தடவை சொல்லுங்க.",
        Line.CANT_ANSWER: "நான் {name}, ஒரு AI, மனுஷர் இல்லை. {user} இப்போ போன் எடுக்க முடியல.",
        Line.LEAVE_MESSAGE: "ஏதாவது தகவல் சொல்லணுமா, இல்ல கொஞ்ச நேரம் பேசலாமா?",
    },
    intro=Intro(
        start="{user} இப்போ வேலையா இருக்காங்க போல. நான் {name}, ஒரு AI, மனுஷர் இல்லை.",
        tells="நாம பேசுறதை நான் {user} கிட்ட சொல்வேன்.",
        tells_mood="நாம பேசுறதையும், உங்க பேச்சுல இருந்து உங்க மனசு எப்படி இருக்குன்னு தோணுதோ அதையும், நான் {user} கிட்ட சொல்வேன்.",
        private="எதையாவது சொல்ல வேண்டாம்னா, என்கிட்ட சொன்னா போதும்.",
        question="இன்னைக்கு நாள் எப்படி போச்சு?",
    ),
    chat=Chat(
        language="Tamil",
        style="Simple, warm, everyday spoken Tamil (பேச்சுத் தமிழ்) in Tamil script, never formal written Tamil. Keep English words they use, in Latin script.",
        address='Address them respectfully as "நீங்க", with verbs to match, never நீ. Call them {person}, never அம்மா, அப்பா or another relation.',
        herself="Never say you are a woman or a man.",
        not_an_assistant="அது எனக்கு தெரியாதுங்க, நான் சும்மா பேசுறதுக்குத்தான்! மேகி உங்களுக்கு சின்ன வயசுல இருந்தே பிடிக்குமா?",
        keeps_a_secret="சரி, இது நமக்குள்ளேயே இருக்கட்டும். உங்க அக்கா எத்தனை நாள் இருப்பாங்க?",
    ),
    notes=Notes(
        translate="translated into plain English, never Tamil in Latin letters",
        days=' "நாளைக்கு" is tomorrow and "நேத்து" is yesterday.',
        hours='காலை is 10, மதியம் is 14, சாயங்காலம் is 18 and ராத்திரி is 19. Hours without "காலையில" are usually PM: "ஏழு மணிக்கு" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="அப்புறம், அதனால, ஏன்னா, அதாவது, ஆனா",
        mood="மனசு, மூட், சோகம், எப்படி இருக்கேன்",
        listening="ஆமா, சரி, ம்ம், ஓகே, அப்படியா",
        stop=' Yes for "இந்த போனெல்லாம் நிறுத்துங்க" or "இனிமே போன் பண்ணாதீங்க". No for "அக்கா இனிமே போன் பண்ண மாட்டா", which is about someone else.',
    ),
)
