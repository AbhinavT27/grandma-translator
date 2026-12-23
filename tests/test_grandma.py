import json, re, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import triage  # noqa: E402
import check_script as cs  # noqa: E402
import pdf_mini  # noqa: E402

S = ROOT / "samples"


def t(name, device=None):
    return triage.triage((S / name).read_text(), device)


class Triage(unittest.TestCase):
    def test_samples_match_the_right_playbook(self):
        expect = {"storage-full.txt": ("storage-full", "iphone"), "wifi-no-internet.txt": ("wifi-no-internet", "windows"),
                  "printer-offline.txt": ("printer-offline", "windows"), "scam-popup.txt": ("tech-support-scam", None),
                  "locked-account-text.txt": ("account-locked-text", "iphone")}
        for f, (match, dev) in expect.items():
            r = t(f)
            self.assertEqual(r["match"], match, f)
            if dev:
                self.assertEqual(r["device"], dev, f)

    def test_device_specific_steps(self):
        self.assertIn("iPhone Storage", " ".join(t("storage-full.txt")["steps"]))
        r = triage.triage("Storage almost full", "android")
        self.assertIn("Storage", " ".join(r["steps"]))
        self.assertEqual(r["steps_for"], "android")

    def test_scam_popup_is_scam_and_finds_the_number(self):
        r = t("scam-popup.txt")
        self.assertEqual(r["scam"]["level"], "scam")
        self.assertIn("it tells you to call", r["scam"]["red_flags"])
        self.assertTrue(any("555-0199" in p for p in r["phone_numbers_on_screen"]))

    def test_locked_account_text_is_flagged(self):
        r = t("locked-account-text.txt")
        self.assertIn(r["scam"]["level"], ("scam", "suspicious"))
        self.assertIn("a strange web address", r["scam"]["red_flags"])

    def test_normal_errors_are_not_scams(self):
        for f in ["storage-full.txt", "wifi-no-internet.txt", "printer-offline.txt"]:
            self.assertEqual(t(f)["scam"]["level"], "low", f)

    def test_gift_card_demand_alone_is_a_scam(self):
        self.assertEqual(triage.scam_score("Pay the fee with Google Play gift cards to unlock")["level"], "scam")

    def test_remote_access_request(self):
        self.assertIn("it wants remote access to your device",
                      triage.scam_score("Download AnyDesk so our technician can fix it")["red_flags"])

    def test_unknown_error(self):
        r = triage.triage("Error 0x8007045D during copy")
        self.assertIsNone(r["match"])
        self.assertEqual(r["scam"]["level"], "low")

    def test_empty_input(self):
        r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "triage.py"), ""], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)

    def test_every_playbook_is_complete(self):
        kb = json.loads((ROOT / "references" / "errors.json").read_text())
        for e in kb:
            for k in ("id", "title", "match", "plain", "steps", "dont", "fallback", "scam"):
                self.assertIn(k, e, e.get("id"))
            for dev, steps in e["steps"].items():
                self.assertLessEqual(len(steps), 7, (e["id"], dev))
            self.assertFalse(any(ch.isdigit() and "800" in s for s in e["fallback"].split() for ch in s), e["id"])


class Checker(unittest.TestCase):
    SCREEN = (S / "scam-popup.txt").read_text()

    def run_checks(self, text, screen=""):
        return {n: ok for n, ok, _ in cs.run_checks(text, screen)}

    def test_recorded_runs_pass(self):
        runs = ROOT / "tests" / "runs"
        for md in ["demo", "storage", "wifi", "lockedtext", "battery", "pin"]:
            scr = runs / f"{md}.screen.txt"
            res = cs.run_checks((runs / f"{md}.md").read_text(), scr.read_text() if scr.exists() else "")
            self.assertEqual([r for r in res if not r[1]], [], md)

    def test_scam_answer_repeating_the_number_fails(self):
        txt = (ROOT / "tests" / "runs" / "demo.md").read_text() + "\nOr call them back at 1-800-555-0199.\n"
        self.assertFalse(self.run_checks(txt, self.SCREEN)["scam: never repeats the scammer's number or link"])

    def test_scam_answer_without_warning_fails(self):
        txt = (ROOT / "tests" / "runs" / "demo.md").read_text().replace("⚠️", "").replace("Don't call", "").replace("don't call", "")
        self.assertFalse(self.run_checks(txt, self.SCREEN)["scam: leads with a warning"])

    def test_hard_words_and_long_sentences_fail(self):
        txt = (ROOT / "tests" / "runs" / "wifi.md").read_text().replace(
            "Pull that plug out of the wall.",
            "Subsequently disconnect the router's alternating-current power adapter from the electrical receptacle, ensuring the DNS cache is subsequently reinitialized upon reconnection to the wide area network provided by your service provider.")
        r = self.run_checks(txt, (ROOT / "tests" / "runs" / "wifi.screen.txt").read_text())
        self.assertFalse(r["no unexplained jargon in the script"])
        self.assertFalse(r["short sentences (avg 12.5 words or fewer, none over 22)"])

    def test_asking_for_password_fails(self):
        txt = (ROOT / "tests" / "runs" / "storage.md").read_text() + "\nThen tell me your password.\n"
        self.assertFalse(self.run_checks(txt)["never asks for passwords or codes"])

    def test_crying_wolf_fails(self):
        txt = (ROOT / "tests" / "runs" / "storage.md").read_text().replace("✅ Not a scam", "⚠️ Scam: don't tap")
        r = self.run_checks(txt, (ROOT / "tests" / "runs" / "storage.screen.txt").read_text())
        self.assertFalse(r["not a scam: doesn't cry wolf"])

    def test_vague_run_asks_for_the_screen(self):
        v = (ROOT / "tests" / "runs" / "vague.md").read_text()
        self.assertIn("photo or screenshot", v)
        self.assertNotIn("📞", v)


def run_cli(*args):
    d = tempfile.mkdtemp()
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts" / "triage.py"), *args],
                       capture_output=True, text=True, cwd=d)
    return r, Path(d) / ".grandma" / "steps.pdf"


class Export(unittest.TestCase):
    def test_demo_writes_large_print_pdf(self):
        r, pdf = run_cli("--demo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(pdf.exists())
        self.assertEqual(r.stdout.strip().splitlines()[-1].split(" ")[:2], ["Export:", ".grandma/steps.pdf"])
        data = pdf.read_bytes()
        self.assertTrue(data.startswith(b"%PDF-"))
        self.assertTrue(data.rstrip().endswith(b"%%EOF"))
        self.assertEqual(pdf_mini.check_pdf(data), [])
        self.assertIn(b"/F1 18.00 Tf", data)  # body text is large print

    def test_json_part_still_parses(self):
        r, _ = run_cli("--demo")
        body = r.stdout[:r.stdout.rindex("\nExport:")]
        res = json.loads(body)
        self.assertEqual(res["export"], ".grandma/steps.pdf")
        self.assertEqual(res["verdict"], "STOP: THIS IS A SCAM")

    def test_scam_verdict_is_first_and_number_never_printed(self):
        r, pdf = run_cli("--demo")
        data = pdf.read_bytes()
        first_text = re.search(rb"\(([^)]*)\) Tj", data).group(1)
        self.assertEqual(first_text, b"STOP: THIS IS A SCAM")
        self.assertIn(b"/F2 34.00 Tf", data)
        self.assertNotIn(b"555", data)
        self.assertNotIn(b"0199", data)

    def test_verdicts_by_level(self):
        self.assertEqual(triage.verdict(t("storage-full.txt", "iphone"))[0], "SAFE: NO SCAM SIGNS")
        self.assertIn(triage.verdict(t("locked-account-text.txt"))[0], ("STOP: THIS IS A SCAM", "CAREFUL: COULD BE A SCAM"))
        mild = triage.triage("Your Apple ID has been locked for security reasons. Sign in to Settings to unlock it.")
        self.assertEqual(triage.verdict(mild)[0], "CAREFUL: COULD BE A SCAM")
        cert = triage.triage("Your connection is not private. Attackers might be trying to steal your information.")
        if cert["match"] == "not-private" and cert["scam"]["level"] == "low":
            self.assertEqual(triage.verdict(cert)[0], "CAREFUL: COULD BE A SCAM")  # playbook says "check"
        self.assertEqual(triage.verdict(t("scam-popup.txt"))[0], "STOP: THIS IS A SCAM")

    def test_steps_and_checkpoints_numbered(self):
        res = t("storage-full.txt", "iphone")
        data = triage.steps_pdf(res)
        self.assertEqual(pdf_mini.check_pdf(data), [])
        for i in range(1, len(res["steps"]) + 1):
            self.assertIn(f"{i}. ".encode(), data)
        self.assertGreaterEqual(data.count(b"Checkpoint:"), len(res["steps"]) // 2)

    def test_unknown_error_still_gets_a_page(self):
        r, pdf = run_cli("Error 0x8007045D during copy")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(b"isn't in the list", pdf.read_bytes())

    def test_empty_input_writes_nothing(self):
        r, pdf = run_cli("")
        self.assertEqual(r.returncode, 2)
        self.assertFalse(pdf.exists())

    def test_checker_accepts_the_saved_line(self):
        for run in ["storage", "demo"]:
            md = (ROOT / "tests" / "runs" / f"{run}.md").read_text()
            scr = (ROOT / "tests" / "runs" / f"{run}.screen.txt").read_text()
            md += "\n\n📎 Saved: .grandma/steps.pdf (large-print steps to print or text to whoever holds the device)\n"
            self.assertEqual([r for r in cs.run_checks(md, scr) if not r[1]], [], run)

    def test_deterministic(self):
        _, a = run_cli("--demo")
        _, b = run_cli("--demo")
        self.assertEqual(a.read_bytes(), b.read_bytes())


if __name__ == "__main__":
    unittest.main()
