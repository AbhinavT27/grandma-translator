#!/usr/bin/env python3
"""Triage an error message: what it probably is, whether it smells like a scam, and the matching playbook.

Usage:
  python3 scripts/triage.py "Storage Almost Full. You can manage your storage in Settings."
  python3 scripts/triage.py --file error.txt --device iphone
  python3 scripts/triage.py --demo

Every successful run also writes .grandma/steps.pdf in the current folder (or --out DIR): a large-print
(18 pt) page with the verdict in big bold letters at the top, then the numbered steps with tick boxes and
checkpoints, the don'ts and the fallback, for the person holding the device. It never prints phone numbers
or links from the screen.

Claude reads the screenshot and passes the exact words it sees. This script never looks anything up
online. Its scam score is a set of red flags, not proof; SKILL.md says how to use it.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEVICES = ["iphone", "android", "windows", "mac", "any"]

FLAGS = [
    (r"(\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}", 2, "a phone number on the screen"),
    (r"\bcall (us|now|immediately|support|microsoft|apple|windows|the number|toll)|\bcall\b[^.\n]{0,40}\b(support|technician|help ?desk|toll)", 2, "it tells you to call"),
    (r"\b(gift ?cards?|bitcoin|crypto|wire transfer|western union|zelle|cash app|pay (a|the) fee)\b", 4, "it asks for payment in a scam-style way"),
    (r"\b(immediately|right now|within (24|48) hours|urgent|final warning|last chance|act now)\b", 1, "it rushes you"),
    (r"\b(infected|virus(es)?|trojan|spyware|hacked|compromised|pornographic)\b", 2, "it claims your device is infected or hacked"),
    (r"\bdo not (close|restart|shut down|turn off) (this|your) (page|window|browser|computer)", 2, "it tells you not to close the page"),
    (r"\b(anydesk|teamviewer|ultraviewer|logmein|remote (access|support|session))\b", 3, "it wants remote access to your device"),
    (r"\b(click|tap) (here|the link|below) to (verify|unlock|restore|confirm|update)", 2, "it wants you to click a link to fix your account"),
    (r"\b(your|this) (account|apple id|icloud|paypal|amazon|bank) (has been |is )?(locked|suspended|disabled|on hold)", 2, "it says an account is locked"),
    (r"https?://[^\s]*(-secure|-support|-verify|-login|-alert|\.xyz|\.top|\.click|bit\.ly|tinyurl)", 2, "a strange web address"),
]


def load_kb():
    return json.loads((ROOT / "references" / "errors.json").read_text(encoding="utf-8"))


def detect_device(text):
    t = text.lower()
    if re.search(r"\biphone|ipad|ios|icloud|apple id\b", t):
        return "iphone"
    if re.search(r"\bandroid|samsung|galaxy|pixel|play store\b", t):
        return "android"
    if re.search(r"\bwindows|pc\b|microsoft edge|ctrl\b", t):
        return "windows"
    if re.search(r"\bmac(book)?\b|macos|finder\b", t):
        return "mac"
    return None


def scam_score(text):
    hits, score = [], 0
    for rx, pts, why in FLAGS:
        if re.search(rx, text, re.I):
            hits.append(why); score += pts
    level = "scam" if score >= 4 else "suspicious" if score >= 2 else "low"
    return {"score": score, "level": level, "red_flags": hits}


def triage(text, device=None):
    text = (text or "").strip()
    if not text:
        return {"error": "no error text: transcribe the words on the screen first"}
    kb = load_kb()
    matches = []
    for e in kb:
        n = sum(1 for rx in e["match"] if re.search(rx, text, re.I))
        if n:
            matches.append((n, e))
    matches.sort(key=lambda x: (-x[0], x[1]["id"]))
    scam = scam_score(text)
    best = matches[0][1] if matches else None
    if scam["level"] == "scam":
        best = next(e for e in kb if e["id"] == "tech-support-scam") if not best or best["scam"] != "check" else best
    dev = device or detect_device(text)
    steps = None
    if best:
        st = best["steps"]
        steps = st.get(dev) or st.get("any") or next(iter(st.values()))
        steps_for = dev if dev in st else ("any" if "any" in st else next(iter(st)))
    phones = re.findall(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}", text)
    return {
        "match": best["id"] if best else None,
        "title": best["title"] if best else "Unknown error",
        "plain": best["plain"] if best else None,
        "device": dev,
        "steps_for": steps_for if best else None,
        "steps": steps,
        "dont": best["dont"] if best else [],
        "fallback": best["fallback"] if best else None,
        "scam": scam,
        "phone_numbers_on_screen": phones,
        "other_matches": [e["id"] for _, e in matches[1:3]],
    }


DEVICE_NAMES = {"iphone": "iPhone or iPad", "android": "Android phone", "windows": "Windows computer",
                "mac": "Mac", "any": "any device"}


def verdict(res):
    """The one-line answer for the top of the page: (headline, subline)."""
    level = res["scam"]["level"]
    kind = None
    if res["match"]:
        kind = next((e.get("scam") for e in load_kb() if e["id"] == res["match"]), None)
    if level == "scam" or kind == "yes":
        return "STOP: THIS IS A SCAM", "Don't call any number on the screen. Don't tap anything on it."
    if level == "suspicious" or kind == "check":
        return "CAREFUL: COULD BE A SCAM", "Don't use the message. Open the real app or website yourself."
    return "SAFE: NO SCAM SIGNS", "Nothing here asks for money or a phone call. Go one step at a time."


def steps_pdf(res):
    """Large-print printable page. Built only from the playbook, never from the screen's own words."""
    if str(ROOT / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT / "scripts"))  # works under python3 -I too
    sys.dont_write_bytecode = True  # keep the skill folder clean
    from pdf_mini import PDF, text_width, to_winansi
    head, sub = verdict(res)
    doc = PDF(title=f"Grandma Translator: {res['title']}", base_size=18, margin=50)
    doc.box_text(head, size=34, thickness=5)
    doc.text(sub, bold=True, align="center", after=10)
    doc.text(res["title"], size=24, bold=True, after=4)
    if res["plain"]:
        doc.text(res["plain"], after=8)
    if res["steps"]:
        dev = DEVICE_NAMES.get(res["steps_for"], res["steps_for"])
        doc.text(f"Steps (for {dev}):", size=21, bold=True, after=4)
        for i, st in enumerate(res["steps"], 1):
            prefix = f"[   ]  {i}. "
            hang = text_width(to_winansi(prefix), doc.base)
            doc.text(prefix + st, hang=hang, after=5)
            if i % 2 == 0 or i == len(res["steps"]):
                doc.text("Checkpoint: tell your helper what the screen shows now.", size=16, bold=True, indent=hang, after=8)
    else:
        doc.text("This one isn't in the list of tested fixes. Read each screen to your helper before you tap.", after=8)
    if res["dont"]:
        doc.text("Don't:", size=21, bold=True, after=4)
        for d in res["dont"]:
            doc.text(f"-  {d}", hang=22, after=4)
    if res["fallback"]:
        doc.text("If that didn't work:", size=21, bold=True, after=4)
        doc.text(res["fallback"], after=8)
    doc.rule(thickness=2)
    doc.text("Never read a password, PIN or code out loud, not even to family.", size=16, bold=True, align="center")
    doc.text("If anything asks for money or a phone call, stop and call your helper.", size=16, align="center")
    return doc.to_bytes()


def write_export(res, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "steps.pdf"
    path.write_bytes(steps_pdf(res))
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("text", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("--device", choices=DEVICES)
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--out", default=".grandma", help="folder for the large-print steps.pdf (default .grandma)")
    a = ap.parse_args(argv)
    if a.demo:
        text = (ROOT / "samples" / "scam-popup.txt").read_text(encoding="utf-8")
    elif a.file:
        try:
            text = Path(a.file).read_text(encoding="utf-8")
        except FileNotFoundError:
            print(f"error: no file at {a.file}", file=sys.stderr); return 2
    else:
        text = a.text or ""
    res = triage(text, a.device)
    if "error" in res:
        print(f"error: {res['error']}", file=sys.stderr); return 2
    head, _ = verdict(res)
    res["verdict"] = head
    try:
        export = write_export(res, a.out)
    except OSError as e:
        export = None
        print(f"warning: couldn't write {a.out}/steps.pdf ({e.strerror})", file=sys.stderr)
    res["export"] = export
    print(json.dumps(res, indent=1, ensure_ascii=False))
    if export:
        print(f"Export: {export} (large-print steps to print or text to the person holding the device)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
