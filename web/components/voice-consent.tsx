"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { htmlLang, type Language } from "@/lib/languages";
import { hint } from "@/lib/ui";
import { Record } from "./record";
import { useWords } from "./screens";

/** Said aloud, so each keeps its own language whatever the screen is in. */
const CONSENT: { [language in Language]: string } = {
  hi: "यह मेरी अपनी आवाज़ है, और इसे इस ऐप में क्लोन करने की मेरी अनुमति है।",
  bn: "এটা আমার নিজের গলা, আর এই অ্যাপে এটা ক্লোন করার অনুমতি আমি দিচ্ছি।",
  en: "This is my own voice, and I agree to clone it for this app.",
  ta: "இது என்னோட சொந்தக் குரல், இந்த ஆப்ல இதை குளோன் பண்ண நான் சம்மதிக்கிறேன்.",
  te: "ఇది నా సొంత గొంతు, దీన్ని ఈ యాప్‌లో క్లోన్ చేయడానికి నేను ఒప్పుకుంటున్నాను.",
  kn: "ಇದು ನನ್ನ ಸ್ವಂತ ಧ್ವನಿ, ಇದನ್ನು ಈ ಆ್ಯಪ್‌ನಲ್ಲಿ ಕ್ಲೋನ್ ಮಾಡಲು ನಾನು ಒಪ್ಪುತ್ತೇನೆ.",
  ml: "ഇത് എന്റെ സ്വന്തം ശബ്ദമാണ്, ഈ ആപ്പിൽ ഇത് ക്ലോൺ ചെയ്യാൻ ഞാൻ സമ്മതിക്കുന്നു.",
  mr: "हा माझा स्वतःचा आवाज आहे, आणि या अ‍ॅपमध्ये तो क्लोन करायला माझी परवानगी आहे.",
  gu: "આ મારો પોતાનો અવાજ છે, અને આ એપમાં એને ક્લોન કરવાની મારી મંજૂરી છે.",
  pa: "ਇਹ ਮੇਰੀ ਆਪਣੀ ਆਵਾਜ਼ ਹੈ, ਅਤੇ ਇਸ ਐਪ ਵਿੱਚ ਇਸਨੂੰ ਕਲੋਨ ਕਰਨ ਦੀ ਮੇਰੀ ਇਜਾਜ਼ਤ ਹੈ।",
  od: "ଏହା ମୋର ନିଜ ସ୍ୱର, ଆଉ ଏହି ଆପ୍‌ରେ ଏହାକୁ କ୍ଲୋନ୍ କରିବାକୁ ମୁଁ ରାଜି।",
};

/** The ticked box, then the spoken sentence. Nothing is cloned without both. */
export function VoiceConsent({ onDone }: { onDone: () => void }) {
  const words = useWords();
  const t = words.voiceConsent;
  const languages = [...new Set([words.language, "hi", "en"] as const)];
  const [agreed, setAgreed] = useState(false);
  return (
    <>
      <label className="flex items-start gap-4 text-xl">
        <input
          type="checkbox"
          checked={agreed}
          onChange={(event) => setAgreed(event.target.checked)}
          className="mt-1 size-6 shrink-0 accent-accent"
        />
        {t.agree}
      </label>
      {agreed && (
        <>
          <p className="text-xl">{t.sayOne}</p>
          {languages.map((language) => (
            <p
              key={language}
              lang={htmlLang(language)}
              className="border-l-4 border-accent pl-4 text-2xl font-semibold"
            >
              {CONSENT[language]}
            </p>
          ))}
          <Record
            seconds={10}
            start={t.record}
            save={t.save}
            saving={t.listening}
            onSave={async (clip) => {
              await api("/api/me/voice-consent?agreed=true", { method: "POST", body: clip });
              setAgreed(false);
              onDone();
            }}
          />
          <p className={hint}>{t.keepTime}</p>
        </>
      )}
    </>
  );
}
