"""
ingestion/cleaner.py
Cleans raw extracted PDF text.
"""

import re
from utils.logger import logger


def clean_text(raw: str) -> str:
    text = re.sub(r'[^\x09\x0A\x0D\x20-\x7E\u00A0-\uFFFF]', ' ', raw)
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    lines = [line.strip() for line in text.splitlines()]
    text  = "\n".join(lines).strip()
    logger.debug(f"Cleaned: {len(raw)} → {len(text)} chars")
    return text
