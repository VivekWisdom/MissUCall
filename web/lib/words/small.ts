import type { Language } from "../languages.ts";

type Small = { loading: string; today: string; people: string; voice: string; settings: string };

/** The few words that show before a language has been fetched: the tabs, and "Loading". */
export const SMALL: Record<Language, Small> = {
  en: { loading: "Loading…", today: "Today", people: "People", voice: "My voice", settings: "Settings" },
  hi: { loading: "खुल रहा है…", today: "आज", people: "अपने", voice: "मेरी आवाज़", settings: "सेटिंग" },
  bn: { loading: "একটু অপেক্ষা করুন…", today: "আজ", people: "আপনজন", voice: "আমার গলা", settings: "সেটিংস" },
  ta: { loading: "திறக்குது…", today: "இன்று", people: "உறவுகள்", voice: "என் குரல்", settings: "செட்டிங்" },
  te: { loading: "తెరుచుకుంటోంది…", today: "ఈరోజు", people: "మనవాళ్ళు", voice: "నా గొంతు", settings: "సెట్టింగ్స్" },
  kn: { loading: "ತೆರೆಯುತ್ತಿದೆ…", today: "ಇಂದು", people: "ನಮ್ಮವರು", voice: "ನನ್ನ ಧ್ವನಿ", settings: "ಸೆಟ್ಟಿಂಗ್ಸ್" },
  ml: { loading: "തുറക്കുന്നു…", today: "ഇന്ന്", people: "ഉറ്റവർ", voice: "എന്റെ ശബ്ദം", settings: "ക്രമീകരണം" },
  mr: { loading: "उघडत आहे…", today: "आज", people: "आपली माणसं", voice: "माझा आवाज", settings: "सेटिंग" },
  gu: { loading: "ખૂલી રહ્યું છે…", today: "આજે", people: "આપણાં", voice: "મારો અવાજ", settings: "સેટિંગ" },
  pa: { loading: "ਖੁੱਲ੍ਹ ਰਿਹਾ ਹੈ…", today: "ਅੱਜ", people: "ਆਪਣੇ", voice: "ਮੇਰੀ ਆਵਾਜ਼", settings: "ਸੈਟਿੰਗ" },
  od: { loading: "ଖୋଲୁଛି…", today: "ଆଜି", people: "ଆପଣାର", voice: "ମୋ ସ୍ୱର", settings: "ସେଟିଂ" },
};
