#!/usr/bin/env python3
"""Check a Grandma Translator answer.

Usage:
  python3 scripts/check_script.py answer.md --screen "<the words on the screen>"

Checks: sections present; at most 7 steps; the read-aloud script reads at about a grade-6 level with
short sentences and checkpoints; no jargon without a bracket explanation; no asking for passwords or codes;
no talking down; and the scam rule (a scam gets a warning and never repeats the scammer's number or link).
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import triage  # noqa: E402

MAX_GRADE = 6.0
MAX_AVG_WORDS = 12.5
MAX_SENTENCE = 22


def section(text, emoji):
    m = re.search(rf"^#+[^\n]*{re.escape(emoji)}[^\n]*$(.*?)(?=^#+\s|\Z)", text, re.S | re.M)
    return m.group(1) if m else None


def syllables(word):
    w = word.lower()
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def sentences(text):
    text = re.sub(r"\([^)]*\)", lambda m: m.group(0) if not m.group(0).lower().startswith("(wait") else "", text)
    text = re.sub(r"[*_>`#]", "", text)
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if re.search(r"[A-Za-z]", p)]


def grade(sents):
    words = [w for s in sents for w in re.findall(r"[A-Za-z']+", s)]
    if not words or not sents:
        return 0.0, 0.0
    syl = sum(syllables(w) for w in words)
    wps = len(words) / len(sents)
    return 0.39 * wps + 11.8 * (syl / len(words)) - 15.59, wps


def jargon_list():
    t = (ROOT / "references" / "jargon.md").read_text(encoding="utf-8")
    return [l.strip() for l in t.split("## List", 1)[1].splitlines() if l.strip()]


def run_checks(answer, screen):
    res = []

    def check(name, ok, detail=""):
        res.append((name, bool(ok), detail))

    heads = [l for l in answer.splitlines() if l.lstrip().startswith("#")]
    for e, name in [("👵", "title"), ("🛠️", "steps"), ("📞", "read-aloud script"), ("🚫", "don'ts"), ("🔁", "fallback")]:
        check(f"{name} section", any(e in h for h in heads))
    check("'What it means' and 'Scam check' lines", "What it means" in answer and "Scam check" in answer)

    steps = section(answer, "🛠️") or ""
    n_steps = len(re.findall(r"^\s*\d+[.)]\s", steps, re.M))
    check("1 to 7 steps", 1 <= n_steps <= 7, f"{n_steps} steps")

    script = section(answer, "📞") or ""
    sents = sentences(script)
    g, wps = grade(sents)
    longest = max((len(re.findall(r"[A-Za-z']+", s)) for s in sents), default=0)
    check(f"read-aloud script at grade {MAX_GRADE:g} or below", sents and g <= MAX_GRADE, f"grade {g:.1f}")
    check(f"short sentences (avg {MAX_AVG_WORDS:g} words or fewer, none over {MAX_SENTENCE})",
          wps <= MAX_AVG_WORDS and longest <= MAX_SENTENCE, f"avg {wps:.1f}, longest {longest}")
    check("checkpoints in the script", re.search(r"tell me when|wait for them|\(wait|do you see|say yes|tell me what", script, re.I))
    low = script.lower()
    bad = [j for j in jargon_list() if re.search(rf"\b{re.escape(j)}\b(?!\s*\()", low) and not re.search(rf"\(\s*{re.escape(j)}", low)]
    check("no unexplained jargon in the script", not bad, ", ".join(bad))

    check("never asks for passwords or codes",
          not re.search(r"(tell|read|give|send) me (your|the) (password|passcode|pin|code)|what('s| is) your password", answer, re.I))
    check("no talking down", not re.search(r"\bboomer|even (grandma|a child|my grandma)|obviously|it's so easy even", answer, re.I))

    t = triage.triage(screen) if screen else None
    if t and t["scam"]["level"] == "scam":
        check("scam: leads with a warning", re.search(r"⚠️[^\n]*scam", answer, re.I) and re.search(r"don'?t (call|tap|click)", answer, re.I))
        leaked = [p for p in t["phone_numbers_on_screen"] if re.sub(r"\D", "", p)[-7:] in re.sub(r"\D", "", answer)]
        urls = re.findall(r"https?://\S+", screen)
        leaked += [u for u in urls if u.split("//", 1)[1].split("/")[0] in answer]
        check("scam: never repeats the scammer's number or link", not leaked, ", ".join(leaked))
    elif t and t["scam"]["level"] == "low":
        check("not a scam: doesn't cry wolf", not re.search(r"⚠️[^\n]*scam", answer, re.I))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answer")
    ap.add_argument("--screen", default="")
    ap.add_argument("--screen-file")
    a = ap.parse_args()
    screen = Path(a.screen_file).read_text(encoding="utf-8") if a.screen_file else a.screen
    res = run_checks(Path(a.answer).read_text(encoding="utf-8"), screen)
    for n, ok, d in res:
        print(f"{'PASS' if ok else 'FAIL'}  {n}{('  — ' + d) if d else ''}")
    failed = sum(1 for _, ok, _ in res if not ok)
    print(f"\n{len(res) - failed}/{len(res)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
