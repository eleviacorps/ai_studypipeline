#!/usr/bin/env python3
"""
Enhanced PDF text extraction for NCERT study assistant
Extracts text with improved accuracy, handles large PDFs, OCR for scanned pages
"""

import os
import re
import sys
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExtractedPage:
    """Represents a single page with extracted content"""
    page_number: int
    text: str
    has_images: bool = False
    is_scanned: bool = False
    confidence: float = 1.0


@dataclass
class ChapterStructure:
    """Structured representation of chapter content"""
    title: str = ""
    introduction: str = ""
    sections: List[Dict] = field(default_factory=list)
    formulas: List[str] = field(default_factory=list)
    key_definitions: List[str] = field(default_factory=list)
    summary: str = ""
    raw_text: str = ""


class PDFExtractor:
    """Enhanced PDF text extractor for educational content"""

    def __init__(self, max_chunk_size: int = 4000):
        """
        Initialize the PDF extractor

        Args:
            max_chunk_size: Maximum characters per chunk for large PDFs
        """
        self.max_chunk_size = max_chunk_size
        self.extractors_available = self._check_extractors()

    def _check_extractors(self) -> Dict[str, bool]:
        """Check which extraction libraries are available"""
        available = {
            'pymupdf': False,
            'pdfplumber': False,
            'pypdf2': False,
            'pdf2image': False,
            'pytesseract': False,
            'paddleocr': False
        }

        try:
            import fitz  # PyMuPDF
            available['pymupdf'] = True
        except ImportError:
            pass

        try:
            import pdfplumber
            available['pdfplumber'] = True
        except ImportError:
            pass

        try:
            import PyPDF2
            available['pypdf2'] = True
        except ImportError:
            pass

        try:
            from pdf2image import convert_from_path
            available['pdf2image'] = True
        except ImportError:
            pass

        try:
            import pytesseract
            available['pytesseract'] = True
        except ImportError:
            pass

        try:
            from paddleocr import PaddleOCR
            available['paddleocr'] = True
        except ImportError:
            pass

        return available

    def extract_text_from_pdf(self, pdf_path: str) -> ChapterStructure:
        """
        Extract text from PDF with highest accuracy available

        Args:
            pdf_path: Path to the PDF file

        Returns:
            ChapterStructure with extracted and organized content
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        # Try extractors in order of accuracy
        if self.extractors_available['pymupdf']:
            return self._extract_with_pymupdf(pdf_path)
        elif self.extractors_available['pdfplumber']:
            return self._extract_with_pdfplumber(pdf_path)
        elif self.extractors_available['pypdf2']:
            return self._extract_with_pypdf2(pdf_path)
        else:
            raise RuntimeError("No PDF extraction library available. Install PyMuPDF (recommended), pdfplumber, or PyPDF2.")

    def _extract_with_pymupdf(self, pdf_path: str) -> ChapterStructure:
        """Extract using PyMuPDF (most accurate)"""
        import fitz

        doc = fitz.open(pdf_path)
        pages: List[ExtractedPage] = []
        all_text_parts = []

        for page_num in range(len(doc)):
            page = doc[page_num]

            # Get text with positioning info
            text_dict = page.get_text("dict")
            text = self._extract_text_from_dict(text_dict)

            # Check if page might be scanned (low text, has images)
            images = page.get_images()
            is_scanned = len(text.strip()) < 100 and len(images) > 0

            if is_scanned and self.extractors_available['pytesseract']:
                # Try OCR
                text = self._ocr_page_with_pymupdf(page)
                is_scanned = True

            page_data = ExtractedPage(
                page_number=page_num + 1,
                text=text,
                has_images=len(images) > 0,
                is_scanned=is_scanned
            )
            pages.append(page_data)
            all_text_parts.append(text)

        doc.close()

        # Structure the extracted content
        raw_text = "\n\n".join(all_text_parts)
        return self._structure_content(raw_text, pages)

    def _extract_text_from_dict(self, text_dict: Dict) -> str:
        """Extract clean text from PyMuPDF text dictionary"""
        text_parts = []

        for block in text_dict.get("blocks", []):
            if "lines" in block:
                for line in block["lines"]:
                    line_text = ""
                    for span in line.get("spans", []):
                        line_text += span.get("text", "")
                    if line_text.strip():
                        text_parts.append(line_text)

        return "\n".join(text_parts)

    def _ocr_page_with_pymupdf(self, page) -> str:
        """OCR a page using PyMuPDF's built-in OCR or pytesseract"""
        try:
            # PyMuPDF 1.23+ has built-in OCR
            text = page.get_text("text")
            if len(text.strip()) > 50:
                return text

            # Fallback: render page and OCR
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better OCR
            from PIL import Image
            import io
            img = Image.open(io.BytesIO(pix.tobytes("png")))

            import pytesseract
            return pytesseract.image_to_string(img, lang='eng')
        except Exception as e:
            return f"[OCR failed: {str(e)[:50]}]"

    def _extract_with_pdfplumber(self, pdf_path: str) -> ChapterStructure:
        """Extract using pdfplumber (good for tables and layout)"""
        import pdfplumber

        pages: List[ExtractedPage] = []
        all_text_parts = []

        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                text = page.extract_text() or ""

                # Check for scanned page
                images = page.images
                is_scanned = len(text.strip()) < 100

                page_data = ExtractedPage(
                    page_number=page_num + 1,
                    text=text,
                    has_images=len(images) > 0,
                    is_scanned=is_scanned
                )
                pages.append(page_data)
                all_text_parts.append(text)

        raw_text = "\n\n".join(all_text_parts)
        return self._structure_content(raw_text, pages)

    def _extract_with_pypdf2(self, pdf_path: str) -> ChapterStructure:
        """Extract using PyPDF2 (fallback option)"""
        import PyPDF2

        pages: List[ExtractedPage] = []
        all_text_parts = []

        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)

            for page_num, page in enumerate(pdf_reader.pages):
                text = page.extract_text() or ""

                page_data = ExtractedPage(
                    page_number=page_num + 1,
                    text=text,
                    has_images=False,  # PyPDF2 doesn't detect images well
                    is_scanned=len(text.strip()) < 100
                )
                pages.append(page_data)
                all_text_parts.append(text)

        raw_text = "\n\n".join(all_text_parts)
        return self._structure_content(raw_text, pages)

    def _structure_content(self, raw_text: str, pages: List[ExtractedPage]) -> ChapterStructure:
        """
        Structure raw text into chapter components
        """
        structure = ChapterStructure(raw_text=raw_text)

        # Extract title (first significant line)
        lines = [l.strip() for l in raw_text.split('\n') if l.strip()]
        if lines:
            structure.title = lines[0][:200]

        # Find formulas (math expressions)
        structure.formulas = self._extract_formulas(raw_text)

        # Find definitions
        structure.key_definitions = self._extract_definitions(raw_text)

        # Identify sections by headers
        structure.sections = self._extract_sections(raw_text)

        # Extract summary (last section or explicit summary)
        structure.summary = self._extract_summary(raw_text)

        # Introduction is typically first paragraph after title
        structure.introduction = self._extract_introduction(raw_text)

        return structure

    def _extract_formulas(self, text: str) -> List[str]:
        """Extract mathematical formulas from text"""
        formulas = []

        # Pattern 1: F = ma, E = mc^2 style
        pattern1 = r'[A-Z][\s]*[=][\s]*[^=\n]{1,100}'
        matches1 = re.findall(pattern1, text)
        formulas.extend([m.strip() for m in matches1 if len(m) < 150])

        # Pattern 2: Fractions and complex expressions
        pattern2 = r'\$[^$]+\$|\\\([^)]+\\\)|\\\[[^\]]+\\\]'
        matches2 = re.findall(pattern2, text)
        formulas.extend(matches2)

        # Pattern 3: Equations with numbers and operators
        pattern3 = r'[\w\s]*[=][\s]*[\d\w\s\+\-\*\/\^\(\)\.]+'
        matches3 = re.findall(pattern3, text)
        formulas.extend([m.strip() for m in matches3 if 10 < len(m) < 100])

        # Remove duplicates and clean
        seen = set()
        unique_formulas = []
        for f in formulas:
            clean = f.replace('  ', ' ').strip()
            if clean not in seen and len(clean) > 5:
                seen.add(clean)
                unique_formulas.append(clean)

        return unique_formulas[:50]  # Limit to top 50

    def _extract_definitions(self, text: str) -> List[str]:
        """Extract definitions from text"""
        definitions = []

        # Common definition patterns
        patterns = [
            r'([A-Z][a-zA-Z\s]{2,30})\s+(?:is defined as|can be defined as|refers to|means|is a)\s+([^\.]+)',
            r'(?:Definition|Define)[\s:]+([A-Z][a-zA-Z\s]+)[-\:]\s*([^\n]+)',
            r'([A-Z][a-zA-Z\s]{3,25})[\s]*[:][\s]*([^\n]{10,200})'
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                term = match[0] if isinstance(match, tuple) else match
                definition = match[1] if isinstance(match, tuple) else ""
                full_def = f"{term.strip()}: {definition.strip()}" if definition else term.strip()
                if len(full_def) > 20:
                    definitions.append(full_def)

        return list(set(definitions))[:30]

    def _extract_sections(self, text: str) -> List[Dict]:
        """
        Extract sections by identifying headers
        """
        sections = []

        # Pattern for section headers (numbered or titled)
        header_pattern = r'(?:^|\n)(?:\d+\.\d*\s+|\d+\s+[A-Z]|[A-Z][A-Z\s]{3,40}|\d+[\.\)][\s]+[A-Z])([^\n]+)'

        matches = list(re.finditer(header_pattern, text))

        for i, match in enumerate(matches):
            title = match.group(0).strip()
            start = match.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            content = text[start:end].strip()

            if len(content) > 50:  # Only substantial sections
                sections.append({
                    'title': title[:100],
                    'content': content[:2000]  # Limit section size
                })

        return sections

    def _extract_summary(self, text: str) -> str:
        """Extract summary section or create from last part"""
        # Look for explicit summary
        summary_patterns = [
            r'(?:Summary|SUMMARY|Conclusion|CONCLUSION|Key Points|KEY POINTS)[\s:]*([^]+?)(?=\n\n|\Z)',
        ]

        for pattern in summary_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()[:1000]

        # Fallback: last 500 chars as summary
        paragraphs = [p for p in text.split('\n\n') if len(p) > 100]
        if paragraphs:
            return paragraphs[-1][:800]

        return ""

    def _extract_introduction(self, text: str) -> str:
        """Extract introduction paragraph"""
        lines = text.split('\n')

        # Skip title, find first substantial paragraph
        found_content = False
        intro_lines = []

        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue

            if not found_content and len(stripped) > 30:
                found_content = True

            if found_content:
                intro_lines.append(stripped)
                if len(intro_lines) >= 3 or len(' '.join(intro_lines)) > 500:
                    break

        intro = ' '.join(intro_lines)
        return intro[:800]

    def get_text_for_llm(self, chapter_structure: ChapterStructure, max_length: int = 15000) -> str:
        """
        Get optimized text for LLM processing
        Handles large PDFs by chunking intelligently
        """
        parts = []

        # Add title
        if chapter_structure.title:
            parts.append(f"# {chapter_structure.title}\n")

        # Add introduction
        if chapter_structure.introduction:
            parts.append(f"## Introduction\n{chapter_structure.introduction}\n")

        # Add sections (prioritize by relevance)
        for section in chapter_structure.sections[:10]:  # Limit sections
            parts.append(f"\n## {section['title']}\n{section['content']}\n")

        # Add formulas
        if chapter_structure.formulas:
            parts.append("\n## Key Formulas\n")
            for formula in chapter_structure.formulas[:20]:
                parts.append(f"- {formula}\n")

        # Add definitions
        if chapter_structure.key_definitions:
            parts.append("\n## Key Definitions\n")
            for defn in chapter_structure.key_definitions[:15]:
                parts.append(f"- {defn}\n")

        text = ''.join(parts)

        # Truncate if too long
        if len(text) > max_length:
            text = text[:max_length] + "\n\n[Content truncated due to length...]"

        return text

    def extract_and_process_pdf(self, pdf_path: str, chunk_size: Optional[int] = None) -> Tuple[str, ChapterStructure]:
        """
        Main extraction function - returns text for LLM and full structure

        Args:
            pdf_path: Path to PDF file
            chunk_size: Maximum chunk size (optional override)

        Returns:
            Tuple of (text_for_llm, full_structure)
        """
        # Extract structured content
        structure = self.extract_text_from_pdf(pdf_path)

        # Generate optimized text for LLM
        max_len = chunk_size or self.max_chunk_size
        llm_text = self.get_text_for_llm(structure, max_len)

        return llm_text, structure


def main():
    """CLI for testing PDF extraction"""
    if len(sys.argv) < 2:
        print("Usage: python pdf_extractor.py <pdf_file_path>")
        print("\nRequired packages:")
        print("  Best: pip install pymupdf pdf2image pytesseract")
        print("  Good: pip install pdfplumber")
        print("  Basic: pip install pypdf2")
        sys.exit(1)

    pdf_path = sys.argv[1]
    extractor = PDFExtractor(max_chunk_size=20000)

    try:
        llm_text, structure = extractor.extract_and_process_pdf(pdf_path)

        print(f"=" * 60)
        print(f"PDF EXTRACTION RESULTS")
        print(f"=" * 60)
        print(f"\nTitle: {structure.title}")
        print(f"Sections found: {len(structure.sections)}")
        print(f"Formulas found: {len(structure.formulas)}")
        print(f"Definitions found: {len(structure.key_definitions)}")
        print(f"LLM text length: {len(llm_text)} chars")
        print(f"\n{'='*60}")
        print("LLM TEXT PREVIEW (first 1000 chars):")
        print(f"{'='*60}")
        print(llm_text[:1000])
        print("\n...")

    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
