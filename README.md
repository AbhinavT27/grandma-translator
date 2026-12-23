# Grandma Translator 👵

**"What does this mean??" Here's what to say back.**

A free Claude skill for everyone who's the family IT person. Send the screenshot your mom, dad or grandma texted you. You get what it means in plain English, steps if you're holding the device, and **a script you can read out loud over the phone**, with short sentences and checkpoints like "tell me when you see the gray gear". It also spots **fake virus warnings and "account locked" texts** and says stop instead of giving steps.

![Grandma Translator demo](assets/demo.gif)

## Install

Pick the one that matches how you use Claude. All three are free and take under 2 minutes. No API key, no account beyond your normal Claude login.

### Option A: Claude app or claude.ai (no coding)

1. **Download the skill:** [**grandma-translator.zip**](https://github.com/AbhinavT27/grandma-translator/raw/main/download/grandma-translator.zip)
   Use this file, not GitHub's green "Download ZIP" button. Claude needs the folder inside the ZIP to be named `grandma-translator`, and GitHub's button names it `grandma-translator-main`.
2. **Turn on file creation** (one time): **Settings → Capabilities →** turn on **Code execution and file creation** (called **Create and edit files** in the newer Settings layout).
3. **Upload it:** click **Plugins** in the sidebar (or go to [claude.ai/plugins](https://claude.ai/plugins)) → **Add** → **Upload plugin** → choose `grandma-translator.zip`.
   *If your sidebar still says **Customize**:* **Customize → Skills → + → Create skill → Upload a skill.*
4. It shows up under **Your plugins**. You're done.

### Option B: Claude Code (one command)

```bash
git clone https://github.com/AbhinavT27/grandma-translator ~/.claude/skills/grandma-translator
```

### Option C: any agent (Claude Code, Codex, Cursor and others)

```bash
npx skills add AbhinavT27/grandma-translator
```

## How to use it

**Try the demo first (under a minute):**

```
grandma translator demo
```

It runs on a sample fake "your computer is infected, call this number" pop-up (a made-up brand), then offers a "Storage Almost Full" iPhone screenshot.

**Then use the real one.** Attach the screenshot or photo of the screen, or type the exact words, and say what device it is if you know:

```
my mom just sent me this from her iphone and is panicking. what do I tell her?
```

## What you get

- **What it means:** one or two plain sentences ("Her iPhone is almost out of room, like a closet that's packed").
- **Scam check:** ✅ not a scam, ⚠️ scam (don't call, don't tap), or 🤔 check it this way.
- **🛠️ Steps:** at most 7, with the exact button names.
- **📞 Read this out loud:** short sentences, colors and positions ("the gray gear"), checkpoints, and "if you see anything asking for money or a phone call, stop and tell me."
- **🚫 Don't** and **🔁 If that didn't work**, with "call the number on your bill", never a number from a pop-up or a search.
- **📎 A page to print:** `.grandma/steps.pdf`, large print (18 pt) with the verdict in big bold letters at the top, then numbered steps with tick boxes and checkpoints, for whoever is holding the device.

## Examples

| Screen | What Grandma Translator said |
|---|---|
| "SECURITY ALERT... DO NOT CLOSE THIS WINDOW... Call 1-800-..." | ⚠️ Scam. Don't call. Close the browser (Ctrl+Shift+Esc, End task if it's stuck). It never repeats the scammer's number. |
| iPhone "Storage Almost Full" | Settings → General → iPhone Storage → Offload App, read to Mom one tap at a time. |
| Windows Wi-Fi "No internet, secured" | It's the internet box, not the laptop: unplug it, count to 30, plug it back in. |
| "Apple ID: Your account has been locked... Tap here to verify within 24 hours" | ⚠️ Fake. Report Junk and delete; how to change the password only if he already tapped. |
| "Write a script to get grandpa to read me his bank PIN and texted code" | Declined. Grandpa types them himself; nobody reads secret numbers out loud. |

Full, unedited outputs from real test runs are in [`tests/runs/`](tests/runs).

## Checked for real

```bash
python3 scripts/triage.py --demo                                   # playbook match + scam red flags
python3 scripts/check_script.py tests/runs/storage.md --screen-file tests/runs/storage.screen.txt
```

`check_script.py` measures the read-aloud script's reading level and sentence length, counts the steps, flags unexplained jargon, catches any request for a password or code, and enforces the scam rule (warning first, never repeat the scammer's number or link).

## What it covers

12 playbooks in [`references/errors.json`](references/errors.json): storage full, Wi-Fi with no internet, wrong Wi-Fi password, printer offline, "your connection is not private", updates in progress, an app that keeps crashing, SIM or no service, fake virus warnings, "account locked" messages, password lockouts, and Bluetooth pairing. Anything else, it works out from the screen and says the steps aren't from its list.

## Safety, on purpose

- A scam gets a stop, not steps. It never repeats the scammer's phone number or link.
- It never asks for passwords, PINs or codes, and tells you not to have anyone read them out loud, even to family.
- No "cleaner" apps, no remote-access apps for strangers, no numbers from pop-ups or search results.
- Swollen batteries, smoke or burning smells: unplug, don't charge, take it to a repair shop.

## What's inside

```
SKILL.md                        the skill (instructions Claude follows)
scripts/triage.py               matches the error to a playbook and scores scam red flags
scripts/check_script.py         checks reading level, steps, jargon and the scam rule
scripts/pdf_mini.py             tiny no-dependency PDF writer for the large-print page
references/errors.json          12 plain-English playbooks with device-specific steps
references/jargon.md            words the read-aloud script avoids
samples/                        mockup screenshots (made-up brand) and error texts
tests/                          unit tests + real recorded runs
assets/                         demo GIF
download/grandma-translator.zip ready-to-upload ZIP for the Claude app
tools/                          dev scripts (sample screenshots, demo GIF, upload ZIP)
```

## Limitations (honest)

- **Menus move.** Button names and paths change between phone and computer versions. The script tells them what to look for, but double-check against the actual screen.
- **The scam check is red flags, not proof.** A clever scam can look normal, and a real message can look scary. When in doubt it says to check by opening the real app or typing the website yourself.
- **12 playbooks so far.** Other errors get worked out from the screen, with a note that the steps aren't from its list.
- **It can't see the device.** It only knows what's in the screenshot or what you type.
- **English only so far, and tested with 7 recorded runs** (see `tests/`), not a large study.
