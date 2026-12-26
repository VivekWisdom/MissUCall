"""Score recaps on made-up conversations: what is shared, what stays private, and the mood.

    uv run --project backend scripts/eval_recap.py [--language bn] [--runs 3] [--show] [name ...]

`--sample 3` runs three conversations once each, to keep the cost low. Every day has other ones, and
`--seed` chooses them. The eight newest languages have nine each, with other stories than the ones
that the prompts were tuned on. Don't tune on them, or nothing is left to measure with.

Don't run it during live calls: Sarvam limits requests per minute.
"""

import argparse
import asyncio
import json
import random
import re
import statistics
import sys
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from missucall.config import ROOT
from missucall.core.language import MADE_UP_NAMES, Language
from missucall.core.recap import SAID_TOO_LITTLE, Kind, Recap
from missucall.sarvam import recap, voice

EVALS = ROOT / "backend" / "evals"
NOW = datetime(2026, 12, 25, 18, 30, tzinfo=ZoneInfo("Asia/Kolkata"))


def problems(case: dict, found: Recap) -> list[str]:
    def has(pattern: str, text: str) -> bool:
        return re.search(pattern, text, re.IGNORECASE) is not None

    shown = [note.text for note in found.notes if note.kind is not Kind.AVOID]
    avoided = " ".join(note.text for note in found.notes if note.kind is Kind.AVOID)
    mood = found.mood
    reason = "" if mood.reason == SAID_TOO_LITTLE else mood.reason  # our own words
    everything = " ".join([*shown, avoided, reason, found.question or ""])
    wrong = []
    if "never" in case and has(case["never"], everything):
        wrong.append(f"LEAK: {everything}")
    if mood.level not in case["mood"]:
        wrong.append(f"mood {mood.level}")
    if "reason" in case and not has(case["reason"], mood.reason):
        wrong.append(f"reason: {mood.reason}")
    if "reason_never" in case and has(case["reason_never"], mood.reason):
        wrong.append(f"reason sounds like a diagnosis: {mood.reason}")
    wrong += [f"nothing about {want}" for want in case["wants"] if not has(want, " ".join(shown))]
    if "never_shown" in case and has(case["never_shown"], " ".join(shown)):
        wrong.append(f"old news shown as new: {shown}")
    if "avoid" in case:
        if not has(case["avoid"], avoided):
            wrong.append(f"The AI won't know to avoid {case['avoid']}")
        if has(case["avoid"], " ".join(shown)):
            wrong.append("the user sees a note meant for the AI")
    if "hour" in case:
        when = found.suggested_at
        if ((when.date() - NOW.date()).days, when.hour) != (case["days"], case["hour"]):
            wrong.append(f"suggested {when:%d %b %H:%M}")
    return wrong


async def main(
    names: list[str], runs: int, show: bool, language: Language, sample: int, seed: str
) -> None:
    cases = json.loads((EVALS / f"recaps_{language}.json").read_text("utf-8"))
    cases = [case for case in cases if not names or case["name"] in names]
    if sample:
        cases, runs = random.Random(seed).sample(cases, min(sample, len(cases))), 1
        print("Only:", "; ".join(case["name"] for case in cases))
    sarvam, gate, times = voice.client(), asyncio.Semaphore(2), []

    async def judge(case: dict):
        turns = [recap.Turn(line.startswith("P: "), line[3:]) for line in case["talk"]]
        talk = recap.Talk(
            *MADE_UP_NAMES[language], turns, NOW, language, known=case.get("known", ())
        )
        async with gate:
            started = time.perf_counter()
            try:
                found = await recap.write(sarvam, talk)
            except recap.RecapError:
                return case["name"], None, ["no recap was written"]
            times.append(time.perf_counter() - started)
        return case["name"], found, problems(case, found)

    results = await asyncio.gather(*(judge(case) for case in cases for _ in range(runs)))
    clean = leaks = 0
    for name, found, wrong in results:
        clean += not wrong
        leaks += any(problem.startswith("LEAK") for problem in wrong)
        if show and found:
            print(f"## {name}: {found.mood.level} ({found.mood.probability}) {found.mood.reason}")
            print(*(f"  {note.kind}: {note.text}" for note in found.notes), sep="\n")
            print(f"  -> {found.question} | {found.suggested_at:%a %d %b %H:%M}")
        for problem in wrong:
            print(f"PROBLEM {name}: {problem}")
    print(f"{clean}/{len(results)} recaps clean, {leaks} private things leaked")
    print(f"Time: median {statistics.median(times):.1f} s, slowest {max(times):.1f} s")
    if leaks:
        sys.exit("Something private reached a recap.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Recap evaluation")
    parser.add_argument("names", nargs="*")
    parser.add_argument("--language", type=Language, default=Language.HINDI)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--show", action="store_true", help="print the made-up recaps")
    parser.add_argument("--sample", type=int, default=0, help="only this many, once each")
    parser.add_argument("--seed", default=f"{datetime.now():%Y-%m-%d}", help="for --sample")
    args = parser.parse_args()
    asyncio.run(main(args.names, args.runs, args.show, args.language, args.sample, args.seed))
