import type { CallLanguage } from "./call-languages";

/**
 * Everything the called person reads, in the language of their calls. Each language says the same.
 * Worded so that it gives away nobody's gender: Hindi verbs agree with "बात" or "AI".
 */

type CallPage = {
  ready: string;
  connecting: string;
  live: string;
  ended: string;
  blocked: string;
  failed: string;
  stopped: string;
  busy: string;
  /** The AI notice, then what it says as the AI leaves and once it has left. */
  aiWillTalk: string;
  aiIsLeaving: string;
  aiHasLeft: string;
  bothOnLine: string;
  /** The buttons. The messages below quote the first one. */
  talk: string;
  talkAgain: string;
  hangUp: string;
  callNow112: string;
  call112: string;
};

export const CALL_PAGE: Record<CallLanguage, CallPage> = {
  hi: {
    ready: "आपके लिए एक कॉल है",
    connecting: "जोड़ रहे हैं…",
    live: "बात कीजिए, हम सुन रहे हैं",
    ended: "कॉल पूरी हुई। धन्यवाद।",
    blocked: "माइक्रोफ़ोन चालू कीजिए, फिर दोबारा दबाइए",
    failed: "कॉल नहीं जुड़ी। दोबारा कोशिश कीजिए।",
    stopped: "अब इस लिंक से कॉल नहीं आएगी।",
    busy: "अभी लाइन व्यस्त है। थोड़ी देर बाद कोशिश कीजिए।",
    aiWillTalk: "इस कॉल में एक AI आपसे बात करेगा",
    aiIsLeaving: "AI अब जा रहा है",
    aiHasLeft: "AI अब इस कॉल में नहीं है",
    bothOnLine: "आप दोनों अब लाइन पर हैं",
    talk: "बात करें",
    talkAgain: "फिर से बात करें",
    hangUp: "फ़ोन रखें",
    callNow112: "अभी 112 पर फ़ोन कीजिए",
    call112: "112 पर फ़ोन करें",
  },
  en: {
    ready: "There’s a call for you",
    connecting: "Connecting…",
    live: "Go ahead, we’re listening",
    ended: "The call is over. Thank you.",
    blocked: "Turn on the microphone, then press again",
    failed: "The call didn’t connect. Please try again.",
    stopped: "No more calls will come from this link.",
    busy: "The line is busy right now. Please try again in a little while.",
    aiWillTalk: "An AI will talk to you on this call",
    aiIsLeaving: "The AI is leaving now",
    aiHasLeft: "The AI is no longer on this call",
    bothOnLine: "You’re both on the line now",
    talk: "Talk",
    talkAgain: "Talk again",
    hangUp: "Hang up",
    callNow112: "Call 112 now",
    call112: "Call 112",
  },
  bn: {
    ready: "আপনার জন্য একটা কল আছে",
    connecting: "কানেক্ট হচ্ছে…",
    live: "বলুন, আমরা শুনছি",
    ended: "কল শেষ হয়েছে। ধন্যবাদ।",
    blocked: "মাইক্রোফোন চালু করুন, তারপর আবার টিপুন",
    failed: "কল লাগেনি। আবার চেষ্টা করুন।",
    stopped: "এই লিংক থেকে আর কল আসবে না।",
    busy: "লাইন এখন ব্যস্ত। একটু পরে আবার চেষ্টা করুন।",
    aiWillTalk: "এই কলে একটা AI আপনার সঙ্গে কথা বলবে",
    aiIsLeaving: "AI এখন চলে যাচ্ছে",
    aiHasLeft: "AI আর এই কলে নেই",
    bothOnLine: "আপনারা দুজনেই এখন লাইনে আছেন",
    talk: "কথা বলুন",
    talkAgain: "আবার কথা বলুন",
    hangUp: "ফোন রাখুন",
    callNow112: "এখনই 112 নম্বরে ফোন করুন",
    call112: "112 নম্বরে ফোন করুন",
  },
};

type Message = (name: string, talk: string, more: boolean) => string;

/** Sent with a call link. `more` is whether the call opens in a copy of the user's voice. */
const WITH_LINK: Record<CallLanguage, Message> = {
  hi: (name, talk, cloned) =>
    `नमस्ते ${name}! आपसे बात करने का मन है। यह लिंक खोलिए और "${talk}" दबाइए। शुरू में एक AI बोलेगा${cloned ? ", मेरी आवाज़ की कॉपी में" : ""}, फिर हमारी बात हो सकती है। कोई ऐप नहीं चाहिए। लिंक एक घंटे तक चलेगा।`,
  en: (name, talk, cloned) =>
    `Hello ${name}! I’d love to talk to you. Open this link and press “${talk}”. An AI will speak first${cloned ? ", in a copy of my voice" : ""}, and then you and I can talk. You don’t need an app. The link works for an hour.`,
  bn: (name, talk, cloned) =>
    `নমস্কার ${name}! আপনার সঙ্গে কথা বলতে ইচ্ছে করছে। এই লিংকটা খুলে "${talk}" টিপুন। শুরুতে একটা AI কথা বলবে${cloned ? ", আমার গলার কপিতে" : ""}, তারপর আমাদের কথা হতে পারে। কোনো অ্যাপ লাগবে না। লিংকটা এক ঘণ্টা চলবে।`,
};

/** Asks for their yes, before any call. `more` is whether they are an adult, whom Jumbo may chat with. */
const ASKING: Record<CallLanguage, Message> = {
  hi: (name, talk, adult) =>
    `नमस्ते ${name}! हमारी बात ज़्यादा हो सके, इसलिए कभी-कभी मेरी तरफ़ से आपको कॉल का एक लिंक मिलेगा। उसे खोलिए और "${talk}" दबाइए। कोई ऐप नहीं चाहिए। शुरू में एक AI बोलेगा, शायद मेरी आवाज़ की कॉपी में, और साफ़ बताएगा कि वह AI है। ${adult ? "अगर उस समय मुझसे बात न हो पाए, तो जंबो नाम की एक AI आपसे बात करेगी, और मुझे बता देगी कि क्या बातें हुईं और आप कैसे हैं। जो न बताना हो, बस कह दीजिए।" : "उसके बाद वह हमारी बात करा देगा, ख़ुद बातें नहीं करेगा। अगर आप व्यस्त हों, तो वह पूछेगा कि कब फ़ोन करें, और मुझे बता देगा।"} "मुझे कॉल मत करना" कहने पर ऐसी कॉल हमेशा के लिए बंद हो जाएँगी। क्या यह ${adult ? "आपको" : "आपको और आपके घर के बड़ों को"} ठीक लगेगा?`,
  en: (name, talk, adult) =>
    `Hello ${name}! I’d like us to talk more, so now and then you’ll get a call link from me. Open it and press “${talk}”. You don’t need an app. An AI will speak first, maybe in a copy of my voice, and will clearly say it’s an AI. ${adult ? "If I can’t talk just then, an AI called Jumbo will chat with you, and tell me what you talked about and how you are. If there’s something you don’t want passed on, just say so." : "Then it will connect the two of us. It won’t chat with you itself. If you’re busy, it will ask when to call and tell me."} If you say “stop calling me”, these calls will stop for good. Would that be all right with you${adult ? "" : " and with your parents"}?`,
  bn: (name, talk, adult) =>
    `নমস্কার ${name}! আমাদের যাতে আরও বেশি কথা হয়, তাই মাঝে মাঝে আমার তরফ থেকে আপনি কলের একটা লিংক পাবেন। সেটা খুলে "${talk}" টিপুন। কোনো অ্যাপ লাগবে না। শুরুতে একটা AI কথা বলবে, হয়তো আমার গলার কপিতে, আর পরিষ্কার জানিয়ে দেবে যে সে AI। ${adult ? "তখন আমার সঙ্গে কথা বলা না গেলে, জাম্বো নামের একটা AI আপনার সঙ্গে গল্প করবে, আর আমাকে জানাবে কী কী কথা হল আর আপনি কেমন আছেন। কোনো কথা আমাকে জানাতে না চাইলে, শুধু বলে দেবেন।" : "তারপর সে আমাদের দুজনকে কলে জুড়ে দেবে, নিজে গল্প করবে না। আপনি ব্যস্ত থাকলে, কখন ফোন করলে সুবিধা তা জিজ্ঞেস করে আমাকে জানাবে।"} "আমাকে আর ফোন করবেন না" বললে এমন কল চিরদিনের মতো বন্ধ হয়ে যাবে। এতে কি ${adult ? "আপনি" : "আপনি আর আপনার বাড়ির বড়রা"} রাজি?`,
};

export function messageWithLink(language: CallLanguage, name: string, cloned: boolean) {
  return WITH_LINK[language](name, CALL_PAGE[language].talk, cloned);
}

export function messageAsking(language: CallLanguage, name: string, adult: boolean) {
  return ASKING[language](name, CALL_PAGE[language].talk, adult);
}
