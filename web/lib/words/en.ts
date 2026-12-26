import type { Language } from "../languages.ts";

/**
 * Every word on the screens, in English. `bn.ts` has the same keys, or the type check fails. The
 * other languages are flat lists in `more`: see `flat.ts`.
 * [Square brackets] mark a link, a name in bold or words in another language: see `Marked`.
 */
export const en = {
  language: "en" as Language,
  locale: "en-IN",

  loading: "Loading…",
  next: "Next",
  back: "Back",
  cancel: "Cancel",
  save: "Save",
  tryAgain: "Try again",
  didntSave: "That didn’t save. Try again.",
  practiceCall: "Start a practice call",
  sendLink: "Send them a call link",
  addSomeone: "Add someone",
  addThem: "Add them",
  nameDidntSave: "That didn’t save. Use a plain name without punctuation, then try again.",
  yourNameDidntSave: "That name didn’t save. Use a plain name without punctuation.",
  personGone: "This person isn’t here any more.",
  backToPeople: "Back to People",
  oneMoment: "One moment…",
  hearIt: "Hear it",
  openingFailed: "The opening couldn’t be made just now. Try again in a moment.",
  copyLink: "Copy link",
  copied: "Copied",
  /** Between choices, as in "9 AM to 10 AM, or 2 PM to 3 PM". */
  or: ", or ",
  /** `hour` is from 0 to 23, and `time` is what a 12-hour clock shows, such as "6:30". */
  clock: (hour: number, time: string) => `${time} ${hour < 12 ? "AM" : "PM"}`,
  /** Shown with text that a model translated. Empty in English, which is what notes are kept in. */
  translated: "",

  choice: {
    label: "Language of the app",
    /** Empty in English, which needs no warning. */
    isNew: "",
  },
  nav: { today: "Today", calendar: "Calendar", people: "People", settings: "Settings" },
  loadFailed: "This page couldn’t load. Try again in a moment.",

  welcome: {
    title: "You need a space to see this",
    text: (app: string) =>
      `${app} keeps each visitor’s people and recaps in a private space. Opening one takes a moment, and you don’t need to sign in.`,
    whatIs: (app: string) => `What is ${app}?`,
    kept: "Your space is kept in this browser with a cookie, and deleted after three days unless you sign in. Please don’t use real names or private matters.",
    open: "Try it",
    opening: "Opening…",
    badLink: "That link doesn’t work any more.",
    failed: "That didn’t work. Try again in a moment.",
  },

  limits: {
    visitor_limit: "You’ve reached today’s limit for this demo. Try again tomorrow.",
    everyone_limit: "This demo has reached its limit for today. Try again tomorrow.",
    busy: "All lines are busy right now. Try again in a few minutes.",
  },

  today: {
    since: (days: number) => (days === 1 ? "It’s been a day." : `It’s been ${days} days.`),
    emergency: "They described an emergency on their last call, and were told to call 112.",
    low: "They seemed low on their last two calls.",
    asked: (time: string) => `They were busy last time. A better time, they said: “${time}”`,
    chatted: "They’ve talked to Jumbo since, but not to you.",
    never: "You haven’t noted a talk with them yet.",
    neverPractice:
      "This is a practice person. You play both sides, so nobody is really called.",
    practice: "This is a practice person. You play both sides.",
    finishSetup: "Finish setting up",
    caughtUp: "You’re all caught up",
    nextUp: (name: string, days: number) =>
      `Next is ${name}, ${days === 1 ? "tomorrow" : `in ${days} days`}.`,
    callAnyway: "Call someone anyway",
    call: (name: string) => `Call ${name}`,
    mayNeedHelp: (name: string) => `${name} may need help`,
    didYouTalk: (name: string) => `Did you talk to ${name}?`,
    callThem: "Call them on your phone, then come back here.",
    weTalked: "Yes, we talked",
    noAnswer: "Couldn’t reach them",
    callMyself: "I’ll call them myself",
    noteTheirYes: "Note their yes",
    addReal: "Add someone real",
    notToday: "Not today",
  },

  goodToday: {
    unknown: "The app doesn’t know what times suit them.",
    add: "Add their times",
    noneLeft: "None of the times that suit them are left today.",
    now: "Now suits them.",
    times: (times: string) => `Good today: ${times}.`,
    timesThere: (times: string) => `Good today: ${times} where they live.`,
    forYou: (day: string, times: string) => `For you: ${day}, ${times}.`,
  },

  /** Why someone can't be called. The keys come from the API. */
  whyNot: {
    stopped: "They asked for no more calls from this app, so you can’t call them here.",
    may_have_stopped: "They may have asked us to stop calling. Ask them yourself first.",
    no_consent: "You can call them from here once they’ve said yes to it.",
    outside_hours: "Calls from here are only between 9 AM and 8 PM where they live.",
    language_off:
      "Calls in their language are switched off for now. You can choose another one in their details.",
  },

  people: {
    title: "People",
    line: (who: string, talked: string) => `${who}. ${talked}.`,
    practice: "Practice",
    talked: (days: number) => (days === 1 ? "Talked yesterday" : `Talked ${days} days ago`),
    talkedToday: "Talked today",
    talkedUnknown: "No last talk noted",
    stopped: "Asked the app to stop calling",
    mayHaveStopped: "May have asked us to stop calling",
    youPlayThem: "You play this person yourself",
    notAsked: "Hasn’t said yes to calls yet",
  },

  /** By the way they are stored. Anything else is what the user typed, and stays as it is. */
  relations: {
    wife: "Wife",
    husband: "Husband",
    partner: "Partner",
    daughter: "Daughter",
    son: "Son",
    mother: "Mother",
    father: "Father",
    sister: "Sister",
    brother: "Brother",
    grandmother: "Grandmother",
    grandfather: "Grandfather",
    granddaughter: "Granddaughter",
    grandson: "Grandson",
    aunt: "Aunt",
    uncle: "Uncle",
    niece: "Niece",
    nephew: "Nephew",
    cousin: "Cousin",
    "mother-in-law": "Mother-in-law",
    "father-in-law": "Father-in-law",
    "sister-in-law": "Sister-in-law",
    "brother-in-law": "Brother-in-law",
    friend: "Friend",
  },

  /** The languages a call can be in. `lib/call-languages.ts` has the rest about them. */
  callLanguages: {
    hi: "Hindi",
    en: "English",
    bn: "Bengali",
    ta: "Tamil",
    te: "Telugu",
    kn: "Kannada",
    ml: "Malayalam",
    mr: "Marathi",
    gu: "Gujarati",
    pa: "Punjabi",
    od: "Odia",
  },
  callLanguage: {
    newName: (language: string) => `${language} (new)`,
    isNew: (language: string) =>
      `${language} is new. No fluent speaker has checked it yet.`,
    tryWhich: "Which language would you like to try?",
    answerAs: (person: string, language: string, yes: string) =>
      `Answer as ${person}, in ${language}. If it asks whether you’re free, say “[${yes}]”.`,
  },

  /** The ways a call can open. */
  styles: {
    warm: "Warm",
    neutral: "Neutral",
    happy: "Happy",
    expressive: "Expressive",
    sad: "Sad",
  },

  personForm: {
    name: "What do you call them?",
    nameHint: (like: string) =>
      `The AI says this too. It sounds best in the letters of the language of their calls, like [${like}].`,
    callLanguage: "Language of their calls",
    relation: "They are your…",
    choose: "Choose",
    someoneElse: "Someone else",
    whoAreThey: "Who are they to you?",
    whoAreTheyHint: "For example, neighbour or teacher.",
    age: "Their age",
    adult: "18 or over",
    minor: "Under 18",
    ages: {
      under_13: "Under 13",
      "13_17": "13 to 17",
      "18_39": "18 to 39",
      "40_59": "40 to 59",
      "60_74": "60 to 74",
      "75_plus": "75 or over",
    },
    ageHint: "Jumbo talks a little differently with each age.",
    minorNote:
      "Under 18, Jumbo doesn’t chat with them and no mood is noted. The app only connects the two of you.",
    asksAgain:
      "Calls work differently under 18, so their yes no longer counts. After you save this, ask them again.",
    howItTalks: "How the AI talks with them",
    slower: "Speak slower",
    slowerHint: "All through the call, including the opening in your voice.",
    longer: "Wait longer when they pause",
    longerHint: "For someone who takes their time. Replies come a little later.",
    lastTalked: "When did you last talk?",
    lastTalkedKeep: "Leave this empty to keep what’s there.",
    lastTalkedUnknown: "Leave this empty if you don’t remember.",
    howOften: "How often do you want to talk?",
    every: (days: number) => {
      if (days === 1) return "Every day";
      if (days === 3) return "Every three days";
      if (days === 7) return "Every week";
      if (days === 14) return "Every two weeks";
      return days === 30 ? "Every month" : `Every ${days} days`;
    },
    zone: "Their time zone",
    clockThere: (time: string) => `It’s ${time} there now.`,
    chooseZone: "Choose where they live",
    likely: "Likely",
    allZones: "All",
    india: (zone: string) => `India (${zone})`,
    indiaLikeYou: (zone: string) => `India, same as you (${zone})`,
    whereYouAre: (zone: string) => `Where you are (${zone})`,
    timesLater: "You can add the times that suit them later, on their page.",
    times: "When suits them?",
    timesNotSure: "Not sure yet? Leave this empty and add their times later.",
    opens: "How the call opens",
    otherVoiceUsed:
      "You haven’t recorded this one, so another of your voices is used. Record it in My voice.",
    aiVoiceUsed: "You haven’t recorded your voice, so an AI voice is used. Record yours in My voice.",
    moodRefused: "They asked us not to note their mood, so we don’t.",
    translate: "Translate our calls",
    translateHint:
      "Jumbo stays on the call and says what each of you said in the other’s language. It hears you both while it does, and keeps nothing. Either of you can send it away.",
    noteMood: "Note their mood after a chat with Jumbo",
    noteMoodHint: "It tells them first, and they can say no.",
  },

  person: {
    practice: (talked: string) => `Practice person, played by you. ${talked}.`,
    yours: (relation: string, talked: string) => `Your ${relation}. ${talked}.`,
    askFirst: "Ask them first",
    talkedToday: "We talked today",
    moodLately: "Mood lately",
    moodLatelyHint: "From what they said, oldest first.",
    stories: "Stories they told",
    chats: "Chats with Jumbo",
    samples: "The samples are made up, so you can see how this looks. Your own chats appear here too.",
    sample: "Sample",
    details: "Their details",
    edit: "Edit their details",
    didTheyStop: "Did they ask us to stop?",
    didTheyStopText: "When they rang, Jumbo heard something like “stop calling me”. Calls from the app are paused until you’ve asked them.",
    noMoreCalls: "They want no more calls",
    noMoreCallsWarning: (name: string) =>
      `The app will never call ${name} again, and you can’t undo this here.`,
    noMoreCallsYes: "Stop our calls for good",
    noLongerAgrees: "They no longer agree to calls",
    noLongerAgreesWarning: (name: string) =>
      `You can’t call ${name} from this app until they say yes again.`,
    takeBackYes: "Take back their yes",
    startOver: "Start over",
    startOverWarning: "This deletes every practice call, recap and memory. It can’t be undone.",
    remove: (name: string) => `Delete ${name}`,
    removeWarning: (name: string) =>
      `This deletes ${name} with every call, recap and memory. It can’t be undone.`,
    deleteEverything: "Delete everything",
  },

  askFirst: {
    /** What to tell them. A mood is noted only for adults. */
    adult:
      "Tell them you’ll sometimes send a link for a call. When they open it, an AI speaks first, maybe in a copy of your voice, and always says it’s an AI. It passes on what they share and how they seem, except what they ask it to keep. They can say “stop calling me” at any time.",
    minor:
      "They’re under 18, so ask a parent or guardian too. Tell them both that you’ll sometimes send a link for a call. When it’s opened, an AI speaks first, maybe in a copy of your voice, and always says it’s an AI. Then it connects you two. It doesn’t chat with them. If they’re busy, it asks for a better time and tells you. They can say “stop calling me” at any time.",
    message: "A message you can send them",
    copyMessage: "Copy the message",
    stillYes: (name: string) => `I asked ${name}, and they’re still happy to get these calls.`,
    saidYes: (name: string) => `I told ${name} this, and they said yes.`,
    bothSaidYes: (name: string) =>
      `I told ${name} and their parent or guardian this, and both said yes.`,
    save: "Save their yes",
    untilThen: "Until then, you can’t call them from here.",
  },

  /** The sentences to say aloud are in `components/voice-consent.tsx`, one in each language. */
  voiceConsent: {
    agree: "This is my own voice, and I agree to clone it. I won’t clone anyone else’s.",
    sayOne: "Now say one of these aloud:",
    record: "Record the sentence",
    save: "Save my consent",
    listening: "Listening…",
    keepTime: "We keep the time you agreed, not this recording.",
  },

  voice: {
    title: "My voice",
    about:
      "The app opens each call in a copy of your voice, and says it’s an AI. The copy says nothing else.",
    aboutCopy:
      "Your voice is copied by Sarvam. The copy is deleted with your space after three days, or sooner if you delete it here.",
    name: "Your name, as they know it",
    consentFirst: "First, your consent",
    ways: "Ways to open a call",
    waysHint: "Record the ones you want. You choose one for each person, or just before a call.",
    /** `style` is one of `styles`, in lower case. */
    openingIn: (style: string) => `The ${style} opening in your voice`,
    recordOne: (style: string) => `Record ${style}`,
    recordAgain: "Record it again",
    remove: "Delete this voice",
    removeWarning: "This deletes the voice here and at Sarvam. It can’t be undone.",
    removeFailed: "That voice couldn’t be deleted. Try again in a moment.",
    forgetMe: "Delete everything about me",
    forgetMeWarning:
      "This deletes your voices here and at Sarvam, and everyone you added with all their calls and memories. It can’t be undone.",
    forgetMeConfirm: "Delete everything",
    forgetMeFailed: "Not everything could be deleted. Try again in a moment.",
    /** Both of these pages are in English. */
    howItWorks: "How it works",
    privacy: "Privacy",
  },

  ring: {
    call: (name: string) => `Call ${name}`,
    callAnyway: (name: string) => `Call ${name} anyway?`,
    cannotCall: (name: string) => `Can’t call ${name} now`,
    practice: "This is a practice person. You play both sides of the call.",
    byLink:
      "Their phone won’t ring by itself. You get a link to send them, and they tap it to talk.",
    appOrLink:
      "If they have our app, their phone rings. If not, you get a link to send them.",

    // Why the app asks before calling outside the times that suit them.
    awayToday: "You noted today as a date to avoid.",
    notNow: (time: string) => `It’s ${time}, which isn’t one of the times that suit them.`,
    notNowThere: (time: string) =>
      `It’s ${time} where they live, which isn’t one of the times that suit them.`,
    nextGood: (day: string, times: string) => `The next good time is ${day}, ${times}.`,
    nextGoodForYou: (times: string) => `That’s ${times} for you.`,
    nextGoodDayForYou: (day: string, times: string) => `That’s ${day}, ${times} for you.`,
    timesUnknown: "You haven’t said what times suit them, so the app doesn’t know if now is good.",

    aiVoice: "It opens in an AI voice for now. [Record yours] to hear it open in your own.",
    howToOpen: "How should it open?",
    confirm: "Yes, make the link",
    makeLink: "Make a call link",
    makeNewLink: "Make a new call link",
    ring: "Ring them",
    ringAgain: "Ring again",
    callNow: "Call now",
    openTheirSide: "Open their side",
    openTheirSideFirst: "Open their side.",
    headphones:
      "Use headphones, or open the link on your phone, so the two sides don’t echo.",
    join: "Join",
    notNowButton: "Not now",
    leave: "Leave",
    backToSetup: "Back to setup",
    backToToday: "Back to Today",

    allowMicrophone: "Allow the microphone first, so you can join when they're free.",
    didntStart: "The call didn't start. Try again in a moment.",
    couldntJoin: "Couldn't join. They may have hung up.",
    didntGoThrough: "That didn't go through.",

    // Before they answer.
    phoneRinging: "Their phone is ringing",
    ifNoAnswer: "If they don’t pick up, send them this link.",
    waitingToOpen: (name: string) => `Waiting for ${name} to open the link`,
    keepOpen:
      "Keep this page open. Once they answer and say they’re free, you get 25 seconds to join.",
    nowSend: (name: string) => `Now send ${name} the link`,
    comeBack:
      "Then come back and keep this page open. Once they answer and say they’re free, you get 25 seconds to join.",
    waiting: (name: string) => `Waiting for ${name} to answer`,

    // During the call.
    answered: (name: string) => `${name} answered`,
    introducing: "The AI is introducing itself.",
    introducingInYours: "The AI is introducing itself in a copy of your voice.",
    introducingInAi: "The AI is introducing itself in an AI voice.",
    askingIfFree: "The AI is asking if they're free.",
    free: (name: string) => `${name} is free now. Join?`,
    freeTab: (name: string) => `${name} is free. Join?`,
    withJumbo: (name: string) => `Jumbo is keeping ${name} company`,
    stillJoin: "You can still join.",
    goodbye: (name: string) => `${name} is saying goodbye`,
    askingWhatToTell: "Jumbo is asking what it may tell you.",
    busy: (name: string) => `${name} is busy`,
    askingForTime: "The AI is asking for a better time.",
    talking: (name: string) => `You're talking to ${name}`,
    aiLeaving: "The AI is leaving.",
    aiLeft: "The AI has left the call.",
    translating: "Jumbo is translating. It hears you both and keeps nothing.",
    withoutJumbo: "Talk without Jumbo",
    emergencyTogether: "Jumbo told them to call 112 and left. You’re both still on the line.",

    // How it ended.
    emergency: (name: string) => `${name} may need help now`,
    emergencyText:
      "The AI told them to call 112 and ended the call. Call them right away.",
    stopped: (name: string) => `${name} asked us to stop calling`,
    stoppedText: "You can't call them from here again.",
    betterTime: (words: string) => `A better time: “${words}”`,
    missed: (name: string) => `${name} was free, but you didn’t join`,
    missedText: (name: string) =>
      `The AI said you’d talk another time. Jumbo doesn’t chat with anyone under 18, so call ${name} when you can.`,
    wrongPerson: (name: string) => `That wasn't ${name}`,
    wrongPersonText: "Check who has the link before you send another.",
    saidNothing: (name: string) => `${name} didn't say anything`,
    broke: "The call broke",
    brokeText: "The AI apologised and hung up.",
    youTalked: (name: string) => `You talked to ${name}`,
    talkedToJumbo: (name: string) => `${name} talked to Jumbo`,
    ended: "The call has ended",

    recapWriting: "Writing your recap…",
    recapFailed: "The recap couldn’t be written this time.",
    recapNone: (name: string) =>
      `${name} hung up before saying anything, so there’s no recap.`,
  },

  linkMessage: {
    read: "Read the message",
    send: "Send the link",
    sendWhatsApp: "Send on WhatsApp",
    hint: "The link works for an hour. They have nothing to install.",
  },

  /** An invitation to the app for the person's phone. They agree in the app, not here. */
  line: {
    title: "When they ring you",
    about:
      "If you can’t pick up, they reach Jumbo. Save their number, and their calls appear on this page.",
    chats: "They can then chat with Jumbo too, not only leave a message.",
    number: "Their phone number",
    kept:
      "We keep only the last four digits and a scrambled form of the number. Outside India, start with + and the country code.",
    ending: (digits: string) => `Number ending ${digits}`,
    change: "Change the number",
    forget: "Remove the number",
    wrong: "That doesn’t look like a phone number.",
    taken: "Someone else in your people has this number.",
    rang: "They rang you",
    others: "Calls from other numbers",
    urgent: "Someone may need help",
    emergency: "They described an emergency, and were told to call 112.",
    writing: "Writing down what they said…",
    failed: "They rang, but what they said couldn’t be written down.",
    nothing: "There’s nothing to pass on from this call.",
    hidden: "Hidden number",
    remove: "Delete this call",
  },
  /** Notifications. The last six show on a locked phone, below the person's name. */
  notify: {
    title: "Notifications",
    about: "Hear at once when someone rings you, or may need help. Only their name shows, never what they said.",
    turnOn: "Turn on notifications",
    turning: "Turning on… The first time can take a minute.",
    on: "Notifications are on in this browser.",
    test: "Send a test",
    sent: "Sent. It should appear in a moment.",
    turnOff: "Turn off",
    blocked: "Your browser blocks our notifications. Allow them in its settings for this site, then come back here.",
    iphone: "On an iPhone or iPad, tap Share, then “Add to Home Screen”. Open the app from there and turn them on here.",
    cant: "This browser can’t show notifications. On a phone, try Chrome.",
    later: "Not now",
    someone: "A number you haven’t saved",
    emergency: "They may need help. They were told to call 112.",
    rang: "They rang you, and Jumbo answered.",
    chatted: "They chatted with Jumbo. See how it went.",
    asked: "They were busy, and named a better time.",
    works: "Notifications work. This is how they look.",
  },

  phoneApp: {
    title: "Make their phone ring",
    about:
      "If they have our app, their phone rings when you call. They have to agree in the app first. Without the app, call links work as before.",
    make: "Make an app link",
    hint: "The link works once, within 24 hours. A new link replaces the last one.",
  },

  /** Times and days in words. The clock itself and the dates come from `lib/times.ts`. */
  times: {
    today: "today",
    tomorrow: "tomorrow",
    onDate: (date: string) => `on ${date}`,
    fromTo: (from: string, to: string) => `${from} to ${to}`,
    /** `shift` is -1 when that is the day before for the user, 1 for the day after, or 0. */
    forYou: (from: string, to: string, shift: number) =>
      `For you: ${from} to ${to}${shift < 0 ? ", the day before" : shift > 0 ? ", the day after" : ""}`,
    everyDay: "Every day",
    weekdays: "Monday to Friday",
    weekends: "Weekends",
    noDays: "Choose at least one day for each usual time.",
    noClock: "Fill in both times, or remove that one.",
    outsideHours: "Calls are only between 9 AM and 8 PM where they live.",
    wrongOrder: "Each time has to end after it starts.",
    noDate: "Choose a date, or remove that one.",
    noDates: "Fill in both dates, or remove them.",
    wrongDates: "The last date has to come after the first.",
  },

  theirTimes: {
    title: "When suits them",
    clockThere: (time: string) => `It’s ${time} where they live.`,
    save: "Save their times",
    empty: "You haven’t said yet, so the app doesn’t know. Ask them, then add their times.",
    usual: (days: string, times: string) => `${days}, ${times}`,
    once: (date: string, times: string) => `Just once: ${date}, ${times}`,
    awayOn: (date: string) => `Not on ${date}`,
    away: (from: string, to: string) => `Not from ${from} to ${to}`,
    theySaid: (words: string, date: string, times: string) =>
      `They were busy, and said: “${words}”. The app takes that as ${date}, ${times}.`,
    ourGuess: (date: string, times: string) =>
      `After their last chat with Jumbo, the app’s guess at a good time is ${date}, ${times}.`,
    addThis: "Add this time",
    add: "Add their times",
    change: "Change their times",
  },

  timesEditor: {
    ask: "Ask them: “Which days and times suit you for a call?” Use the time where they live, between 9 AM and 8 PM.",
    from: "From",
    to: "To",
    usual: "Usual times",
    usualNumber: (at: number) => `Usual time ${at}`,
    allDays: "All",
    remove: "Remove this time",
    addUsual: "Add a usual time",
    addAnotherUsual: "Add another usual time",
    once: "Just once",
    onceNumber: (at: number) => `One-off time ${at}`,
    date: "Date",
    addOnce: "Add a one-off time",
    away: "Dates to avoid",
    awayNumber: (at: number) => `Dates to avoid ${at}`,
    firstDay: "First day",
    lastDay: "Last day",
    removeDates: "Remove these dates",
    addDates: "Add dates to avoid",
  },

  moods: { bright: "Bright", okay: "Okay", low: "Low", not_sure: "Not sure" },
  recap: {
    empty: "They’d like to tell you about it themselves.",
    callToday: (name: string) =>
      `${name} seemed low on the last two calls. Try to call today.`,
    mood: "Mood, from their words",
    /** The reasons the app writes itself. The keys come from the API. */
    reasons: {
      theirs_to_tell: "They’d like to tell you themselves.",
      too_little: "They didn’t say enough to tell.",
      in_the_notes: "It comes through in what they shared.",
    },
    lately: (moods: string) => `Lately: ${moods}`,
    then: ", then ",
    message: "A message for you",
    shared: "What they shared",
    nextTime: "Next time",
    goodTime: "A good time to call",
    today: (time: string) => `Today at ${time}`,
    tomorrow: (time: string) => `Tomorrow at ${time}`,
    onDate: (date: string, time: string) => `${date} at ${time}`,
  },

  record: {
    allowMicrophone: "Allow the microphone, then try again.",
    failed: "That recording didn’t work. Try again.",
    didntSave: "That didn’t save. Try again in a moment.",
    stop: "Stop",
    yours: "What you just recorded",
    again: "Record again",
    stopsAfter: (seconds: number) => `It stops by itself after ${seconds} seconds.`,
    /** Why a recording can't be used. The keys come from the API. */
    unreadable: "That recording can’t be read. Please record it again.",
    length: "That recording is too short or too long. Please record it again.",
    no_consent: "We couldn’t hear the full sentence. Please say it again.",
    silent: "We couldn’t hear anything. Please try again.",
    refused: (reasons: string) => reasons,
  },

  recordStyle: {
    warm: "Talk softly and kindly, as if you’re asking someone you love about their day.",
    neutral: "Talk in your everyday voice, as if you’re telling someone your plans for the week.",
    happy: "Smile while you talk, as if you’re sharing good news.",
    expressive: "Tell a funny story with lots of feeling, the way you would at a family dinner.",
    sad: "Talk slowly and gently, as if you’re telling someone how much you miss them.",
    anything:
      "Say anything you like, in any language. Keep the same feeling throughout, in a quiet room.",
    start: "Start recording",
    save: "Make my voice",
    saving: "Making your voice…",
  },

  keepIt: "Keep it",

  settings: {
    appHint: "For your screens, and the notes after a call. Calls have their own language, for each person.",
    calls: "Languages of calls",
    callsHint: "What the AI speaks on their next call.",
    callsWith: (name: string) => `Calls with ${name}`,
    theirName: "Their name stays as you typed it. In other letters, the AI may say it oddly.",
    setupAgain: "Go through setup again",
  },

  /** Signing in, which is never needed. */
  keep: {
    title: "Keep your space",
    text: "Sign in with Google to keep your space after three days, and to open it on your other devices.",
    button: "Continue with Google",
    what: "Supabase, which runs the sign-in, keeps your Google name and email. The app doesn’t use them.",
    kept: "Your space is kept with your Google account. It isn’t deleted by itself.",
    signOut: "Sign out",
    failed: "Signing in didn’t work. Try again in a moment.",
  },

  setup: {
    step: (at: number, of: number) => `Step ${at} of ${of}`,
    later: "Finish later",
    skip: "Skip this step",
  },
  setupKept: {
    title: "What is kept",
    kept: "Kept",
    details: "Names and details you type",
    notes: "Short notes and a mood after Jumbo’s chats",
    voice: "A copy of your voice, if you record one",
    notKept: "Not kept by this app",
    recordings: "Recordings or transcripts of calls",
    secrets: "Anything they ask to keep private",
    visitor: "All of it is deleted after three days, unless you sign in. You can delete it sooner in My voice.",
    owner: "You can delete all of it at any time in My voice.",
    who: "You should be 18 or over to use this. Sarvam’s AI models listen, talk and write the notes. LiveKit carries the sound.",
    privacy: "More about privacy",
  },
  setupName: {
    title: "What do they call you?",
    label: "Your name, as your family says it",
    hint: (like: string) =>
      `The call says it aloud. It sounds best in the letters of the call’s language, like [${like}].`,
    madeUp: "A made-up name is fine.",
    player: "How a call opens",
    hear: "Hear how it sounds",
    soundFailed: "The sound couldn’t be made just now. You can carry on without it.",
    failed: "That didn’t work. Try again.",
  },
  setupSound: {
    title: "Check your sound",
    text: "Say a few words, then play them back. If you hear yourself, your microphone and speaker both work.",
    start: "Try the microphone",
    works: "I can hear myself",
    hint: "This stays in your browser. If the microphone is blocked, allow it from the icon next to the web address. If you hear nothing, turn the volume up or try another microphone.",
  },
  setupVoice: {
    ready: "Your voice is ready",
    readyText:
      "Calls now open in it, and it says nothing else. You can add happier or quieter versions in My voice, or delete it there.",
    player: "The opening in your voice",
    title: "Open calls in your own voice",
    thanks: "Thank you. Now one recording, for a warm opening.",
    text: "Record about 14 seconds, and the app can open calls in a copy of your voice. If you skip this, calls open in an AI voice.",
    visitorCopy:
      "Sarvam makes and keeps the copy. It’s deleted with your space after three days, or when you delete it.",
    ownerCopy: "Sarvam makes and keeps the copy. Delete it any time in My voice.",
  },
  setupPeople: {
    title: "Who do you want to talk to more?",
    askFirst: (name: string) => `Ask ${name} first`,
    askLater: "I’ll ask them later",
    standing: (relation: string, asked: string) => `${relation} · ${asked}`,
    saidYes: "Said yes",
    notAsked: "Not asked yet",
    start: "Add one person to start with. You can’t call them from here until they’ve agreed.",
    lookingAround: "Just looking around? Skip this. You already have a practice person to try calls with.",
    lookingAroundNamed: (name: string) =>
      `Just looking around? Skip this. You already have a practice person, ${name}, to try calls with.`,
    addElse: "Add someone else",
  },
  setupPractice: {
    title: "Try a call",
    text: (name: string) =>
      `${name} is a practice person, and you play both sides. Nobody is really called.`,
    ringThem: "Ring them, then open their side.",
    joinOrNot:
      "Back on your side, press Join to talk, or Not now to let Jumbo chat with them.",
    headphones:
      "Use headphones, or open their side on your phone, so the two sides don’t echo. Choose Not now to see a recap.",
    start: "Start the practice call",
  },
  setupReady: {
    title: "You’re ready",
    text: "Each day, Today suggests one person to call, and what to ask them.",
    people: "[People] has their details, their yes, and past chats.",
    voice: "[My voice] has your name and recordings. You can also delete everything there.",
    see: (name: string) => `See ${name}’s chats and recaps`,
    go: "Go to Today",
  },
  how: {
    part: (at: number, of: number) => `${at} of ${of}`,
    link: "You send them a call link",
    linkText:
      "Their phone doesn’t ring by itself. They tap your link, with nothing to install. An AI speaks first, in a copy of your voice if you record one, and always says it’s an AI.",
    talk: "If you’re both free, you talk",
    talkText: "You get 25 seconds to join. Once you do, the AI leaves the call.",
    jumbo: "If you’re busy, Jumbo keeps them company",
    jumboText:
      "It’s an AI with its own voice. Afterwards you get a recap: how they seem, what they shared, and what to ask when you call.",
  },

  calendar: {
    earlier: "Earlier days",
    later: "Later days",
    whole: "The whole month",
    call: "Call",
    suggestions: "Suggestions for you",
    empty: "Nothing on this day.",
    talked: "You talked",
    say: "Say who to call, and when",
    example: "For example: “Call Mammi on Sunday at 6 in the evening, and ask about her knee.”",
    type: "Fill it in yourself",
    writing: "Writing it down…",
    notKept: "Your recording isn’t kept.",
    said: (words: string) => `You said: “${words}”`,
    check: "Check this, then save it. Nothing is saved yet.",
    chooseWho: "We couldn’t tell who you meant. Choose someone.",
    chooseDay: "Choose a day.",
    who: "Who to call",
    day: "Day",
    time: "Time",
    anyTime: "You can leave the time empty.",
    repeat: "Repeat",
    once: "Just once",
    weekly: "Every week",
    note: "A note to yourself",
    remind: "Remind me",
    change: "Change",
    remove: "Remove this reminder",
    toPhone: "Add to your phone’s calendar",
    never: "A reminder only shows here. It never calls anyone by itself.",
    outside:
      "The app can’t call them at this time, because it isn’t between 9 AM and 8 PM where they live. You can still call them yourself.",
    asked: "They asked for a call then",
    suggested: "A good day to talk",
  },

  ourTime: {
    ask: "Same time next week?",
    nearest: "This is the nearest time that usually suits them.",
    yes: "Yes, every week",
    other: "Choose another time",
    unusual: "This time doesn’t usually suit them. You can still save it.",
    saved: "Saved. You’ll see it in your calendar every week.",
  },

  thread: {
    title: "Your thread",
    you: "You",
    each: "A bead for each day you two talked. Chats with Jumbo don’t add one.",
    empty: "The first bead comes when you two talk.",
    example: "This is an example. With real people, beads come only from your own talks.",
  },
  question: {
    ask: "Something to ask them",
    guess: "Your guess",
    another: "Another question",
    skip: "Not this time",
    onlyYou: "Only you see the question and your guess.",
    guessed: (guess: string) => `You guessed: ${guess}`,
    got: "I got it",
    surprised: "They surprised me",
    said: "What did they say?",
    keep: "Keep it on today’s bead",
    family: {
      play: "What did you play most as a child?",
      song: "Which song do you still know by heart?",
      lunch: "What was the best thing in your school lunchbox?",
      festival: "Which festival did you love most as a child?",
      nickname: "What nickname did you have as a child?",
      film: "Which film could you watch again and again?",
      mischief: "What mischief did you get up to at school?",
      smell: "Which smell takes you back to your childhood?",
    },
    friends: {
      first: "What did you first think of me?",
      stuck: "Which song is stuck in your head these days?",
      eaten: "What’s the best thing you’ve eaten lately?",
      again: "Which day with me would you live again?",
      ten: "What did you want to be when you were ten?",
      badAt: "What are you surprisingly bad at?",
      quote: "Which film can you quote from start to finish?",
      tomorrow: "Where would you go tomorrow if you could?",
    },
  },

  month: {
    title: "This month",
    with: (name: string) => `This month with ${name}`,
    empty:
      "Keep at least two things about someone, and they show up here. What they told Jumbo counts too.",
    talked: (days: string) => `You talked on ${days}`,
    yours: "You kept this",
    chosen: "An open AI model, running at Sarvam, chose these lines.",
  },

  moment: {
    title: "Something to remember",
    ask: (name: string) => `Is there one thing from talking with ${name} that you want to keep?`,
    say: "Say it",
    type: "Type it",
    yours: "In your words",
    rough: "This is exactly what we heard, with nothing corrected. Change it if you like.",
    where: "Only you can see this. Jumbo won’t use it unless you allow that later, on their page.",
    jumbo: "Jumbo may bring this up",
    jumboHint: "Jumbo may then say it aloud to them on a call. Leave it off for anything private or a surprise.",
    jumboNote: "What Jumbo will know",
    jumboCheck: "Jumbo gets only this, not the letter. Correct it if you like.",
    told: (date: string) =>
      `Jumbo brought this up on ${date}, and won’t repeat it. To allow it again, turn this off and on.`,
    kept: "Kept. It’s in the calendar, under “This month”.",
    remove: "Remove",
  },
  letter: {
    title: "Letter from home",
    whose: "Who is it from?",
    add: "Photograph a letter or a recipe",
    papers: "Please don’t use this for medical, bank or identity papers.",
    goes:
      "The photo goes to Sarvam to be read, and Sarvam may keep it with no end date. This app doesn’t keep it.",
    take: "Take a photo",
    choose: "Choose from your photos",
    reading: "Reading the page…",
    text: "What it says",
    check: "Compare it with the photo and correct it. Nothing is saved yet.",
    from: "From a photo",
    photo: "We couldn’t open that photo. Please try another one.",
    empty: "We couldn’t find any writing in that photo. Try again in better light.",
    paper: "This looks like a medical, bank or identity paper, so the app won’t keep it.",
    failed: "That didn’t work. Please try again.",
  },

  /** What an alert opens: someone may need help. 112 first, and never that help is coming. */
  help: {
    telling: "Jumbo is telling them to call 112. You can join in a moment.",
    open: "They were told to call 112. They’re still on the line, and you can talk to them now.",
    join: "Talk to them now",
    gone: "They were told to call 112. They’re no longer on the line. Ring them now from your own phone.",
    phone: "They rang from an ordinary phone, and were told to call 112. Ring them back now from your own contacts.",
    stranger: "They rang from a number you haven’t saved, and were told to call 112. Find it in your phone’s recent calls, and ring it now.",
    hidden: "They rang from a hidden number, and were told to call 112. If you know who it may be, ring them now.",
    ending: (digits: string) => `The number ends in ${digits}.`,
    busy: "If the line is busy, they may be talking to 112. Try again in a moment.",
    noAnswer: "If nobody answers, call 112 yourself and say where they are.",
    call112: "Call 112",
    expired: "This alert isn’t here any more. If you’re worried, ring them now.",
    limits: "This is not an emergency service. An alert can come late, or not at all.",
  },
  /** Only the owner sees these. */
  numbers: {
    title: "How it’s going",
    about:
      "Only you see this page. It has counts, and nothing about anyone. Spaces that were deleted are no longer counted.",
    open: "How calls ended, and what went wrong.",
    days: (days: number) => `The last ${days} days`,
    talked: (talked: number, answered: number) =>
      `In ${talked} of ${answered} calls, the two people really talked.`,
    answered: "Only calls that somebody answered are counted.",
    none: "Nobody answered a call in these days.",
    ended: "How the calls ended",
    practice: "Practice calls",
    rang: (calls: number) => `Calls that Jumbo answered on the phone number: ${calls}`,
    outcomes: {
      connected: "The two talked",
      companion: "A chat with Jumbo",
      busy: "They were busy",
      missed: "They were free, but the two didn’t talk",
      wrong_person: "Someone else answered",
      stopped: "They asked for calls to stop",
      emergency: "They may have needed help",
      no_answer: "They answered, but said nothing",
      failed: "The call broke",
      hung_up: "They hung up before talking",
      unanswered: "Nobody answered",
      other: "Some other way",
    },
    broke: "What went wrong",
    nothingBroke: "Nothing that the app noticed.",
    faults: {
      call: "Calls that didn’t work",
      recap: "Recaps that couldn’t be written",
      notification: "Notifications that didn’t arrive",
      save: "Things that couldn’t be saved",
    },
    broken: "Something in the app isn’t working. Open it to see what.",
  },
  /** People with an account of their own, who ring each other. */
  account: {
    hours: "When your phone may ring",
    hoursAbout:
      "Only people you are connected with can ring you here. At other times your phone stays silent, and Jumbo takes a message. 9 AM to 8 PM is only a suggestion.",
    nextDay: "Goes on into the next day",
    noCalls: "No calls",
    sameAll: "Use the first day’s hours for every day",
    saved: "Saved.",
    helpRings: "Ring me at any hour if someone may need help",
    helpHint: "This isn’t a rescue service. They are told to call 112 first.",
    together: "Call each other",
    togetherAbout: (name: string) =>
      `If ${name} has an account too, your phones can ring each other, with no AI in the call. Neither of you sees what the other keeps here.`,
    invite: "Make an invitation",
    inviteHint: "Send it only to them. It works once, within 7 days. A new one replaces the last.",
    theySee: (name: string) => `They will see your name as ${name}.`,
    adult: "I am 18 or older",
    connected: (name: string) => `You and ${name} can call each other.`,
    apart: (name: string) =>
      `You and ${name} are no longer connected. To call each other again, send a new invitation.`,
    end: "End the connection",
    endWarning: (name: string) =>
      `After this, you and ${name} can’t call each other here. Only a new invitation can change that.`,
    endYes: "End it for both of us",
    linkInstead: "Send a link instead",
    wants: (name: string) => `${name} wants to connect with you`,
    means:
      "You can then call each other, with no AI in the call. Either of you can end this at any time.",
    gone: "This invitation doesn’t work any more. Ask for a new one.",
    own: "This is your own invitation. Send it to the person you want to connect with.",
    already: "The two of you are already connected.",
    signIn: "Sign in first. Your account is how they reach you.",
    listed: "Are they on your list already?",
    addNew: "No, add them",
    agree: "I agree",
    contacts: "Choose from your contacts",
    tick: "Who do you want to add?",
    tickAbout:
      "Nobody is saved until you tick them and press Add. Only the name is kept, not the number. Adding someone isn’t their yes to calls: ask them first.",
    calling: (name: string) => `Calling ${name}…`,
    noAi: "No AI is in this call, and nothing is recorded.",
    noAnswer: (name: string) => `${name} isn’t answering`,
    silent: (name: string) => `${name}’s phone is silent at this hour`,
    offer:
      "Jumbo, an AI, can take a message or chat with you. What you say is passed on only to them.",
    toJumbo: "Talk to Jumbo",
    jumboHere: "You are talking to Jumbo, an AI",
    jumboTells: (name: string) => `Jumbo will tell ${name} what you wanted passed on.`,
    rings: (name: string) => `${name} is calling you`,
    callsYou: "They are calling you now. Tap to answer.",
    answer: "Answer",
    missed: (name: string) => `You missed a call from ${name}`,
    callBack: "Call back",
  },
};
