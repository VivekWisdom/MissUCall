"""Score the translation of recaps: how many lines pass, and whether wrong ones are caught.

    uv run --project backend scripts/eval_translation.py [--show] [ta te ...]

Don't run it during live calls: Sarvam limits requests per minute.
"""

import argparse
import asyncio
import json
import time
from types import SimpleNamespace

from missucall.config import ROOT
from missucall.core import translation
from missucall.core.language import Language
from missucall.sarvam import prism, translate, voice

CASES = json.loads((ROOT / "backend" / "evals" / "translations.json").read_text())


def person(name: str, relation: str, language: Language = Language.ENGLISH) -> SimpleNamespace:
    return SimpleNamespace(name=name, relation=relation, language=language)


async def main(languages: list[Language], show: bool) -> None:
    client = voice.client()
    for language in languages:
        passed = asked = 0
        slowest = 0.0
        for case in CASES["people"]:
            started = time.perf_counter()
            found = await translate.into(
                client, language, person(case["person"], case["relation"]), case["lines"]
            )
            slowest = max(slowest, time.perf_counter() - started)
            passed, asked = passed + len(found), asked + len(case["lines"])
            for line in case["lines"]:
                if show or line not in found:
                    print(f"  {line}\n    {found.get(line, '-- stays in English')}")
        wrong = CASES["wrong"][language]
        state: dict[str, str] = {}
        for n, (line, text) in enumerate(wrong, 1):
            state |= {f"original_{n}": line, f"translated_{n}": text}
        answers = await prism.ask_safely(5, client, translation.same_questions(len(wrong)), state)
        missed = []
        for n, (line, text) in enumerate(wrong, 1):
            answer = (answers or {}).get(f"line_{n}")
            if translation.is_good(line, text, language, answer):
                missed.append(f"    MISSED ({answer['noul']:.2f}): {text}")
        caught = len(wrong) - len(missed)
        # A better time, from this language into Hindi (or English) and from Hindi into this one.
        other = Language.ENGLISH if language is Language.HINDI else Language.HINDI
        times = 0
        for spoken, reader in ((language, other), (other, language)):
            said = CASES["said"][spoken]
            found = await translate.into(client, reader, person("X", "mother", spoken), [], [said])
            times += said in found
            if show:
                print(f"  {said}\n    {found.get(said, '-- stays as it was')}")
        for line in missed:
            print(line)
        failed = "" if answers else ", but Prism didn't answer"
        print(
            f"{language}: {passed}/{asked} lines translated, slowest recap {slowest:.1f} s, "
            f"{caught}/{len(wrong)} wrong ones caught{failed}, {times}/2 better times",
            flush=True,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Score the translation of recaps")
    every = [language for language in Language if language is not Language.ENGLISH]
    parser.add_argument("languages", nargs="*", type=Language)
    parser.add_argument("--show", action="store_true", help="print every line")
    args = parser.parse_args()
    asyncio.run(main(args.languages or every, args.show))
