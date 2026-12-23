import json, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import triage  # noqa: E402
import check_script as cs  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
