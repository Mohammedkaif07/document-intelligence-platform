"""
ingestion/pdf_loader.py
Extracts text from PDF using PyMuPDF.
"""

import fitz
from utils.logger import logger


def load_pdf(file) -> dict:
    try:
        data = file.read() if hasattr(file, "read") else open(file, "rb").read()
        doc  = fitz.open(stream=data, filetype="pdf")

        page_texts = [page.get_text("text") for page in doc]
        full_text  = "\n".join(page_texts)

        logger.info(f"PDF loaded: {len(page_texts)} pages, {len(full_text)} chars")
        return {
            "pages":      len(page_texts),
            "full_text":  full_text,
            "page_texts": page_texts,
        }
    except Exception as e:
        logger.error(f"PDF load failed: {e}")
        raise
