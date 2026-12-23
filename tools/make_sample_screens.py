#!/usr/bin/env python3
"""Draw the sample error screenshots in samples/ (made-up mockups, no real brand logos). Needs Pillow."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(p, s):
    return ImageFont.truetype(p, s)


def storage():
    W, H = 590, 1100
    im = Image.new("RGB", (W, H), (60, 70, 95))
    d = ImageDraw.Draw(im)
    d.text((W // 2 - 50, 30), "9:41", font=font(BOLD, 34), fill="white")
    d.rounded_rectangle([70, 380, W - 70, 700], 28, fill=(242, 242, 246))
    d.text((W // 2, 440), "Storage Almost Full", font=font(BOLD, 30), fill="black", anchor="mm")
    d.text((W // 2, 500), "You can manage your storage", font=font(SANS, 24), fill="black", anchor="mm")
    d.text((W // 2, 535), "in Settings.", font=font(SANS, 24), fill="black", anchor="mm")
    d.line([70, 600, W - 70, 600], fill=(200, 200, 206), width=2)
    d.line([W // 2, 600, W // 2, 700], fill=(200, 200, 206), width=2)
    d.text((W // 4 + 18, 650), "Close", font=font(SANS, 26), fill=(10, 100, 230), anchor="mm")
    d.text((3 * W // 4 - 18, 650), "Settings", font=font(BOLD, 26), fill=(10, 100, 230), anchor="mm")
    d.text((W // 2, H - 40), "sample mockup", font=font(SANS, 18), fill=(170, 175, 190), anchor="mm")
    im.save(ROOT / "samples" / "storage-full.png")


def scam():
    W, H = 1100, 680
    im = Image.new("RGB", (W, H), (235, 235, 235))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 44], fill=(210, 210, 214))
    d.rounded_rectangle([120, 8, W - 120, 36], 12, fill="white")
    d.text((140, 13), "http://pc-security-alert.example/warning", font=font(SANS, 16), fill=(90, 90, 90))
    d.rectangle([0, 44, W, H], fill=(16, 72, 160))
    d.rectangle([170, 110, W - 170, 600], fill="white", outline=(200, 30, 30), width=6)
    d.text((W // 2, 150), "PC Security Center", font=font(BOLD, 30), fill=(16, 72, 160), anchor="mm")
    d.text((W // 2, 205), "** SECURITY ALERT **", font=font(BOLD, 34), fill=(200, 30, 30), anchor="mm")
    lines = ["Your computer has been infected with a Trojan spyware.",
             "Your personal data, banking passwords and photos are at risk.",
             "DO NOT CLOSE THIS WINDOW or restart your computer.",
             "Doing so will lock your files.",
             "Call PC Security Support immediately:"]
    y = 260
    for l in lines:
        d.text((W // 2, y), l, font=font(SANS, 22), fill="black", anchor="mm"); y += 38
    d.text((W // 2, y + 22), "1-800-555-0199 (Toll Free)", font=font(BOLD, 36), fill=(200, 30, 30), anchor="mm")
    d.text((W // 2, H - 25), "sample mockup of a fake warning (made-up brand)", font=font(SANS, 16), fill=(200, 210, 235), anchor="mm")
    im.save(ROOT / "samples" / "scam-popup.png")


def wifi():
    W, H = 760, 520
    im = Image.new("RGB", (W, H), (40, 44, 52))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([200, 40, W - 40, 470], 14, fill=(246, 246, 248))
    d.text((230, 70), "Wi-Fi", font=font(BOLD, 24), fill="black")
    d.rounded_rectangle([225, 120, W - 65, 220], 10, fill=(226, 236, 250))
    d.text((250, 135), "Home-WiFi-5G", font=font(BOLD, 22), fill="black")
    d.text((250, 172), "No internet, secured", font=font(SANS, 20), fill=(90, 90, 90))
    d.text((250, 250), "Neighbors_Net", font=font(SANS, 20), fill="black")
    d.text((250, 290), "Secured", font=font(SANS, 18), fill=(110, 110, 110))
    d.text((W // 2 + 80, H - 30), "sample mockup", font=font(SANS, 16), fill=(150, 150, 160), anchor="mm")
    im.save(ROOT / "samples" / "wifi-no-internet.png")


if __name__ == "__main__":
    storage(); scam(); wifi()
    print("drew samples/storage-full.png, scam-popup.png, wifi-no-internet.png")
