"""Films the app for the "How it works" video: a real setup and two real practice calls.

It needs the API, the worker and the web app, on a local database. The people are made up and
their voices are Sarvam's stock voices. Nothing here clones or uses anyone's voice.

    uv run --project backend --with playwright scripts/video/record.py <folder> [setup] [call]
"""

import argparse
import asyncio
import base64
import json
import time
from pathlib import Path

from playwright.async_api import Page, async_playwright

from elefonto.core.language import Language, code
from elefonto.sarvam import voice

SITE = "http://localhost:3000"
PHONE = {"width": 390, "height": 760}
MOTHER, SON = "suman_hi_companion", "rahul_hi_conversational"
SAID = {
    "yes": (MOTHER, "हाँ हाँ, बोलो।"),
    "hello": (SON, "हैलो मम्मी! कैसी हो आप?"),
    "happy": (MOTHER, "अरे बेटा! कितने दिन बाद फ़ोन किया! मैं एकदम ठीक हूँ।"),
    "son": (SON, "आपकी बहुत याद आ रही थी।"),
    # Nothing that is in the practice person's sample notes, or the AI asks about both at once.
    "temple": (MOTHER, "आज सुबह मंदिर गई थी, और फिर मैंने गाजर का हलवा बनाया।"),
    "bye": (MOTHER, "अच्छा, अब मैं रखती हूँ। नमस्ते।"),
    "share": (MOTHER, "हाँ हाँ, बता देना।"),
}

# A microphone that says what we tell it to, and a recorder for all that this page hears and says.
SOUND = """
(() => {
  const start = () => {
    if (window.__sound) return window.__sound;
    const context = new AudioContext({ sampleRate: 48000 });
    const mic = context.createMediaStreamDestination();
    const all = context.createMediaStreamDestination();
    const recorder = new MediaRecorder(all.stream, { audioBitsPerSecond: 160000 });
    const chunks = [];
    recorder.ondataavailable = (event) => chunks.push(event.data);
    window.__sound = { context, mic, all, recorder, chunks, began: 0 };
    recorder.onstart = () => (window.__sound.began = Date.now());
    recorder.start(500);
    const heard = new Set();
    setInterval(() => {
      for (const element of document.querySelectorAll("audio")) {
        const track = element.srcObject?.getAudioTracks?.()[0];
        if (!track || heard.has(track.id)) continue;
        heard.add(track.id);
        context.createMediaStreamSource(new MediaStream([track])).connect(all);
      }
    }, 20);
    return window.__sound;
  };
  navigator.mediaDevices.getUserMedia = async () => start().mic.stream.clone();
  window.__say = async (data) => {
    const { context, mic, all } = start();
    const bytes = Uint8Array.from(atob(data), (letter) => letter.charCodeAt(0));
    const source = context.createBufferSource();
    source.buffer = await context.decodeAudioData(bytes.buffer);
    source.connect(mic);
    source.connect(all);
    const began = Date.now();
    source.start();
    await new Promise((done) => (source.onended = done));
    return [began, Date.now()];
  };
  window.__heard = async () => {
    const { recorder, chunks, began } = window.__sound;
    await new Promise((done) => {
      recorder.onstop = done;
      recorder.stop();
    });
    const bytes = new Uint8Array(await new Blob(chunks).arrayBuffer());
    let text = "";
    for (let at = 0; at < bytes.length; at += 32768)
      text += String.fromCharCode(...bytes.subarray(at, at + 32768));
    return [began, btoa(text)];
  };
})();
"""


class Phone:
    """One browser window, filmed."""

    def __init__(self, page: Page, folder: Path, name: str) -> None:
        self.page, self.name = page, name
        self.folder = folder / name
        self.folder.mkdir(parents=True, exist_ok=True)
        self.frames: list[float] = []
        self.events: list[tuple[float, str]] = []

    async def film(self) -> None:
        self.film_session = await self.page.context.new_cdp_session(self.page)
        self.film_session.on("Page.screencastFrame", self._frame)
        await self.film_session.send("Page.startScreencast", {"format": "jpeg", "quality": 92})

    def _frame(self, event) -> None:
        when = event["metadata"]["timestamp"]
        path = self.folder / f"{len(self.frames):05}.jpg"
        self.frames.append(when)
        path.write_bytes(base64.b64decode(event["data"]))
        asyncio.ensure_future(
            self.film_session.send("Page.screencastFrameAck", {"sessionId": event["sessionId"]})
        )

    def mark(self, what: str) -> None:
        self.events.append((time.time(), what))
        print(f"  {self.name}: {what}", flush=True)

    async def press(self, name: str, pause: float = 0.5) -> None:
        button = self.page.get_by_role("button", name=name, exact=True).locator("visible=true")
        await button.first.wait_for(timeout=30_000)
        await asyncio.sleep(pause)
        await button.first.scroll_into_view_if_needed()
        box = await button.first.bounding_box()
        self.events.append(
            (
                time.time(),
                f"tap {box['x'] + box['width'] / 2:.0f} {box['y'] + box['height'] / 2:.0f}",
            )
        )
        await button.first.click()

    async def title(self, words: str, seconds: float = 40) -> None:
        await (
            self.page.get_by_role("heading", name=words)
            .locator("visible=true")
            .first.wait_for(timeout=seconds * 1000)
        )
        self.mark(words)

    async def say(self, clips: dict[str, str], what: str) -> None:
        began, ended = await self.page.evaluate("(data) => window.__say(data)", clips[what])
        self.events += [(began / 1000, f"say {what}"), (ended / 1000, f"said {what}")]

    async def keep(self, sound: bool) -> None:
        await self.film_session.send("Page.stopScreencast")
        notes = {"frames": self.frames, "events": self.events}
        if sound:
            began, data = await self.page.evaluate("() => window.__heard()")
            (self.folder / "sound.webm").write_bytes(base64.b64decode(data))
            notes["sound"] = began / 1000
        (self.folder / "notes.json").write_text(json.dumps(notes, ensure_ascii=False))
        print(f"  {self.name}: {len(self.frames)} frames", flush=True)


async def speech() -> dict[str, str]:
    client = voice.client()
    clips = {}
    for name, (speaker, text) in SAID.items():
        path = voice.bulbul_path(speaker, Language.HINDI, text)
        if not path.exists():
            made = await client.text_to_speech.convert(
                text=text,
                language_code=code(Language.HINDI),
                model=voice.COMPANION_MODEL,
                speaker=speaker,
            )
            voice._save(path, made.audios[0])
        clips[name] = base64.b64encode(path.read_bytes()).decode()
    return clips


async def window(browser, folder: Path, name: str, **options) -> Phone:
    # Chrome films at the sharpness of the real screen, and ignores one that Playwright sets.
    context = await browser.new_context(no_viewport=True, **options)
    await context.add_init_script(SOUND)
    page = await context.new_page()
    size = await context.new_cdp_session(page)
    await size.send(
        "Emulation.setDeviceMetricsOverride", {**PHONE, "deviceScaleFactor": 0, "mobile": False}
    )
    return Phone(page, folder, name)


async def space(phone: Phone) -> None:
    await phone.page.goto(SITE)
    response = await phone.page.request.post(f"{SITE}/api/visit")
    assert response.ok, await response.text()


async def setup(browser, folder: Path) -> None:
    phone = await window(browser, folder, "setup")
    page = phone.page
    await space(phone)
    await page.goto(f"{SITE}/setup")
    await phone.title("You send them a call link")
    await phone.film()
    for _ in range(3):
        await phone.press("Next", 0.9)
    await phone.title("What is kept")
    await phone.press("Next", 1)
    await phone.title("What do they call you?")
    name = page.locator("#name:visible")
    await name.fill("")
    await name.press_sequentially("रोहन", delay=160)
    await phone.press("Next", 0.7)
    await phone.title("Check your sound")
    await phone.press("Skip this step", 0.9)
    await phone.title("When your phone may ring")
    await phone.press("Skip this step", 0.9)
    await phone.title("Open calls in your own voice")
    await phone.press("Skip this step", 1.6)
    await phone.title("Who do you want to talk to more?")
    await phone.press("Add someone", 0.7)
    await phone.title("Add someone")
    form = page.locator("form:visible")
    await form.locator("[name=name]").press_sequentially("नानी", delay=140)
    choices = form.locator("select")
    for at, choice in enumerate(["hi", "grandmother", "75_plus", "Asia/Kolkata"]):
        await asyncio.sleep(0.45)
        await choices.nth(at).evaluate("(one) => one.scrollIntoView({ block: 'center' })")
        await choices.nth(at).select_option(choice)
    await phone.press("Add them", 0.6)
    await phone.title("Ask नानी first")
    await asyncio.sleep(1)
    await page.locator("input[type=checkbox]:visible").check()
    await phone.press("Save their yes", 0.6)
    await page.get_by_text("Said yes").locator("visible=true").wait_for()
    phone.mark("said yes")
    await phone.press("Next", 1)
    await phone.title("Try a call")
    await asyncio.sleep(1.5)
    await phone.keep(sound=False)


async def call(browser, folder: Path, clips: dict[str, str], *, joins: bool) -> None:
    kind = "join" if joins else "busy"
    me = await window(browser, folder, f"{kind}-me")
    await space(me)
    request = me.page.request
    await request.patch(f"{SITE}/api/me", data={"name": "रोहन"})
    await request.put(f"{SITE}/api/me/setup", data={"step": "done", "paused": False})
    person = (await (await request.get(f"{SITE}/api/people")).json())[0]
    made = await request.patch(f"{SITE}/api/people/{person['id']}", data={"language": "hi"})
    assert made.ok, await made.text()
    await me.page.goto(f"{SITE}/ring")
    await me.page.get_by_role("button", name="Ring them").wait_for()
    await me.film()
    await asyncio.sleep(0.8)
    await me.press("Ring them")
    link = me.page.locator("a[href*='/call?in=']")
    await link.wait_for()
    them = await window(browser, folder, f"{kind}-them")
    await them.page.goto(await link.evaluate("(one) => one.href"))
    await them.film()
    await asyncio.sleep(1)
    await them.press("बात करें")
    them.mark("answered")
    await me.title("answered")
    await quiet(them, 1.5)
    await them.say(clips, "yes")
    await me.page.get_by_role("button", name="Join", exact=True).wait_for(timeout=20_000)
    me.mark("asked")
    if joins:
        await asyncio.sleep(3)
        await me.press("Join")
        await me.page.get_by_text("The AI has left").wait_for(timeout=30_000)
        me.mark("alone")
        await asyncio.sleep(0.4)
        await me.say(clips, "hello")
        await them.say(clips, "happy")
        await me.say(clips, "son")
        await asyncio.sleep(1.5)
    else:
        await asyncio.sleep(2)
        await me.press("Not now")
        await quiet(them, 1.2)
        await them.say(clips, "temple")
        await quiet(them, 1.2)
        await them.say(clips, "bye")
        await quiet(them, 1.2)
        await them.say(clips, "share")
        await me.page.get_by_text("Mood").first.wait_for(timeout=60_000)
        me.mark("recap")
        await asyncio.sleep(2)
        await me.page.screenshot(path=folder / "recap.png", full_page=True)
        # Down to the last line of the recap, if the phone is too small for it.
        await me.page.evaluate(
            """() => [...document.querySelectorAll("main section")]
              .filter((one) => one.offsetParent)
              .at(-1)
              ?.scrollIntoView({ behavior: "smooth", block: "nearest" })"""
        )
        await asyncio.sleep(1.5)
    await asyncio.gather(me.keep(sound=False), them.keep(sound=True))


async def quiet(phone: Phone, seconds: float = 0.7) -> None:
    """Wait until the AI has spoken and then said nothing for a while."""
    await phone.page.evaluate(
        """async (gap) => {
          const { context, all } = window.__sound;
          const meter = context.createAnalyser();
          meter.fftSize = 2048;
          context.createMediaStreamSource(all.stream).connect(meter);
          const wave = new Float32Array(meter.fftSize);
          let spoke = false, last = performance.now();
          while (!spoke || performance.now() - last < gap) {
            meter.getFloatTimeDomainData(wave);
            if (Math.hypot(...wave) / Math.sqrt(wave.length) > 0.008) {
              spoke = true;
              last = performance.now();
            }
            await new Promise((done) => setTimeout(done, 30));
          }
        }""",
        seconds * 1000,
    )


async def main(folder: Path, parts: list[str]) -> None:
    clips = await speech()
    async with async_playwright() as play:
        browser = await play.chromium.launch(
            channel="chrome",
            args=[
                "--autoplay-policy=no-user-gesture-required",
                "--force-device-scale-factor=2",
                "--hide-scrollbars",
            ],
        )
        work = []
        if "setup" in parts:
            work.append(setup(browser, folder))
        if "join" in parts:
            work.append(call(browser, folder, clips, joins=True))
        if "busy" in parts:
            work.append(call(browser, folder, clips, joins=False))
        for result in await asyncio.gather(*work, return_exceptions=True):
            if result:
                print("FAILED", str(result)[:900])
        await browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Film the app")
    parser.add_argument("folder", type=Path)
    parser.add_argument("parts", nargs="*", default=["setup", "join", "busy"])
    args = parser.parse_args()
    asyncio.run(main(args.folder, args.parts))
