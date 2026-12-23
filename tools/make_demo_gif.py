#!/usr/bin/env python3
"""Build assets/demo.gif from the real recorded runs (scam pop-up, then storage full). Needs Pillow."""
import re
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, PAD = 900, 560, 26
BG, INK, HEAD, RED, GREEN, MUTED = (250, 247, 240), (34, 32, 30), (120, 60, 40), (176, 40, 40), (36, 120, 70), (120, 114, 106)
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f, fb, fh, fs = (ImageFont.truetype(SANS, 17), ImageFont.truetype(BOLD, 17), ImageFont.truetype(BOLD, 24), ImageFont.truetype(SANS, 14))
PILL = "Grandma Translator  |  scary screen in, words she understands out"


def clean(s):
    s = re.sub(r"[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]", "", s)
    s = re.sub(r"^>\s?", "", s.strip())
    return s.replace("**", "").replace("`", "").replace("*", "").strip()


def text_frame(title, lines, foot="Sample mockups. Real runs of the skill."):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 46], fill=HEAD)
    d.text((PAD, 12), PILL, font=fb, fill=(255, 255, 255))
    d.text((PAD, 60), title, font=fh, fill=HEAD)
    y = 102
    for color, bold, text in lines:
        for i, part in enumerate(textwrap.wrap(clean(text), 84) or [""]):
            if y > H - 50:
                break
            d.text((PAD, y), part, font=fb if bold and i == 0 else f, fill=color)
            y += 22
        y += 3
    d.text((PAD, H - 28), foot, font=fs, fill=MUTED)
    return im


def image_frame(path, caption):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 46], fill=HEAD)
    d.text((PAD, 12), PILL, font=fb, fill=(255, 255, 255))
    shot = Image.open(path).convert("RGB")
    shot.thumbnail((W - 2 * PAD, H - 120))
    im.paste(shot, ((W - shot.width) // 2, 60))
    d.text((PAD, H - 34), caption, font=fb, fill=INK)
    return im


def script_lines(md, n):
    m = re.search(r"📞 Read this out loud\n(.*?)\n####", md, re.S)
    lines = [clean(l) for l in m.group(1).splitlines() if clean(l) and clean(l) != ">"]
    return lines[:n]


def main():
    demo = (ROOT / "tests" / "runs" / "demo.md").read_text()
    storage = (ROOT / "tests" / "runs" / "storage.md").read_text()
    frames, dur = [], []
    frames.append(image_frame(ROOT / "samples" / "scam-popup.png", "Grandpa: \"the computer says call this number??\"")); dur.append(3800)
    meaning = re.search(r"\*\*What it means:\*\*(.*)", demo).group(1)
    frames.append(text_frame("This is a scam. Don't call the number.",
                             [(RED, True, "Scam check: phone number, \"do not close this window\", fake infection claim")]
                             + [(INK, False, meaning)]
                             + [(GREEN, False, l) for l in script_lines(demo, 9)])); dur.append(7500)
    frames.append(image_frame(ROOT / "samples" / "storage-full.png", "Mom: \"what does this mean, am I broken\"")); dur.append(3200)
    frames.append(text_frame("Read this out loud (about 6 words a sentence)",
                             [(GREEN, False, l) for l in script_lines(storage, 15)])); dur.append(7500)
    out = ROOT / "assets" / "demo.gif"
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=dur, loop=0, optimize=True)
    frames[1].save(ROOT / "assets" / "demo-scam-frame.png")
    print(out, out.stat().st_size)


if __name__ == "__main__":
    main()
