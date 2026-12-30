#!/usr/bin/env python3
"""Local-only personalized PDF preparation. No printer calls or network access."""
import io
import json
import math
import os
import re
from pathlib import Path


class PersonalizeError(Exception):
    """Safe error messages: never include student names or manifest contents."""


def load_recipients(path, expected_class):
    """Read a local UTF-8 manifest; reject ambiguous, mixed or duplicate recipients."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        raise PersonalizeError("無法讀取本機名單 JSON") from None
    people = data.get("recipients") if isinstance(data, dict) else None
    if not isinstance(people, list) or not people:
        raise PersonalizeError("名單必須有非空 recipients 陣列")
    result, seen = [], set()
    expected_class = str(expected_class or "").upper()
    for row in people:
        if not isinstance(row, dict):
            raise PersonalizeError("名單格式錯誤")
        cls = str(row.get("class", "")).strip().upper()
        number = row.get("number")
        name = row.get("name")
        if isinstance(number, str) and re.fullmatch(r"[0-9]+", number):
            number = int(number)
        if (not re.fullmatch(r"[1-6][A-Z]", cls) or cls != expected_class or
                not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 999 or
                not isinstance(name, str) or not name.strip() or len(name.strip()) > 80 or
                any(ord(ch) < 32 or ord(ch) == 127 for ch in name)):
            raise PersonalizeError("名單存在班別、學號或姓名格式錯誤；未列印")
        if (cls, number) in seen:
            raise PersonalizeError("名單有重複班別學號；未列印")
        seen.add((cls, number))
        result.append({"class": cls, "number": number, "name": name.strip()})
    return result


def _label(person):
    return "班別：%s    學號：%s    姓名：%s" % (person["class"], person["number"], person["name"])


def _font(labels, font_path=None):
    """Use an installed embeddable TrueType font, not a non-embedded CID fallback."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    import uuid
    fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    candidates = [Path(font_path)] if font_path else [
        fonts / "msjh.ttc", fonts / "mingliu.ttc", fonts / "NotoSansHK-VF.ttf",
        fonts / "NotoSansTC-VF.ttf"]
    chars = set("".join(labels))
    for path in candidates:
        if not path.is_file():
            continue
        try:
            key = "MaryknollEmbedded_" + uuid.uuid4().hex
            font = TTFont(key, str(path), subfontIndex=0)
            if any(not font.face.charToGlyph.get(ord(ch)) for ch in chars):
                continue
            pdfmetrics.registerFont(font)
            return key
        except Exception:
            continue
    raise PersonalizeError("找不到可嵌入並完整顯示名單文字的中文字型；未列印")


def _blank(image, box, width, height):
    """Conservative raster check, including drawings, not just extracted text."""
    x, y, w, h = box
    if x < 0 or y < 0 or w <= 0 or h < 14 or x + w > width or y + h > height:
        return False
    iw, ih = image.size
    area = image.crop((math.floor(x * iw / width), math.floor(y * ih / height),
                       math.ceil((x + w) * iw / width), math.ceil((y + h) * ih / height)))
    return area.convert("L").getextrema()[0] >= 245


def _overlay(width, height, box, label, font):
    from pypdf import PdfReader
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen.canvas import Canvas
    x, y, w, h = box
    size = min(11, h - 4)
    while size >= 8 and stringWidth(label, font, size) > w - 4:
        size -= 0.5
    if size < 8:
        raise PersonalizeError("姓名文字太長或空間不足；未列印")
    stream = io.BytesIO()
    canvas = Canvas(stream, pagesize=(width, height))
    canvas.setFont(font, size)
    canvas.drawString(x + 2, height - y - (h + size) / 2 + 2, label)
    canvas.showPage()
    canvas.save()
    stream.seek(0)
    return PdfReader(stream).pages[0]


def build_jobs(source, recipients, output_dir, print_type="a4", sides="duplex",
               font_path=None, stamp_box=None):
    """Return one A4 PDF (duplex separated) or one isolated PDF per booklet.
    stamp_box: optional [x,y,width,height] in points from visible page top-left,
    selected only after inspection; use it only if the raster crop is empty.
    """
    try:
        from pypdf import PdfReader, PdfWriter, PageObject, Transformation
        from reportlab.pdfbase.pdfmetrics import stringWidth
        import pypdfium2 as pdfium
    except ImportError:
        raise PersonalizeError("缺少 pypdf、reportlab 或 pypdfium2；未列印") from None
    if print_type not in ("a4", "booklet") or sides not in ("simplex", "duplex"):
        raise PersonalizeError("列印類型或單雙面設定錯誤")
    if not recipients or not isinstance(recipients, list):
        raise PersonalizeError("沒有已確認欠交名單；未列印")
    if stamp_box is not None and (len(stamp_box) != 4 or
            any(not isinstance(v, (int, float)) or not math.isfinite(v) for v in stamp_box)):
        raise PersonalizeError("stamp_box 必須為四個有限數值")
    labels = [_label(person) for person in recipients]
    font = _font(labels, font_path)
    source = Path(source)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise PersonalizeError("輸出資料夾必須是空的新資料夾；不覆寫檔案")
    try:
        reader = PdfReader(source)
        if reader.is_encrypted or not reader.pages:
            raise PersonalizeError("PDF 加密或沒有頁面；未列印")
        render_doc = pdfium.PdfDocument(str(source))
    except PersonalizeError:
        raise
    except Exception:
        raise PersonalizeError("無法開啟來源 PDF；未列印") from None
    pages, outputs = [], []
    try:
        for ix, page in enumerate(reader.pages):
            # Try the existing verified blank name field first, then a blank top strip.
            # Render original visible page before normalizing PDF rotation.
            bitmap = render_doc[ix].render(scale=1)
            image = bitmap.to_pil().copy()
            bitmap.close()
            if page.rotation:
                page.transfer_rotation_to_content()
            crop = page.cropbox
            x0, y0 = float(crop.left), float(crop.bottom)
            width, height = float(crop.width), float(crop.height)
            if width < 120 or height < 100:
                raise PersonalizeError("來源 PDF 頁面過小；未列印")
            top = (20.0, 14.0, width - 40.0, 18.0)
            def fits(box):
                return (_blank(image, box, width, height) and
                        all(stringWidth(label, font, 8) <= box[2] - 4 for label in labels))
            chosen = tuple(stamp_box) if stamp_box is not None and fits(tuple(stamp_box)) else None
            if chosen is None and fits(top):
                chosen = top
            # When occupied, reserve a 38pt strip (same paper size); scale content
            # proportionately into the remaining area with no cropped questions.
            band = 0.0 if chosen is not None else 38.0
            box = chosen or top
            scale = (height - band) / height
            transform = (Transformation().translate(-x0, -y0).scale(scale)
                         .translate((width - width * scale) / 2, 0))
            pages.append((page, width, height, transform, box))
            image.close()
        def add_student(writer, label):
            for original, w, h, transform, box in pages:
                page = PageObject.create_blank_page(width=w, height=h)
                page.merge_transformed_page(original, transform, expand=False)
                page.merge_page(_overlay(w, h, box, label, font))
                writer.add_page(page)
        def save(writer, order):
            import uuid
            path = output / ("personalized-%s-%03d.pdf" % (uuid.uuid4().hex[:12], order))
            writer.add_metadata({"/Title": "Personalized homework"})
            with path.open("xb") as stream:
                writer.write(stream)
            outputs.append(path)
        if print_type == "booklet":
            for order, label in enumerate(labels, 1):
                writer = PdfWriter()
                add_student(writer, label)
                save(writer, order)
        else:
            writer = PdfWriter()
            for order, label in enumerate(labels, 1):
                add_student(writer, label)
                # Next student's first page must start on the front of a new sheet.
                if sides == "duplex" and len(pages) % 2 and order < len(labels):
                    writer.add_blank_page(width=pages[-1][1], height=pages[-1][2])
            save(writer, 1)
    except PersonalizeError:
        raise
    except Exception:
        raise PersonalizeError("無法安全產生完整個人化 PDF；未列印") from None
    finally:
        render_doc.close()
    return outputs
