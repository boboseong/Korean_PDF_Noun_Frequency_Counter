"""PDF text extraction utilities using pdfminer.six."""
from __future__ import annotations

import logging
from pathlib import Path

from pdfminer.high_level import extract_text
from pdfminer.pdfdocument import PDFTextExtractionNotAllowed
from pdfminer.pdfparser import PDFSyntaxError


class PDFMinerExtractor:
    """Simple wrapper around pdfminer to extract text from PDF files."""

    def __init__(self, skip_encrypted: bool = True) -> None:
        self.skip_encrypted = skip_encrypted
        self.logger = logging.getLogger(__name__)

    def extract(self, path: Path) -> str | None:
        """Extract text, returning ``None`` when the file should be skipped."""
        try:
            text = extract_text(str(path))
        except PDFTextExtractionNotAllowed:
            if self.skip_encrypted:
                self.logger.warning("Skipping encrypted PDF: %s", path)
                return None
            raise
        except (PDFSyntaxError, FileNotFoundError) as exc:
            self.logger.warning("Skipping unreadable PDF %s: %s", path, exc)
            return None
        return text or ""
