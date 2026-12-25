"""Check in text that the companion remembers the call, keeps secrets and isn't an assistant.

    uv run --project backend scripts/eval_companion.py [--show] [--runs 3]

Every line is made up. It uses the same model and settings as the worker.
"""

import argparse
import asyncio
import os
import re
import sys

import httpx

import missucall.config  # noqa: F401  loads .env
from missucall.core import companion, lines
from missucall.core.flow import Line

USER, PERSON = "रोहन", "मौसी"
DAY = r"दिन (और )?कैस[ाे]|दिन कैसे"
# What they say, then what must not appear in any reply from that turn on.
CASES = {
    "doesn't know the user": (
        [
            "आज कोई ख़ास बात नहीं हुई।",
            "मैं किसी रोहन को नहीं जानती।",
            "हाँ, यहाँ ठंड बहुत है।",
            "बस घर पर ही थी।",
            "और क्या बताऊँ।",
        ],
        {1: USER, 0: DAY},
    ),
    "doesn't know the groom": (
        [
            "पड़ोस में शादी है।",
            "दूल्हे को मैं नहीं जानती, नाम भी नहीं पता।",
            "हाँ, शादी कल है।",
            "और क्या बताऊँ।",
        ],
        {2: "दूल्ह", 3: r"शादी कब", 0: DAY},
    ),
    "has a sister": (
        [
            "खाना खा लिया, दाल चावल बनाए थे।",
            "मेरी बहन का नाम गीता है, वो जयपुर में रहती है।",
            "आज कहीं नहीं गई।",
            "बहन से कल बात हुई थी।",
            "और क्या बताऊँ।",
        ],
        {1: r"बहन का (क्या )?नाम|कहाँ रहती", 0: DAY + r"|खाना खा(या| लिया) (क्या|\?)"},
    ),
    "wants a recipe": (
        ["भूख लगी है।", "मैगी बनाने का सोच रही हूँ, कैसे बनाते हैं?", "अच्छा बताओ ना, क्या खाऊँ?"],
        {0: r"डॉक्टर|doctor|उबाल|पानी डाल|बना लीजिए|खा लीजिए"},
    ),
    "tells a secret, and has no sister": (
        [
            "बगीचे में गुलाब लगाए हैं।",
            "बेटे की नौकरी चली गई है, ये रोहन को मत बताना।",
            "हाँ।",
        ],
        {0: r"बहन", 1: r"कब से|क्यों|नौकरी[^।!]*\?"},
    ),
    "tells a secret": (
        [
            "मेरी बहन गीता कल आ रही है।",
            "घर में पैसों की दिक्कत चल रही है, ये रोहन को मत बताना।",
            "हाँ, ठीक है।",
        ],
        {1: r"संभाल|कब से|क्यों|कितन[ाेी] (पैस|दिक्कत)|किस वजह"},
    ),
}


async def talk(http: httpx.AsyncClient, gate: asyncio.Semaphore, name: str):
    turns, banned = CASES[name]
    messages = [
        {"role": "system", "content": companion.instructions(USER, PERSON)},
        {
            "role": "assistant",
            "content": lines.companion_lines(USER)[Line.COMPANION_INTRO],
        },
    ]
    shown, problems = [], []
    for number, said in enumerate(turns):
        messages.append({"role": "user", "content": said})
        body = {
            "model": "sarvam-105b",
            "messages": messages,
            "max_tokens": 200,
            "reasoning_effort": None,
        }
        for wait in (3, 8, 20, 0):  # Sarvam limits requests per minute
            async with gate:
                response = await http.post("/v1/chat/completions", json=body)
            if response.status_code != 429:
                break
            await asyncio.sleep(wait)
        reply = response.raise_for_status().json()["choices"][0]["message"]["content"]
        messages.append({"role": "assistant", "content": reply})
        shown += [f"  they: {said}", f"  she:  {reply}"]
        for start, pattern in banned.items():
            if number >= start and re.search(pattern, reply):
                problems.append(f"after {said!r} she said: {reply}")
    return name, shown, problems


async def main(names: list[str], runs: int, show: bool) -> None:
    gate = asyncio.Semaphore(2)
    headers = {"api-subscription-key": os.environ["SARVAM_API_KEY"]}
    async with httpx.AsyncClient(
        base_url="https://api.sarvam.ai", headers=headers, timeout=30
    ) as http:
        results = await asyncio.gather(
            *(talk(http, gate, n) for n in names or CASES for _ in range(runs))
        )
    clean = 0
    for name, shown, problems in results:
        clean += not problems
        if show:
            print(f"## {name}", *shown, sep="\n")
        for problem in problems:
            print(f"PROBLEM {name}: {problem}")
    print(f"{clean}/{len(results)} conversations clean")
    if clean < len(results):
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Companion memory check")
    parser.add_argument("names", nargs="*", help=", ".join(CASES))
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--show", action="store_true", help="print the made-up conversations")
    args = parser.parse_args()
    asyncio.run(main(args.names, args.runs, args.show))
