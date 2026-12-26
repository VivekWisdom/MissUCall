/** Draws the video at one moment. The page is the landing page, for its fonts, styles, string and week. */
(() => {
  const held = document.querySelector(".held").cloneNode(true);
  [...held.children].slice(2).forEach((one) => one.remove()); // what stands in it: only the string and he stay
  held.className = "held relative w-full overflow-clip";
  held.querySelectorAll("svg").forEach((one) => one.classList.remove("text-foreground"));
  const week = [...document.querySelectorAll("li:has(> [class*=size-10])")].map((day) => ({
    day: day.querySelector("b").textContent,
    thought: day.querySelector("b + span").textContent,
  }));
  document.head.insertAdjacentHTML(
    "beforeend",
    `<style>
      *, *::before, *::after { animation: none !important; transition: none !important; }
      html, body { margin: 0; width: 1920px; height: 1080px; overflow: hidden; }
      #stage { position: relative; width: 1920px; height: 1080px; overflow: hidden; background: #fdf8f1; }
      .scene { position: absolute; inset: 0; display: none; }
      .big { font-family: var(--font-baloo), var(--font-mukta); font-weight: 600; line-height: 1.05; }
      .phone { position: absolute; top: 80px; width: 448px; height: 874px; border: 14px solid #2b211b;
        border-radius: 64px; overflow: hidden; background: #fdf8f1; box-sizing: content-box;
        box-shadow: 0 30px 70px rgb(43 33 27 / 0.22); }
      .phone img { width: 100%; height: 100%; display: block; }
      .tap { position: absolute; width: 90px; height: 90px; margin: -45px; border-radius: 50%;
        background: #f4b23c; border: 5px solid #fff; }
      .who { position: absolute; top: 988px; width: 476px; text-align: center; font-size: 40px; color: #6b5c51; font-weight: 600; }
      .words { position: absolute; left: 600px; width: 720px; text-align: center; }
      .step { display: flex; align-items: center; gap: 32px; font-size: 62px; }
      .bead { width: 68px; height: 68px; border-radius: 50%; border: 6px solid #2b211b; display: flex;
        align-items: center; justify-content: center; font-size: 44px; box-sizing: border-box; }
      .day { position: absolute; width: 92px; height: 92px; margin: -46px; border-radius: 50%; border: 9px solid #2b211b;
        box-sizing: border-box; }
      .dayname { position: absolute; width: 200px; margin-left: -100px; text-align: center; font-size: 54px;
        font-weight: 600; color: #6b5c51; }
      .chip { position: absolute; background: #fff; border: 5px solid #2b211b; padding: 6px 26px; font-size: 40px;
        font-weight: 600; transform: translate(-50%, -50%) rotate(-5deg); color: #2b211b; }
    </style>`,
  );
  // The seven days hang on a string, as on the page.
  const spot = (at) => [210 + 250 * at, 270 + 4 * 150 * (at / 6) * (1 - at / 6)];
  const phone = (id, left) => `<div class="phone" id="${id}" style="left:${left}px"><img><span class="tap"></span></div>`;
  document.body.innerHTML = `<div id="stage">
    <div class="scene on-green" id="hello">
      <img src="/film/brand/wordmark-on-green.svg" style="position:absolute;left:360px;top:235px;width:1200px">
      <p class="big" style="position:absolute;inset:665px 0 auto;text-align:center;font-size:104px"></p>
      <p class="small" style="position:absolute;inset:900px 0 auto;text-align:center;font-size:38px;opacity:.85"></p>
    </div>
    <div class="scene" id="week">
      <svg viewBox="0 0 1920 1080" style="position:absolute;inset:0"></svg>
      ${week
        .map(({ day }, at) => {
          const [x, y] = spot(at);
          return `<span class="day" style="left:${x}px;top:${y}px"></span><p class="dayname" style="left:${x}px;top:${y + 70}px">${day}</p>`;
        })
        .join("")}
      <p class="big" style="position:absolute;inset:735px 60px auto;text-align:center;font-size:124px"></p>
    </div>
    <div class="scene" id="story">
      <div class="string" style="position:absolute;left:150px;width:1620px;top:110px"></div>
      <p style="position:absolute;left:150px;width:230px;top:360px;text-align:center;font-size:52px;font-weight:600;color:#6b5c51">You</p>
      <p style="position:absolute;right:150px;width:230px;top:360px;text-align:center;font-size:52px;font-weight:600;color:#6b5c51">Them</p>
      <span class="chip"></span>
      <p class="big" style="position:absolute;inset:826px 60px auto;text-align:center;font-size:112px"></p>
    </div>
    <div class="scene" id="setup">
      <div style="position:absolute;left:190px;top:130px;width:1000px">
        <p class="big" style="font-size:116px;margin-bottom:56px">Set up once</p>
        <div class="steps" style="display:flex;flex-direction:column;gap:38px"></div>
      </div>
      ${phone("setup-phone", 1250)}
    </div>
    <div class="scene" id="call">
      <div class="string" style="position:absolute;left:578px;width:764px;top:200px"></div>
      ${phone("me", 104)}${phone("them", 1340)}
      <p class="who" style="left:104px">Rohan’s phone</p><p class="who" style="left:1340px">Mammi’s phone</p>
      <div class="words" style="top:600px">
        <p class="name" style="font-size:42px;font-weight:600;color:#1f6b4f"></p>
        <p class="line big" style="font-size:66px;text-wrap:balance"></p>
      </div>
    </div>
    <div class="scene" id="recap">
      ${phone("recap-phone", 1180)}
      <div style="position:absolute;left:190px;top:200px;width:900px">
        <p class="big" style="font-size:116px;margin-bottom:60px">Your recap</p>
        <div class="steps" style="display:flex;flex-direction:column;gap:44px"></div>
      </div>
    </div></div>`;
  const $ = (selector) => document.querySelector(selector);
  const [[x0, y0], [x6]] = [spot(0), spot(6)];
  $("#week svg").innerHTML = ["thread-core", "thread-twist"]
    .map((one) => `<path class="${one}" style="stroke-width:11;stroke-dasharray:${one === "thread-twist" ? "9 24" : "none"}" d="M${x0} ${y0}Q960 ${y0 + 300} ${x6} ${y0}"/>`)
    .join("");
  const string = (scene, sizes) => {
    const one = held.cloneNode(true);
    one.style.cssText = sizes;
    $(`#${scene} .string`).append(one);
    return one;
  };
  const story = string("story", "--cup:230px;--hang:415px;--elephant:310px");
  const call = string("call", "--cup:0px;--hang:262px;--elephant:260px");
  // Red and brown cups on off-white, as further down the landing page.
  const [mine, theirs] = story.querySelectorAll(".flex > svg");
  mine.style.color = "#1f6b4f";
  theirs.style.color = "#8a5a34";
  for (const one of [story, call]) one.querySelectorAll(".thread-core,.thread-twist").forEach((s) => (s.style.strokeWidth = 11));
  for (const one of [story, call]) one.querySelectorAll(".thread-twist").forEach((s) => (s.style.strokeDasharray = "9 24"));

  const clamp = (x) => Math.min(1, Math.max(0, x));
  const ease = (x) => 1 - (1 - clamp(x)) ** 3;
  const spring = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : 1 - Math.cos(x * 7.5) * Math.exp(-5 * x));
  const steps = (box, items, t) => {
    box.innerHTML = items
      .map(({ at, text }) => {
        const seen = ease((t - at) / 0.35);
        return `<div class="step" style="opacity:${0.22 + 0.78 * seen};transform:translateX(${(1 - seen) * -24}px)">
          <span class="bead" style="background:${seen > 0.5 ? "#1f6b4f" : "transparent"};color:#fdf8f1;border-color:${seen > 0.5 ? "#1f6b4f" : "#2b211b"}">${seen > 0.5 ? "✓" : ""}</span>${text}</div>`;
      })
      .join("");
  };
  const film = async (selector, shot) => {
    const box = $(selector);
    const image = box.querySelector("img");
    const source = `/film/${shot.src}`;
    if (image.getAttribute("src") !== source) {
      image.src = source;
      await image.decode();
    }
    const tap = box.querySelector(".tap");
    const age = shot.tap ? shot.tap[2] : 1;
    tap.style.opacity = shot.tap ? 0.75 * (1 - age) : 0;
    if (shot.tap) {
      const scale = 448 / 390;
      tap.style.left = `${shot.tap[0] * scale}px`;
      tap.style.top = `${shot.tap[1] * scale}px`;
      tap.style.transform = `scale(${0.5 + age})`;
    }
  };

  window.draw = async (now) => {
    document.querySelectorAll(".scene").forEach((one) => (one.style.display = "none"));
    const scene = $(`#${now.scene === "end" ? "hello" : now.scene}`);
    scene.style.display = "block";
    const t = now.t; // seconds into the scene
    if (now.scene === "hello" || now.scene === "end") {
      const mark = scene.querySelector("img");
      const pop = now.scene === "end" ? 1 : ease(t / 0.6);
      mark.style.opacity = pop;
      mark.style.transform = `translateY(${(1 - pop) * 40}px)`;
      const text = scene.querySelector(".big");
      const seen = ease((t - now.textAt) / 0.5);
      text.textContent = now.text;
      text.style.opacity = seen;
      text.style.transform = `translateY(${(1 - seen) * 30}px)`;
      scene.querySelector(".small").textContent = now.small ?? "";
    }
    if (now.scene === "week") {
      const [today, since] = now.days.findLast(([, at]) => t >= at);
      scene.querySelectorAll(".day").forEach((one, at) => {
        one.style.background = at < today ? "#2b211b" : at === today ? "#f2b134" : "#fdf8f1";
        one.style.transform = `scale(${at === today ? 0.9 + 0.35 * spring((t - since) / 0.6) : 1})`;
      });
      const text = scene.querySelector(".big");
      const seen = ease((t - since) / 0.3);
      text.textContent = week[today].thought;
      text.style.opacity = seen;
      text.style.transform = `translateY(${(1 - seen) * 24}px)`;
    }
    if (now.scene === "story") {
      const [, free, busy] = now.at;
      const drop = 1 - 0.99 * (spring((t - free) / 1) - spring((t - busy) / 1));
      story.style.setProperty("--drop", drop);
      const chip = scene.querySelector(".chip");
      const there = clamp((t - 0.5) / 1.6);
      const back = clamp((t - busy - 1.6) / 1.4);
      const along = back > 0 ? 1 - back : there;
      chip.textContent = back > 0 ? "recap" : "link";
      chip.style.opacity = back > 0 ? 1 : t < 0.4 || t > free - 0.5 ? 0 : 1;
      chip.style.left = `${400 + along * 1120}px`;
      chip.style.top = `${225 - Math.sin(along * Math.PI) * 130}px`;
      const at = t < free ? 0 : t < busy ? 1 : 2;
      const text = scene.querySelector(".big");
      const seen = ease((t - now.at[at]) / 0.35);
      text.textContent = now.texts[at];
      text.style.opacity = seen;
      text.style.transform = `translateY(${(1 - seen) * 24}px)`;
    }
    if (now.scene === "setup") {
      steps(scene.querySelector(".steps"), now.steps, t);
      await film("#setup-phone", now.shot);
    }
    if (now.scene === "call") {
      call.style.setProperty("--drop", 1 - 0.99 * spring(now.alone / 1));
      await Promise.all([film("#me", now.me), film("#them", now.them)]);
      scene.querySelector(".name").textContent = now.words?.[0] ?? "";
      scene.querySelector(".line").textContent = now.words?.[1] ?? "";
      scene.querySelector(".words").style.top = now.alone > 0.2 ? "330px" : "622px";
    }
    if (now.scene === "recap") {
      steps(scene.querySelector(".steps"), now.steps, t);
      await film("#recap-phone", now.shot);
    }
    await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
  };
})();
