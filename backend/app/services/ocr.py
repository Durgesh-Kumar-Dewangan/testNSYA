"""
file path in → raw extracted text out
"""
import os
from typing import Literal

def extract_text_from_file(file_path: str, file_type: Literal["pdf", "image", "text"]) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    if file_type == "text":
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    if file_type == "pdf":
        return _extract_from_pdf(file_path)

    if file_type == "image":
        return _extract_from_image(file_path)

    raise ValueError(f"Unsupported file_type: {file_type}")

def _extract_from_pdf(file_path: str) -> str:
    """Try text-layer first (PyMuPDF / pdfplumber), then tables (camelot), then OCR."""
    text_parts = []

    # 1. PyMuPDF (fast, good for text PDFs)
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        for page in doc:
            text_parts.append(page.get_text("text"))
        doc.close()
        joined = "\n".join(text_parts).strip()
        if len(joined) > 80:          # enough signal that it is not a pure scan
            return joined
    except Exception:
        pass

    # 2. pdfplumber (sometimes better layout)
    try:
        import pdfplumber
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                t = page.extract_text() or ""
                text_parts.append(t)
        joined = "\n".join(text_parts).strip()
        if len(joined) > 80:
            return joined
    except Exception:
        pass

    # 3. camelot for tables (optional, can be slow)
    try:
        import camelot
        tables = camelot.read_pdf(file_path, pages="all", flavor="lattice")
        for t in tables:
            text_parts.append(t.df.to_string())
        if text_parts:
            return "\n".join(text_parts)
    except Exception:
        pass

    # 4. Fallback: render pages → PaddleOCR
    return _ocr_pdf_pages(file_path)

def _ocr_pdf_pages(file_path: str) -> str:
    import fitz
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
    doc = fitz.open(file_path)
    all_text = []
    for page in doc:
        pix = page.get_pixmap(dpi=200)
        img_bytes = pix.tobytes("png")
        result = ocr.ocr(img_bytes, cls=True)
        if result and result[0]:
            page_text = "\n".join([line[1][0] for line in result[0]])
            all_text.append(page_text)
    doc.close()
    return "\n".join(all_text)

def _extract_from_image(file_path: str) -> str:
    from paddleocr import PaddleOCR
    ocr = PaddleOCR(use_angle_cls=True, lang="en", show_log=False)
    result = ocr.ocr(file_path, cls=True)
    if not result or not result[0]:
        return ""
    return "\n".join([line[1][0] for line in result[0]])