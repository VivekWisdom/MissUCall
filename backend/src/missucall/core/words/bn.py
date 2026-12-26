"""Bengali calls."""

from ..flow import Line
from .shape import CallWords, Chat, Examples, Intro, Notes, Opening, Style

WORDS = CallWords(
    companion="জাম্বো",
    before_message="আমি {name}, একটা AI। {user} আপনাকে একটা মেসেজ পাঠিয়েছেন। এখন সেটা {user}-এর গলার AI কপিতে শুনবেন।",
    opening=Opening(
        disclosure="এটা {user}-এর AI অ্যাসিস্ট্যান্ট",
        in_their_voice=", {user}-এর নিজের গলাতেই কথা বলছে",
        full_stop="।",
        question="আপনার হাতে কি কয়েক মিনিট সময় আছে?",
        greeting="নমস্কার {person}।",
        greetings={
            Style.HAPPY: "নমস্কার {person}!",
            Style.EXPRESSIVE: "আরে {person}, নমস্কার!",
        },
        feeling={
            Style.WARM: "আপনার কথা {user}-এর মনে পড়ছিল।",
            Style.HAPPY: "আজ আপনার সঙ্গে কথা বলতে {user}-এর খুব ইচ্ছে করছে!",
            Style.EXPRESSIVE: "আপনার সঙ্গে {user}-এর অনেক অনেক গল্প করার আছে!",
            Style.SAD: "আসলে, আপনার কথা {user}-এর খুব মনে পড়ছে।",
        },
    ),
    lines={
        Line.ASK_AGAIN: "মাফ করবেন, আমি ঠিক বুঝতে পারিনি। এখন কি কয়েক মিনিট কথা বলা যাবে?",
        Line.WHO_I_AM: "আমি {name}, একটা AI অ্যাসিস্ট্যান্ট। আমি {user} নই, মানুষও নই। {user}-এর তরফ থেকে ফোন করেছি। এখন কি কয়েক মিনিট কথা বলা যাবে?",
        Line.HOLD: "খুব ভালো! আমি {name}, একটা AI অ্যাসিস্ট্যান্ট। এক মিনিট ধরুন, আমি {user}-কে ডাকছি।",
        Line.STILL_HOLDING: "আর একটু ধরুন।",
        Line.HANDOVER: "নিন, {user} লাইনে আছেন।",
        Line.ASK_SHARE: "ঠিক আছে। যাওয়ার আগে বলুন, আমি কি এই কথাগুলো {user}-কে জানাব, নাকি কিছু কথা আমাদের মধ্যেই রাখব?",
        Line.ASK_SHARE_AGAIN: "মাফ করবেন, বুঝতে পারিনি। আমি কি এই কথাগুলো {user}-কে জানাতে পারি?",
        Line.SHARE_NOTED: "ঠিক আছে, আপনি যেমন বললেন। কথা বলে ভালো লাগল। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.KEPT: "ঠিক আছে, এসবের কিছুই {user}-কে জানাব না। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.ASK_TIME: "কোনো অসুবিধা নেই। তাহলে কখন ফোন করলে ভালো হয়?",
        Line.TIME_NOTED: "ঠিক আছে, আমি {user}-কে জানিয়ে দেব। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.ANOTHER_TIME: "কোনো অসুবিধা নেই, অন্য কোনো সময় কথা হবে। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.CANT_COME: "মাফ করবেন, {user}-এর সঙ্গে এখন কথা বলা যাবে না। অন্য কোনো সময় কথা হবে। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.WRONG_PERSON: "মাফ করবেন, ভুল জায়গায় ফোন চলে গেছে। নমস্কার।",
        Line.STOP_CONFIRMED: "ঠিক আছে, আমরা আপনাকে আর ফোন করব না। অসুবিধার জন্য মাফ করবেন। নমস্কার।",
        Line.EMERGENCY: "এটা emergency বলে মনে হচ্ছে। এখনই একশো বারো নম্বরে ফোন করুন। এক, এক, দুই। আমি এই ফোনটা রাখছি, আর {user}-কে খবর দিচ্ছি।",
        Line.STILL_THERE: "হ্যালো? আমার কথা শুনতে পাচ্ছেন?",
        Line.GOODBYE: "আচ্ছা, আমি এখন ফোন রাখছি। নিজের খেয়াল রাখবেন। নমস্কার।",
        Line.TECHNICAL: "মাফ করবেন, লাইনে একটু অসুবিধা হচ্ছে। আমরা পরে আবার কথা বলব। নমস্কার।",
        Line.TRANSLATING: (
            "আমি {name}, একটা AI। "
            "আমি থেকে অনুবাদ করব। "
            "আপনাদের দুজনের কথা শুনব, কিন্তু কিছুই save করব না। "
            "আমাকে ছাড়া কথা বলতে চাইলে বোতামটা টিপুন।"
        ),
        Line.EMERGENCY_TOGETHER: "এটা emergency বলে মনে হচ্ছে। এখনই একশো বারো নম্বরে ফোন করুন। এক, এক, দুই। {user} আপনার সঙ্গে লাইনে আছেন।",
        Line.STOPS_TRANSLATING: "আমাকে এখন অনুবাদ বন্ধ করতে হচ্ছে। আপনারা দুজন কথা বলতে থাকুন।",
        Line.SAY_AGAIN: "মাফ করবেন, আমি এটার অনুবাদ করতে পারিনি। আর একবার বলুন।",
        Line.CANT_ANSWER: "আমি {name}, একটা AI, মানুষ নই। {user} এখন ফোন ধরতে পারছেন না।",
        Line.LEAVE_MESSAGE: "আপনি কি কোনো বার্তা রেখে যাবেন, নাকি একটু গল্প করব?",
    },
    intro=Intro(
        start="মনে হচ্ছে {user} এখন ব্যস্ত আছেন। আমি {name}, একটা AI, মানুষ নই।",
        tells="আমাদের কথাগুলো আমি {user}-কে জানাব।",
        tells_mood="আমাদের কথাগুলো, আর আপনার কথা থেকে আপনার মন কেমন মনে হয়, দুটোই আমি {user}-কে জানাব।",
        private="কোনো কথা {user}-কে জানাতে না চাইলে, আমাকে শুধু বলে দেবেন।",
        question="আজকের দিনটা কেমন কাটল?",
    ),
    chat=Chat(
        language="Bengali",
        style="Simple, warm, everyday spoken Bengali (চলিত ভাষা) in Bengali script, as people speak in Kolkata. Keep English words they use, in Latin script.",
        address='Address them respectfully as "আপনি", with verbs to match, never তুমি. Call them {person}, never মা, বাবা or another relation.',
        herself="Never say you are a woman or a man.",
        not_an_assistant="এটা তো আমি জানি না, আমি শুধু গল্প করি! ম্যাগি কি ছোটবেলা থেকেই আপনার পছন্দ?",
        keeps_a_secret="ঠিক আছে, এই কথাটা আমাদের মধ্যেই থাকবে। আপনার বোন কতদিন থাকবেন?",
    ),
    notes=Notes(
        translate="translated into plain English, never Bengali in Latin letters",
        days=' "কাল" with আসবে, যাব or হবে is tomorrow. "কাল" with গেছিলাম, এসেছিল or ছিল is yesterday. যাচ্ছি with a later day is a plan, so write "Going to", not "Went to".',
        hours='বিকেল is 16, সন্ধ্যা is 18 and রাত is 19. Hours without "সকাল" are usually PM: "সাতটা" in the evening is 19.',
    ),
    examples=Examples(
        breaking_off="আর, যে, তাই, কারণ, মানে",
        mood="মন, মুড, মন খারাপ, কেমন আছি",
        listening='হ্যাঁ, আচ্ছা, হুম, ঠিক আছে, ঠিকই, but not "আচ্ছা শোনো"',
        stop=' Yes for "এসব ফোন বন্ধ করো" or "আর ফোন কোরো না". No for "দিদি আর ফোন করবে না", which is about someone else.',
    ),
)
