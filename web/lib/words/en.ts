import type { Language } from ".";

/** Every word on the screens, in English. `bn.ts` has the same keys, or the type check fails. */
export const en = {
  language: "en" as Language,
  locale: "en-IN",

  loading: "Loading…",
  next: "Next",
  back: "Back",
  cancel: "Cancel",
  tryAgain: "Try again",
  didntSave: "That didn’t save. Try again.",
  practiceCall: "Start a practice call",
  sendLink: "Send them a call link",
  addSomeone: "Add someone",
  /** Between choices, as in "9 AM to 10 AM, or 2 PM to 3 PM". */
  or: ", or ",
  /** Shown above text a model wrote in English. Empty when that needs no saying. */
  writtenInEnglish: "",

  choice: {
    label: "Language of the app",
    /** Empty in English, which needs no warning. */
    isNew: "",
  },
  nav: { today: "Today", people: "People", voice: "My voice" },
  loadFailed: "This page couldn’t load. Try again in a moment.",

  welcome: {
    title: "You need a space to see this",
    text: (app: string) =>
      `${app} keeps each visitor’s people and recaps in a private space. Opening one takes a moment, and there’s no login.`,
    whatIs: (app: string) => `What is ${app}?`,
    kept: "Your space is kept in this browser with a cookie, and deleted after three days. Please don’t use real names or private matters.",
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
    chatted: "They’ve talked to Meera since, but not to you.",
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
    no_consent: "You can call them from here once they’ve said yes to it.",
    outside_hours: "Calls from here are only between 9 AM and 8 PM where they live.",
    language_off: "Calls in their language are switched off for now.",
  },

  people: {
    title: "People",
    line: (who: string, talked: string) => `${who}. ${talked}.`,
    practice: "Practice",
    talked: (days: number) => (days === 1 ? "Talked yesterday" : `Talked ${days} days ago`),
    talkedToday: "Talked today",
    talkedUnknown: "No last talk noted",
    stopped: "Asked the app to stop calling",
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
      `After their last chat with Meera, the app’s guess at a good time is ${date}, ${times}.`,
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

  setup: {
    step: (at: number, of: number) => `Step ${at} of ${of}`,
    later: "Finish later",
    skip: "Skip this step",
  },
  how: {
    part: (at: number, of: number) => `${at} of ${of}`,
    link: "You send them a call link",
    linkText:
      "Their phone doesn’t ring by itself. They tap your link, with nothing to install. An AI speaks first, in a copy of your voice if you record one, and always says it’s an AI.",
    talk: "If you’re both free, you talk",
    talkText: "You get 25 seconds to join. Once you do, the AI leaves the call.",
    meera: "If you’re busy, Meera keeps them company",
    meeraText:
      "She’s an AI with her own voice. Afterwards you get a recap: how they seem, what they shared, and what to ask when you call.",
  },
};
