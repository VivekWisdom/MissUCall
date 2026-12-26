import type { Language } from "../languages.ts";

type Small = { loading: string; today: string; calendar: string; people: string; settings: string };

/** The few words that show before a language has been fetched: the tabs, and "Loading". */
export const SMALL: Record<Language, Small> = {
  en: { loading: "Loading…", today: "Today", calendar: "Calendar", people: "People", settings: "Settings" },
  hi: { loading: "खुल रहा है…", today: "आज", calendar: "कैलेंडर", people: "अपने", settings: "सेटिंग" },
  bn: { loading: "একটু অপেক্ষা করুন…", today: "আজ", calendar: "ক্যালেন্ডার", people: "আপনজন", settings: "সেটিংস" },
  ta: { loading: "திறக்குது…", today: "இன்று", calendar: "காலண்டர்", people: "உறவுகள்", settings: "செட்டிங்" },
  te: { loading: "తెరుచుకుంటోంది…", today: "ఈరోజు", calendar: "క్యాలెండర్", people: "మనవాళ్ళు", settings: "సెట్టింగ్స్" },
  kn: { loading: "ತೆರೆಯುತ್ತಿದೆ…", today: "ಇಂದು", calendar: "ಕ್ಯಾಲೆಂಡರ್", people: "ನಮ್ಮವರು", settings: "ಸೆಟ್ಟಿಂಗ್ಸ್" },
  ml: { loading: "തുറക്കുന്നു…", today: "ഇന്ന്", calendar: "കലണ്ടർ", people: "ഉറ്റവർ", settings: "സെറ്റിംഗ്സ്" },
  mr: { loading: "उघडत आहे…", today: "आज", calendar: "कॅलेंडर", people: "आपली माणसं", settings: "सेटिंग" },
  gu: { loading: "ખૂલી રહ્યું છે…", today: "આજે", calendar: "કૅલેન્ડર", people: "આપણાં", settings: "સેટિંગ" },
  pa: { loading: "ਖੁੱਲ੍ਹ ਰਿਹਾ ਹੈ…", today: "ਅੱਜ", calendar: "ਕੈਲੰਡਰ", people: "ਆਪਣੇ", settings: "ਸੈਟਿੰਗ" },
  od: { loading: "ଖୋଲୁଛି…", today: "ଆଜି", calendar: "କ୍ୟାଲେଣ୍ଡର", people: "ଆପଣାର", settings: "ସେଟିଂ" },
};
