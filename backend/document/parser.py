import os
import io
import re
import shutil
from typing import List, Dict, Any, Tuple
from backend.models.schemas import TokenLocation
from ml.layout.layout_analyzer import LayoutAnalyzer

MIN_CHARS = 80


class ResumeParseError(ValueError):
    """Raised when a document cannot be turned into readable text. Never replaced by fake data."""


def _configure_tesseract():
    try:
        import pytesseract
    except Exception:
        return None
    cmd = os.getenv("TESSERACT_CMD")
    if not cmd and not shutil.which("tesseract"):
        for c in (r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
                  "/usr/local/bin/tesseract", "/opt/homebrew/bin/tesseract"):
            if os.path.exists(c):
                cmd = c
                break
    if cmd:
        pytesseract.pytesseract.tesseract_cmd = cmd
    try:
        pytesseract.get_tesseract_version()
        return pytesseract
    except Exception:
        return None


def _score_text(t: str) -> int:
    return len(re.findall(r"[A-Za-z]{3,}", t))


def _preprocess_ocr_image(img):
    from PIL import ImageOps, ImageFilter
    g = ImageOps.autocontrast(ImageOps.grayscale(img))
    scale = min(4.0, max(1.0, 2400.0 / max(1, g.size[0])))
    if scale > 1.05:
        g = g.resize((int(g.size[0] * scale), int(g.size[1] * scale)))
    return g.filter(ImageFilter.SHARPEN)


def _find_best_psm_data(tess, g):
    best = None
    for psm in (3, 6):
        try:
            data = tess.image_to_data(g, config=f"--psm {psm}", output_type=tess.Output.DICT)
        except Exception:
            continue
        words = [t.strip() for t in data["text"] if t.strip()]
        sc = _score_text(" ".join(words))
        if best is None or sc > best[0]:
            best = (sc, data)
    return best[1] if best else None


def _extract_ocr_tokens(data, W, H) -> Tuple[str, List[TokenLocation], float]:
    lines: Dict[Tuple[int, int, int], List[str]] = {}
    tokens: List[TokenLocation] = []
    confs = []
    for i, raw_t in enumerate(data["text"]):
        t = raw_t.strip()
        if not t:
            continue
        conf = float(data["conf"][i])
        if conf < 0:
            continue
        confs.append(conf)
        key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
        lines.setdefault(key, []).append(t)
        x, y, w, h = data["left"][i], data["top"][i], data["width"][i], data["height"][i]
        tokens.append(LayoutAnalyzer.construct_token(t, 1, LayoutAnalyzer.normalize_box(x, y, x + w, y + h, W, H), max(0.05, conf / 100.0)))
    text = "\n".join(" ".join(ws) for _, ws in sorted(lines.items()))
    mean_conf = (sum(confs) / len(confs) / 100.0) if confs else 0.0
    return text, tokens, mean_conf


def ocr_image(img) -> Tuple[str, List[TokenLocation], float]:
    """OCR with pre-processing (grayscale, upscale, contrast). Returns text, tokens, mean confidence."""
    tess = _configure_tesseract()
    if tess is None:
        raise ResumeParseError(
            "This file is a scan/image and needs OCR, but the Tesseract OCR engine is not installed. "
            "Install it (Windows: https://github.com/UB-Mannheim/tesseract/wiki) and restart the backend, "
            "or upload a text-based PDF / DOCX instead.")
    g = _preprocess_ocr_image(img)
    data = _find_best_psm_data(tess, g)
    if data is None:
        raise ResumeParseError("OCR failed to run on this document.")
    return _extract_ocr_tokens(data, g.size[0], g.size[1])


def _parse_pdf_fitz_page(page, page_num):
    txt = page.get_text("text", sort=True) or ""
    if len(txt.strip()) >= 40:
        w, h = page.rect.width or 612.0, page.rect.height or 792.0
        tokens = [
            LayoutAnalyzer.construct_token(wd[4], page_num, LayoutAnalyzer.normalize_box(wd[0], wd[1], wd[2], wd[3], w, h), 0.98)
            for wd in page.get_text("words")
        ]
        return txt, tokens, None, False
    from PIL import Image
    pix = page.get_pixmap(dpi=300)
    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    t, tk, c = ocr_image(img)
    for x in tk:
        x.page = page_num
    return t, tk, c, True


def _extract_docx_table_rows(tables) -> List[str]:
    parts = []
    for table in tables:
        for row in table.rows:
            seen, cells = set(), []
            for c in row.cells:
                t = c.text.strip()
                if t and t not in seen:
                    seen.add(t)
                    cells.append(t)
            if cells:
                parts.append(" | ".join(cells))
    return parts


def _parse_pdf_fitz(file_path: str):
    import fitz
    pages_text, tokens, confs = [], [], []
    used_ocr = False
    doc = fitz.open(file_path)
    for page_num, page in enumerate(doc, start=1):
        t, tk, c, was_ocr = _parse_pdf_fitz_page(page, page_num)
        pages_text.append(t)
        tokens.extend(tk)
        if was_ocr:
            used_ocr = True
            confs.append(c)
    doc.close()
    return pages_text, tokens, used_ocr, confs


def _parse_pdf_pypdf(file_path: str):
    import pypdf
    from PIL import Image
    reader = pypdf.PdfReader(file_path)
    pages_text, tokens, confs = [], [], []
    used_ocr = False
    for page_num, page in enumerate(reader.pages, start=1):
        txt = page.extract_text() or ""
        if len(txt.strip()) >= 40:
            pages_text.append(txt)
            tokens.extend(DocumentParser._tokenize_raw_text(txt, page_num)[1])
        else:
            page_txt = ""
            for im in page.images:
                t, tk, c = ocr_image(Image.open(io.BytesIO(im.data)).convert("RGB"))
                for x in tk:
                    x.page = page_num
                page_txt += t + "\n"
                tokens.extend(tk)
                confs.append(c)
                used_ocr = True
            pages_text.append(page_txt)
    return pages_text, tokens, used_ocr, confs


class DocumentParser:
    """PDF (text or scanned), DOCX, images (OCR) and plain text. Raises ResumeParseError instead of inventing content."""

    @staticmethod
    def parse_document(file_path: str) -> Tuple[str, List[TokenLocation]]:
        text, tokens, _ = DocumentParser.parse_document_ex(file_path)
        return text, tokens

    @staticmethod
    def parse_document_ex(file_path: str) -> Tuple[str, List[TokenLocation], Dict[str, Any]]:
        ext = os.path.splitext(file_path)[1].lower()
        dispatch = {
            ".pdf": DocumentParser._parse_pdf,
            ".docx": DocumentParser._parse_docx,
            ".png": DocumentParser._parse_image,
            ".jpg": DocumentParser._parse_image,
            ".jpeg": DocumentParser._parse_image,
            ".bmp": DocumentParser._parse_image,
            ".tif": DocumentParser._parse_image,
            ".tiff": DocumentParser._parse_image,
            ".webp": DocumentParser._parse_image,
            ".txt": DocumentParser._parse_text_file,
            ".md": DocumentParser._parse_text_file,
            ".rtf": DocumentParser._parse_text_file,
            "": DocumentParser._parse_text_file,
        }
        handler = dispatch.get(ext)
        if not handler:
            raise ResumeParseError(f"Unsupported file type '{ext}'. Upload PDF, DOCX, PNG/JPG or TXT.")
        text, tokens, meta = handler(file_path)
        ocr = meta.get("method") == "ocr"
        min_chars = MIN_CHARS if ocr else 20
        min_words = 15 if ocr else 4
        if len(text.strip()) < min_chars or _score_text(text) < min_words:
            extra = " (the scan resolution looks too low for OCR)" if ocr else ""
            raise ResumeParseError(f"We could only read a very small amount of text from this file{extra}. Please upload a higher-resolution scan, or a text-based PDF / DOCX.")
        return text, tokens, meta

    # ------------------------------------------------------------------ PDF
    @staticmethod
    def _parse_pdf(file_path: str):
        try:
            pages_text, tokens, used_ocr, confs = _parse_pdf_fitz(file_path)
        except ImportError:
            pages_text, tokens, used_ocr, confs = _parse_pdf_pypdf(file_path)
        except ResumeParseError:
            raise
        except Exception as e:
            raise ResumeParseError(f"The PDF could not be opened ({e.__class__.__name__}). It may be corrupted or password-protected.")
        meta = {"method": "ocr" if used_ocr else "pdf-text", "pages": len(pages_text),
                "ocr_confidence": round(sum(confs) / len(confs), 2) if confs else None}
        return "\n".join(pages_text), tokens, meta

    # ----------------------------------------------------------------- DOCX
    @staticmethod
    def _parse_docx(file_path: str):
        try:
            import docx
            d = docx.Document(file_path)
        except Exception as e:
            raise ResumeParseError(f"The DOCX file could not be opened ({e.__class__.__name__}).")
        parts = [p.text for p in d.paragraphs if p.text.strip()]
        parts.extend(_extract_docx_table_rows(d.tables))
        for sec in d.sections:
            for p in list(sec.header.paragraphs) + list(sec.footer.paragraphs):
                if p.text.strip():
                    parts.append(p.text)
        text = "\n".join(parts)
        t, tokens = DocumentParser._tokenize_raw_text(text)
        return t, tokens, {"method": "docx-text", "pages": 1, "ocr_confidence": None}

    # ---------------------------------------------------------------- IMAGE
    @staticmethod
    def _parse_image(file_path: str):
        from PIL import Image
        try:
            img = Image.open(file_path).convert("RGB")
        except Exception:
            raise ResumeParseError("The image could not be opened.")
        text, tokens, conf = ocr_image(img)
        return text, tokens, {"method": "ocr", "pages": 1, "ocr_confidence": round(conf, 2)}

    @staticmethod
    def _parse_text_file(file_path: str):
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            raw = f.read()
        t, tokens = DocumentParser._tokenize_raw_text(raw)
        return t, tokens, {"method": "plain-text", "pages": 1, "ocr_confidence": None}

    @staticmethod
    def _tokenize_raw_text(raw_text: str, page: int = 1) -> Tuple[str, List[TokenLocation]]:
        """Line/column based pseudo-coordinates for sources without real geometry (DOCX / TXT)."""
        tokens: List[TokenLocation] = []
        lines = raw_text.split("\n")
        total = max(1, len(lines))
        for l_num, line in enumerate(lines, start=1):
            ws = line.split()
            n = max(1, len(ws))
            for w_num, word in enumerate(ws):
                tokens.append(TokenLocation(text=word, page=page, x=round((w_num / n) * 0.9, 4), y=round((l_num / total) * 0.95, 4),
                                            width=0.08, height=round(0.9 / total, 4), confidence=0.92))
        return raw_text, tokens
