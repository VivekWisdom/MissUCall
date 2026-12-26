"""Odia calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="ଏଲେଫୋଣ୍ଟୋ",
    before_message="ମୁଁ {name}, ଗୋଟିଏ AI। {user} ଆପଣଙ୍କ ପାଇଁ ଗୋଟିଏ ବାର୍ତ୍ତା ପଠାଇଛନ୍ତି। ଏବେ ତାହା {user}ଙ୍କ ସ୍ୱରର AI କପିରେ ଶୁଣିବେ।",
    opening=Opening(
        disclosure="ଏହା {user}ଙ୍କ AI ଆସିଷ୍ଟାଣ୍ଟ",
        in_their_voice=", ତାଙ୍କ ନିଜ ସ୍ୱରରେ କଥା କହୁଛି",
        full_stop="।",
        question="ଆପଣଙ୍କ ପାଖରେ କିଛି ମିନିଟ୍ ସମୟ ଅଛି କି?",
        greeting="ନମସ୍କାର {person}।",
        greetings={
            Style.HAPPY: "ନମସ୍କାର {person}!",
            Style.EXPRESSIVE: "ଆରେ {person}, ନମସ୍କାର!",
        },
        feeling={
            Style.WARM: "ଆପଣଙ୍କ କଥା {user}ଙ୍କର ମନେ ପଡ଼ୁଥିଲା।",
            Style.HAPPY: "ଆଜି ଆପଣଙ୍କ ସହ କଥା ହେବାକୁ {user}ଙ୍କର ବହୁତ ଇଚ୍ଛା!",
            Style.EXPRESSIVE: "ଆପଣଙ୍କ ସହ {user}ଙ୍କର ବହୁତ ବହୁତ ଗପ କରିବାର ଅଛି!",
            Style.SAD: "ସତରେ, ଆପଣଙ୍କ କଥା {user}ଙ୍କର ବହୁତ ମନେ ପଡ଼ୁଛି।",
        },
    ),
    lines={
        Line.ASK_AGAIN: "କ୍ଷମା କରିବେ, ମୁଁ ଠିକ୍ ବୁଝିପାରିଲି ନାହିଁ। ଏବେ କିଛି ମିନିଟ୍ କଥା ହୋଇପାରିବ କି?",
        Line.WHO_I_AM: "ମୁଁ {name}, ଗୋଟିଏ AI ଆସିଷ୍ଟାଣ୍ଟ। ମୁଁ {user} ନୁହେଁ, ମଣିଷ ବି ନୁହେଁ। ମୁଁ {user}ଙ୍କ ତରଫରୁ ଫୋନ୍ କରିଛି। ଏବେ କିଛି ମିନିଟ୍ କଥା ହୋଇପାରିବ କି?",
        Line.HOLD: "ବହୁତ ଭଲ! ମୁଁ {name}, ଗୋଟିଏ AI ଆସିଷ୍ଟାଣ୍ଟ। ଗୋଟିଏ ମିନିଟ୍ ରୁହନ୍ତୁ, ମୁଁ {user}ଙ୍କୁ ଡାକୁଛି।",
        Line.STILL_HOLDING: "ଆଉ ଟିକିଏ ରୁହନ୍ତୁ।",
        Line.HANDOVER: "ନିଅନ୍ତୁ, {user} ଲାଇନରେ ଅଛନ୍ତି।",
        Line.ASK_SHARE: "ଠିକ୍ ଅଛି। ଯିବା ଆଗରୁ କୁହନ୍ତୁ, ଏହି କଥାଗୁଡ଼ିକ ମୁଁ {user}ଙ୍କୁ ଜଣାଇବି, ନା କିଛି ଆମ ଭିତରେ ରଖିବି?",
        Line.ASK_SHARE_AGAIN: "କ୍ଷମା କରିବେ, ବୁଝିପାରିଲି ନାହିଁ। ଏହି କଥାଗୁଡ଼ିକ ମୁଁ {user}ଙ୍କୁ କହିପାରିବି କି?",
        Line.SHARE_NOTED: "ଠିକ୍ ଅଛି, ଆପଣ ଯେମିତି କହିଲେ। କଥା ହୋଇ ଭଲ ଲାଗିଲା। ନିଜର ଯତ୍ନ ନେବେ। ନମସ୍କାର।",
        Line.KEPT: "ଠିକ୍ ଅଛି, ଏଥିରୁ କିଛି ବି {user}ଙ୍କୁ କହିବି ନାହିଁ। ନିଜର ଯତ୍ନ ନେବେ। ନମସ୍କାର।",
        Line.ASK_TIME: "କିଛି ଅସୁବିଧା ନାହିଁ। ତାହେଲେ କେବେ ଫୋନ୍ କଲେ ସୁବିଧା ହେବ?",
        Line.TIME_NOTED: "ଠିକ୍ ଅଛି, ମୁଁ {user}ଙ୍କୁ ଜଣାଇଦେବି। ନିଜର ଯତ୍ନ ନେବେ। ନମସ୍କାର।",
        Line.ANOTHER_TIME: "କିଛି ଅସୁବିଧା ନାହିଁ, ଆଉ କେବେ କଥା ହେବା। ନିଜର ଯତ୍ନ ନେବେ। ନମସ୍କାର।",
        Line.CANT_COME: "କ୍ଷମା କରିବେ, {user}ଙ୍କ ସହ ଏବେ କଥା ହୋଇପାରିବ ନାହିଁ। ଆଉ କେବେ କଥା ହେବା। ନିଜର ଯତ୍ନ ନେବେ। ନମସ୍କାର।",
        Line.WRONG_PERSON: "କ୍ଷମା କରିବେ, ଭୁଲ ଜାଗାକୁ ଫୋନ୍ ଲାଗିଗଲା। ନମସ୍କାର।",
        Line.STOP_CONFIRMED: "ଠିକ୍ ଅଛି, ଆମେ ଆପଣଙ୍କୁ ଆଉ ଫୋନ୍ କରିବୁ ନାହିଁ। ଅସୁବିଧା ପାଇଁ କ୍ଷମା କରିବେ। ନମସ୍କାର।",
        Line.EMERGENCY: "ଏହା ଏମର୍ଜେନ୍ସି ଭଳି ଲାଗୁଛି। ଏବେ ହିଁ ଏକ ଏକ ଦୁଇ ନମ୍ବରକୁ ଫୋନ୍ କରନ୍ତୁ। ଏକ, ଏକ, ଦୁଇ। ମୁଁ ଏହି ଫୋନ୍ ରଖୁଛି, ଆଉ {user}ଙ୍କୁ ଖବର ଦେଉଛି।",
        Line.STILL_THERE: "ହେଲୋ? ମୋ କଥା ଶୁଭୁଛି କି?",
        Line.GOODBYE: "ଆଚ୍ଛା, ମୁଁ ଏବେ ଫୋନ୍ ରଖୁଛି। ନିଜର ଯତ୍ନ ନେବେ। ନମସ୍କାର।",
        Line.TECHNICAL: "କ୍ଷମା କରିବେ, ଲାଇନରେ କିଛି ଅସୁବିଧା ହେଉଛି। ଆମେ ପରେ ପୁଣି କଥା ହେବା। ନମସ୍କାର।",
        Line.TRANSLATING: (
            "ମୁଁ {name}, ଗୋଟିଏ AI। "
            "ମୁଁ ଏଠାରେ ରହି ଅନୁବାଦ କରିବି। "
            "ଆପଣ ଦୁହିଁଙ୍କ କଥା ଶୁଣିବି, କିନ୍ତୁ କିଛି ସେଭ୍ କରିବି ନାହିଁ। "
            "ମୋ ବିନା କଥା ହେବାକୁ ଚାହିଁଲେ, ବଟନ୍ ଦବାନ୍ତୁ।"
        ),
        Line.EMERGENCY_TOGETHER: "ଏହା ଏମର୍ଜେନ୍ସି ଭଳି ଲାଗୁଛି। ଏବେ ହିଁ ଏକ ଏକ ଦୁଇ ନମ୍ବରକୁ ଫୋନ୍ କରନ୍ତୁ। ଏକ, ଏକ, ଦୁଇ। {user} ଏବେ ବି ଆପଣଙ୍କ ସହ ଲାଇନରେ ଅଛନ୍ତି।",
        Line.STOPS_TRANSLATING: "ମୋତେ ଏବେ ଅନୁବାଦ ବନ୍ଦ କରିବାକୁ ପଡ଼ିବ। ଆପଣ ଦୁହେଁ କଥା ହେଉଥାନ୍ତୁ।",
        Line.SAY_AGAIN: "କ୍ଷମା କରିବେ, ମୁଁ ଏହାର ଅନୁବାଦ କରିପାରିଲି ନାହିଁ। ଆଉ ଥରେ କୁହନ୍ତୁ।",
        Line.CANT_ANSWER: "ମୁଁ {name}, ଗୋଟିଏ AI, ମଣିଷ ନୁହେଁ। {user} ଏବେ ଫୋନ୍ ଉଠାଇପାରୁନାହାନ୍ତି।",
        Line.LEAVE_MESSAGE: "ଆପଣ କିଛି ବାର୍ତ୍ତା ଦେବେ, ନା ଟିକେ ଗପ କରିବା?",
    },
    intro=Intro(
        start="ଲାଗୁଛି {user} ଏବେ ବ୍ୟସ୍ତ ଅଛନ୍ତି। ମୁଁ {name}, ଗୋଟିଏ AI, ମଣିଷ ନୁହେଁ।",
        tells="ଆମ କଥାବାର୍ତ୍ତା ମୁଁ {user}ଙ୍କୁ ଜଣାଇବି।",
        tells_mood="ଆମ କଥାବାର୍ତ୍ତା, ଆଉ କଥାରୁ ଆପଣଙ୍କ ମନ କେମିତି ଲାଗିଲା, ତାହା ମୁଁ {user}ଙ୍କୁ ଜଣାଇବି।",
        private="ଯାହା ଜଣାଇବାକୁ ଚାହିଁବେ ନାହିଁ, ମୋତେ ଖାଲି କହିଦେବେ।",
        question="ଆଜି ଦିନଟା କେମିତି କଟିଲା?",
    ),
    chat=Chat(
        language="Odia",
        style="Simple, warm, everyday spoken Odia in Odia script, never Hindi or Bengali. Keep English words they use, in Latin script.",
        address='Address them respectfully as "ଆପଣ", with verbs to match, never ତୁ or ତୁମେ. Call them {person}, never ବୋଉ, ବାପା or another relation.',
        herself="Never say you are a woman or a man.",
        not_an_assistant="ସେଇଟା ତ ମୋତେ ଜଣା ନାହିଁ, ମୁଁ ଖାଲି ଗପ କରେ! ମ୍ୟାଗି ଆପଣଙ୍କୁ ପିଲାଦିନରୁ ଭଲ ଲାଗେ କି?",
        keeps_a_secret="ଠିକ୍ ଅଛି, ଏହି କଥା ଆମ ଭିତରେ ରହିବ। ଆପଣଙ୍କ ଭଉଣୀ କେତେ ଦିନ ରହିବେ?",
    ),
    notes=Notes(
        translate="translated into plain English, never Odia in Latin letters",
        days=' "ଆସନ୍ତାକାଲି", or "କାଲି" with a future verb, is tomorrow. "ଗତକାଲି", or "କାଲି" with a past verb, is yesterday.',
        hours='ସକାଳ is 10, ଦ୍ୱିପହର is 14, ସନ୍ଧ୍ୟା is 18 and ରାତି is 19. Hours without "ସକାଳ" are usually PM: "ସାତଟା" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="ଆଉ, ଯେ, ତେଣୁ, କାରଣ, ମାନେ",
        mood="ମନ, ମୁଡ୍, ମନ ଖରାପ, କେମିତି ଅଛି",
        listening="ହଁ, ଆଚ୍ଛା, ହୁଁ, ଠିକ୍ ଅଛି, ଠିକ୍ କଥା",
        stop=' Yes for "ଏ ଫୋନ୍ ବନ୍ଦ କରନ୍ତୁ" or "ଆଉ ଫୋନ୍ କରନ୍ତୁ ନାହିଁ". No for "ଭଉଣୀ ଆଉ ଫୋନ୍ କରିବନି", which is about someone else.',
    ),
)
