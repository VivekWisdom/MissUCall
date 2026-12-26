"""Malayalam calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="ജംബോ",
    opening=Opening(
        disclosure="ഇത് {user}-ന്റെ AI അസിസ്റ്റന്റ് ആണ്",
        in_their_voice=", {user}-ന്റെ തന്നെ ശബ്ദത്തിലാണ് സംസാരിക്കുന്നത്",
        full_stop=".",
        question="നിങ്ങൾക്ക് കുറച്ച് മിനിറ്റ് സമയമുണ്ടോ?",
        greeting="നമസ്കാരം {person}.",
        greetings={
            Style.HAPPY: "നമസ്കാരം {person}!",
            Style.EXPRESSIVE: "ആഹാ {person}, നമസ്കാരം!",
        },
        feeling={
            Style.WARM: "{user} നിങ്ങളെ ഓർക്കുകയായിരുന്നു.",
            Style.HAPPY: "{user}-ന് ഇന്ന് നിങ്ങളോട് സംസാരിക്കാൻ വലിയ ആഗ്രഹമുണ്ട്!",
            Style.EXPRESSIVE: "{user}-ന് നിങ്ങളോട് ഒരുപാട് വിശേഷങ്ങൾ പറയാനുണ്ട്!",
            Style.SAD: "സത്യം പറഞ്ഞാൽ, {user} നിങ്ങളെ ഒരുപാട് മിസ്സ് ചെയ്യുന്നുണ്ട്.",
        },
    ),
    lines={
        Line.ASK_AGAIN: "ക്ഷമിക്കണം, എനിക്ക് ശരിക്ക് മനസ്സിലായില്ല. ഇപ്പോൾ കുറച്ച് മിനിറ്റ് സംസാരിക്കാമോ?",
        Line.WHO_I_AM: "ഞാൻ {name}, ഒരു AI അസിസ്റ്റന്റ് ആണ്. ഞാൻ {user} അല്ല, മനുഷ്യനുമല്ല. {user}-ന് വേണ്ടിയാണ് വിളിക്കുന്നത്. ഇപ്പോൾ കുറച്ച് മിനിറ്റ് സംസാരിക്കാമോ?",
        Line.HOLD: "വളരെ സന്തോഷം! ഞാൻ {name}, ഒരു AI അസിസ്റ്റന്റ് ആണ്. ഒരു മിനിറ്റ് നിൽക്കൂ, ഞാൻ {user}-നെ വിളിക്കാം.",
        Line.STILL_HOLDING: "കുറച്ചുകൂടി നിൽക്കൂ.",
        Line.HANDOVER: "ഇതാ, {user} ലൈനിലുണ്ട്.",
        Line.ASK_SHARE: "ശരി. പോകുന്നതിന് മുമ്പ് പറയൂ, നമ്മൾ സംസാരിച്ചത് ഞാൻ {user}-നോട് പറയട്ടെ, അതോ ചിലത് നമ്മുടെ ഇടയിൽ മാത്രം വെക്കണോ?",
        Line.ASK_SHARE_AGAIN: "ക്ഷമിക്കണം, മനസ്സിലായില്ല. ഈ കാര്യങ്ങൾ {user}-നോട് പറയട്ടെ?",
        Line.SHARE_NOTED: "ശരി, നിങ്ങൾ പറഞ്ഞതുപോലെ. സംസാരിച്ചതിൽ സന്തോഷം. ആരോഗ്യം ശ്രദ്ധിക്കണേ. നമസ്കാരം.",
        Line.KEPT: "ശരി, ഇതൊന്നും ഞാൻ {user}-നോട് പറയില്ല. ആരോഗ്യം ശ്രദ്ധിക്കണേ. നമസ്കാരം.",
        Line.ASK_TIME: "സാരമില്ല. പിന്നെ എപ്പോൾ വിളിച്ചാൽ സൗകര്യമാകും?",
        Line.TIME_NOTED: "ശരി, ഞാൻ {user}-നോട് പറയാം. ആരോഗ്യം ശ്രദ്ധിക്കണേ. നമസ്കാരം.",
        Line.ANOTHER_TIME: "സാരമില്ല, പിന്നീടൊരിക്കൽ സംസാരിക്കാം. ആരോഗ്യം ശ്രദ്ധിക്കണേ. നമസ്കാരം.",
        Line.CANT_COME: "ക്ഷമിക്കണം, {user}-നോട് ഇപ്പോൾ സംസാരിക്കാൻ പറ്റില്ല. പിന്നീടൊരിക്കൽ സംസാരിക്കാം. ആരോഗ്യം ശ്രദ്ധിക്കണേ. നമസ്കാരം.",
        Line.WRONG_PERSON: "ക്ഷമിക്കണം, തെറ്റായ സ്ഥലത്തേക്കാണ് വിളിച്ചത്. നമസ്കാരം.",
        Line.STOP_CONFIRMED: "ശരി, ഇനി ഞങ്ങൾ നിങ്ങളെ വിളിക്കില്ല. ബുദ്ധിമുട്ടിച്ചതിന് ക്ഷമിക്കണം. നമസ്കാരം.",
        Line.EMERGENCY: "ഇത് emergency ആണെന്ന് തോന്നുന്നു. ഇപ്പോൾത്തന്നെ നൂറ്റിപ്പന്ത്രണ്ടിലേക്ക് വിളിക്കൂ. ഒന്ന്, ഒന്ന്, രണ്ട്. ഞാൻ ഈ ഫോൺ വെക്കുകയാണ്, {user}-നെ ഉടനെ അറിയിക്കുകയാണ്.",
        Line.STILL_THERE: "ഹലോ? ഞാൻ പറയുന്നത് കേൾക്കാമോ?",
        Line.GOODBYE: "ശരി, ഞാൻ ഇപ്പോൾ ഫോൺ വെക്കുകയാണ്. ആരോഗ്യം ശ്രദ്ധിക്കണേ. നമസ്കാരം.",
        Line.TECHNICAL: "ക്ഷമിക്കണം, ലൈനിൽ എന്തോ തകരാറുണ്ട്. നമുക്ക് പിന്നീട് വീണ്ടും സംസാരിക്കാം. നമസ്കാരം.",
        Line.TRANSLATING: (
            "ഞാൻ {name}, ഒരു AI ആണ്. "
            "ഞാൻ ഇവിടെ നിന്ന് വിവർത്തനം ചെയ്യാം. "
            "നിങ്ങൾ രണ്ടുപേരും പറയുന്നത് കേൾക്കും, പക്ഷേ ഒന്നും save ചെയ്യില്ല. "
            "ഞാനില്ലാതെ സംസാരിക്കണമെങ്കിൽ, ബട്ടൺ അമർത്തൂ."
        ),
        Line.EMERGENCY_TOGETHER: "ഇത് emergency ആണെന്ന് തോന്നുന്നു. ഇപ്പോൾത്തന്നെ നൂറ്റിപ്പന്ത്രണ്ടിലേക്ക് വിളിക്കൂ. ഒന്ന്, ഒന്ന്, രണ്ട്. {user} നിങ്ങളുടെ കൂടെ ലൈനിലുണ്ട്.",
        Line.STOPS_TRANSLATING: "എനിക്ക് ഇപ്പോൾ വിവർത്തനം നിർത്തണം. നിങ്ങൾ രണ്ടുപേരും സംസാരം തുടരൂ.",
        Line.SAY_AGAIN: "ക്ഷമിക്കണം, എനിക്ക് ഇത് വിവർത്തനം ചെയ്യാൻ കഴിഞ്ഞില്ല. ഒന്നുകൂടി പറയൂ.",
        Line.CANT_ANSWER: "ഞാൻ {name}, ഒരു AI ആണ്, മനുഷ്യനല്ല. {user}-ന് ഇപ്പോൾ ഫോൺ എടുക്കാൻ പറ്റുന്നില്ല.",
        Line.LEAVE_MESSAGE: "എന്തെങ്കിലും സന്ദേശം പറയണോ, അതോ കുറച്ചുനേരം സംസാരിക്കാമോ?",
    },
    intro=Intro(
        start="{user} ഇപ്പോൾ തിരക്കിലാണെന്ന് തോന്നുന്നു. ഞാൻ {name}, ഒരു AI ആണ്, മനുഷ്യനല്ല.",
        tells="നമ്മൾ സംസാരിക്കുന്നത് ഞാൻ {user}-നോട് പറയും.",
        tells_mood="നമ്മൾ സംസാരിക്കുന്നതും, നിങ്ങളുടെ വാക്കുകളിൽ നിന്ന് മനസ്സ് എങ്ങനെയുണ്ടെന്ന് തോന്നിയതും, ഞാൻ {user}-നോട് പറയും.",
        private="എന്തെങ്കിലും പറയേണ്ടെങ്കിൽ, എന്നോട് അങ്ങനെ പറഞ്ഞാൽ മതി.",
        question="ഇന്നത്തെ ദിവസം എങ്ങനെയുണ്ടായിരുന്നു?",
    ),
    chat=Chat(
        language="Malayalam",
        style="Simple, warm, everyday spoken Malayalam in Malayalam script, never formal written Malayalam. Keep English words they use, in Latin script.",
        address='Address them respectfully as "നിങ്ങൾ", never നീ. Call them {person}, never അമ്മ, അച്ഛൻ or another relation.',
        herself="Never say you are a woman or a man.",
        not_an_assistant="അതൊന്നും എനിക്കറിയില്ല, ഞാൻ വെറുതെ വർത്തമാനം പറയാനാണ്! മാഗി നിങ്ങൾക്ക് ചെറുപ്പം മുതലേ ഇഷ്ടമാണോ?",
        keeps_a_secret="ശരി, ഈ കാര്യം നമ്മുടെ ഇടയിൽ ഇരിക്കട്ടെ. നിങ്ങളുടെ ചേച്ചി എത്ര ദിവസം ഉണ്ടാകും?",
    ),
    notes=Notes(
        translate="translated into plain English, never Malayalam in Latin letters",
        days=' "നാളെ" is tomorrow and "ഇന്നലെ" is yesterday.',
        hours='രാവിലെ is 10, ഉച്ച is 14, വൈകുന്നേരം is 18 and രാത്രി is 19. Hours without "രാവിലെ" are usually PM: "ഏഴ് മണിക്ക്" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="പിന്നെ, എന്ന്, അതുകൊണ്ട്, കാരണം, അതായത്",
        mood="മനസ്സ്, മൂഡ്, വിഷമം, എങ്ങനെയുണ്ട്",
        listening="അതെ, ശരി, ഉം, ഓക്കേ, അതേയതെ",
        stop=' Yes for "ഈ ഫോൺ വിളി നിർത്തൂ" or "ഇനി വിളിക്കരുത്". No for "ചേച്ചി ഇനി വിളിക്കില്ല", which is about someone else.',
    ),
)
