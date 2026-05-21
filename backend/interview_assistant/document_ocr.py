from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from typing import Any

import fitz
import numpy as np
from PIL import Image, ImageOps


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
PDF_EXTENSION = ".pdf"
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_PDF_PAGES = 12
PDF_ZOOM = 2.0


class DocumentParseError(Exception):
    pass


@dataclass(frozen=True)
class RenderedPage:
    page_number: int
    image: Image.Image


def parse_document_bytes(filename: str, content: bytes) -> dict[str, Any]:
    if not content:
        raise DocumentParseError("empty_file")
    if len(content) > MAX_UPLOAD_BYTES:
        raise DocumentParseError("file_too_large")

    suffix = Path(filename or "").suffix.lower()
    pages = _render_document_to_images(suffix, content)
    engine_name, ocr_page = _get_ocr_engine()

    page_results = []
    text_parts = []
    for page in pages:
        text = ocr_page(page.image).strip()
        page_results.append(
            {
                "page": page.page_number,
                "characters": len(text),
                "text": text,
            }
        )
        if text:
            text_parts.append(f"# Page {page.page_number}\n{text}")

    return {
        "filename": filename,
        "document_type": "pdf" if suffix == PDF_EXTENSION else "image",
        "engine": engine_name,
        "page_count": len(pages),
        "text": "\n\n".join(text_parts).strip(),
        "pages": page_results,
    }


def _render_document_to_images(suffix: str, content: bytes) -> list[RenderedPage]:
    if suffix == PDF_EXTENSION:
        return _render_pdf_to_images(content)
    if suffix in IMAGE_EXTENSIONS:
        return [RenderedPage(page_number=1, image=_open_image(content))]
    raise DocumentParseError("unsupported_file_type")


def _open_image(content: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(content))
        image = ImageOps.exif_transpose(image)
        return image.convert("RGB")
    except Exception as exc:
        raise DocumentParseError("invalid_image") from exc


def _render_pdf_to_images(content: bytes) -> list[RenderedPage]:
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentParseError("invalid_pdf") from exc

    try:
        if doc.page_count == 0:
            raise DocumentParseError("empty_pdf")
        if doc.page_count > MAX_PDF_PAGES:
            raise DocumentParseError("pdf_too_many_pages")

        matrix = fitz.Matrix(PDF_ZOOM, PDF_ZOOM)
        pages: list[RenderedPage] = []
        for index in range(doc.page_count):
            page = doc.load_page(index)
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            image = Image.open(BytesIO(pix.tobytes("png"))).convert("RGB")
            pages.append(RenderedPage(page_number=index + 1, image=image))
        return pages
    finally:
        doc.close()


@lru_cache(maxsize=1)
def _get_ocr_engine():
    rapidocr_engine = _try_init_rapidocr()
    if rapidocr_engine:
        return rapidocr_engine

    paddle_engine = _try_init_paddleocr()
    if paddle_engine:
        return paddle_engine

    raise DocumentParseError("ocr_engine_missing")


def _try_init_rapidocr():
    try:
        try:
            from rapidocr import RapidOCR
        except ImportError:
            from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        return None

    engine = RapidOCR()

    def ocr_page(image: Image.Image) -> str:
        result = engine(np.asarray(image))
        if hasattr(result, "txts"):
            return "\n".join(str(text) for text in (result.txts or []))
        rows = result[0] if isinstance(result, tuple) else result
        if not rows:
            return ""
        lines = []
        for row in rows:
            if len(row) >= 2 and isinstance(row[1], str):
                lines.append(row[1])
            elif len(row) >= 2 and isinstance(row[1], (list, tuple)) and row[1]:
                lines.append(str(row[1][0]))
        return "\n".join(lines)

    return "rapidocr", ocr_page


def _try_init_paddleocr():
    try:
        from paddleocr import PaddleOCR
    except ImportError:
        return None

    try:
        engine = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
    except TypeError:
        engine = PaddleOCR(use_angle_cls=True, lang="ch")

    def ocr_page(image: Image.Image) -> str:
        try:
            result = engine.ocr(np.asarray(image), cls=True)
        except TypeError:
            result = engine.ocr(np.asarray(image))
        lines = []
        for page_result in result or []:
            for item in page_result or []:
                if len(item) >= 2 and isinstance(item[1], (list, tuple)) and item[1]:
                    lines.append(str(item[1][0]))
        return "\n".join(lines)

    return "paddleocr", ocr_page
