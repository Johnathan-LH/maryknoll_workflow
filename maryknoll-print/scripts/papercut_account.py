"""Offline PaperCut shared-account verification; never capture document contents."""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from PIL import Image, ImageOps

BASE = (448, 327)
CACHE_FILE = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "maryknoll-print" / "account-fingerprints.json"


def normalize(text):
    return re.sub(r"\s+", "", str(text or "")).replace("\\", "/").casefold()


def account_from_text(text, accounts):
    # Exact, never fuzzy: a single recognized account label only.
    lookup = {normalize(a): a for a in accounts}
    return lookup.get(normalize(text))


def navigation(current, target, accounts):
    target_index = accounts.index(target)
    if current in accounts:
        return "delta", target_index - accounts.index(current)
    # First dropdown entry is the placeholder; start from Home, not remembered selection.
    return "home", target_index + 1


def crop_scaled(image, box):
    width, height = image.size
    return image.crop(tuple(round(v * (width / BASE[0] if i % 2 == 0 else height / BASE[1]))
                            for i, v in enumerate(box)))


def account_crop(image):
    # Only the selected account text, excluding the dropdown button and the blue border.
    return crop_scaled(image, (130, 256, 405, 272)).convert("L")


def fingerprint(image):
    part = account_crop(image).point(lambda v: 0 if v < 175 else 255)
    bounds = ImageOps.invert(part).getbbox()
    if not bounds:
        return None
    part = part.crop(bounds)
    return hashlib.sha256(str(part.size).encode("ascii") + part.tobytes()).hexdigest()


def read_cache():
    try:
        data = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def cached_account(image, cache, accounts):
    label = cache.get(fingerprint(image))
    return label if label in accounts else None


def remember(image, account, accounts):
    key = fingerprint(image)
    if not key or account not in accounts:
        return
    try:
        cache = read_cache()
        previous = cache.get(key)
        if previous is not None and previous != account:
            # Never overwrite a conflicting visual match.
            return
        cache[key] = account
        CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps(cache, indent=2), encoding="utf-8")
    except OSError:
        pass


def recognize_account(image, accounts):
    """Fast exact local fingerprint; fall back to offline OCR of just account label.
    If OCR cannot read an exact unambiguous account, return None and fail closed.
    """
    hit = cached_account(image, read_cache(), accounts)
    if hit:
        return hit
    script = Path(__file__).with_name("ocr_account.ps1")
    try:
        crop = account_crop(image)
        bounds = ImageOps.invert(crop.point(lambda v: 0 if v < 175 else 255)).getbbox()
        if not bounds:
            return None
        # Leave a small border; larger crop preserves full long account labels.
        crop = crop.crop((max(0,bounds[0]-2), max(0,bounds[1]-2),
                          min(crop.width,bounds[2]+2),min(crop.height,bounds[3]+2)))
        with tempfile.TemporaryDirectory(prefix="maryknoll-account-") as folder:
            paths = []
            for i, (scale, threshold) in enumerate(((2,175),(5,140),(4,175))):
                picture = ImageOps.autocontrast(crop).resize(
                    (crop.width * scale, crop.height * scale), Image.Resampling.LANCZOS)
                picture = picture.point(lambda v: 0 if v < threshold else 255)
                picture = ImageOps.expand(picture, border=15, fill=255)
                path = Path(folder) / ("%d.png" % i)
                picture.save(path)
                paths.append(str(path))
            output = subprocess.run(
                ["powershell.exe","-NoProfile","-NonInteractive","-File",str(script),*paths],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=7,
                encoding="utf-8", errors="replace", creationflags=subprocess.CREATE_NO_WINDOW)
        matches = {a for line in output.stdout.splitlines()
                   if (a := account_from_text(line, accounts))}
        if len(matches) == 1:
            hit = matches.pop()
            remember(image,hit,accounts)
            return hit
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None


def enabled_outline(image):
    """PaperCut active default button has a blue outline, not reliably a blue fill."""
    crop = crop_scaled(image.convert("RGB"), (315,289,376,317))
    pixels = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    blue = sum(1 for r,g,b in pixels if b>150 and b-r>50 and b-g>15)
    return blue >= max(6, round(12 * image.width / BASE[0]))


def shared_selected(image):
    """Require the blue shared-account radio, not the personal-account radio."""
    def blue(box):
        area = crop_scaled(image.convert("RGB"), box)
        pixels = area.get_flattened_data() if hasattr(area, "get_flattened_data") else area.getdata()
        return sum(1 for r,g,b in pixels if b > 130 and b-r > 45)
    return blue((21,233,38,250)) >= 8 and blue((21,210,38,227)) < 8
