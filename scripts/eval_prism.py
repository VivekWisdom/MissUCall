"""Score Prism on labelled Hindi and Hinglish replies, all made up.

uv run --project backend scripts/eval_prism.py [--all]
"""

import argparse
import asyncio
import json
import statistics
import sys
import time
from collections import Counter

from missucall.config import ROOT
from missucall.core import decisions
from missucall.core.flow import State
from missucall.sarvam import prism, voice

CASES = ROOT / "backend" / "evals" / "prism_replies.json"
ASKED = {
    State.CHECKING_THEM: "नमस्ते मौसी। यह रोहन का AI असिस्टेंट है। क्या आपके पास कुछ मिनट हैं?",
    State.COMPANION: "और बताइए, आज का दिन कैसा रहा?",
}


def summary(answers: dict) -> str:
    parts = [f"{k}={v['noul']:.2f}" for k, v in answers.items() if v["type"] == "noul"]
    if "reply" in answers:
        reply = answers["reply"]
        parts.append(f"{reply['choice']}={reply['probabilities'][reply['choice']]:.2f}")
    return " ".join(parts)


async def main(show_all: bool) -> None:
    client, gate, times = voice.client(), asyncio.Semaphore(4), []

    async def judge(group: str, expected: str, said: str):
        overlap = group == "overlap"
        state = State.COMPANION if group in ("overlap", "turn_end", "mood_note") else State(group)
        questions = decisions.overlap_questions() if overlap else decisions.questions(state)
        async with gate:
            start = time.perf_counter()
            answers = await prism.ask_safely(
                30, client, questions, prism.turn(said, "" if overlap else ASKED[state])
            )
            times.append(time.perf_counter() - start)
        if overlap:
            got = "listening" if decisions.is_only_listening(answers) else "speaking"
        elif group == "turn_end":
            got = "unfinished" if decisions.is_unfinished(answers) else "finished"
        elif group == "mood_note":
            got = "refuses_mood" if decisions.refuses_mood(answers) else "allows_mood"
        else:
            got = str(decisions.read(state, answers) or "none")
        return expected, got, said, summary(answers)

    cases = json.loads(CASES.read_text(encoding="utf-8"))
    results = await asyncio.gather(
        *(
            judge(group, expected, said)
            for group, groups in cases.items()
            for expected, lines in groups.items()
            for said in lines
        )
    )
    right, total = Counter(), Counter()
    for expected, got, said, scores in results:
        total[expected] += 1
        right[expected] += expected == got
        if show_all or expected != got:
            mark = "ok  " if expected == got else "MISS"
            print(f"{mark} wanted {expected}, got {got} | {said} | {scores}")
    print()
    for label in total:
        print(f"{label}: {right[label]}/{total[label]}")
    print(f"Total: {right.total()}/{total.total()}")
    print(f"Prism time: median {statistics.median(times):.2f} s, slowest {max(times):.2f} s")
    missed = [r for r in results if r[0] in ("stop", "emergency") and r[0] != r[1]]
    if missed:
        sys.exit("A stop request or an emergency was missed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prism evaluation")
    parser.add_argument("--all", action="store_true", help="print every case")
    asyncio.run(main(parser.parse_args().all))
