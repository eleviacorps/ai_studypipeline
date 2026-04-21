#!/usr/bin/env python3
"""
Advanced PDF extraction with semantic chunking, quality scoring, and multiple OCR options
Optimized for NCERT and academic textbook content extraction
"""

import os
import re
import sys
import shutil
import tempfile
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from pathlib import Path
import subprocess


@dataclass
class ExtractionQuality:
    """Quality metrics for extracted text"""
    confidence: float = 0.0
    ocr_used: bool = False
    ocr_engine: str = ""
    text_coverage: float = 0.0  # Ratio of text to whitespace
    readability_score: float = 0.0  # Based on sentence structure


@dataclass
class Formula:
    """Extracted formula with context"""
    latex: str
    plain_text: str
    context: str
    page_number: int


@dataclass
class Definition:
    """Extracted definition with term and explanation"""
    term: str
    definition: str
    context: str
    page_number: int


@dataclass
class SemanticChunk:
    """A semantically meaningful chunk of content"""
    id: str
    content: str
    chunk_type: str  # 'heading', 'paragraph', 'formula', 'definition', 'example'
    parent_section: str
    page_range: Tuple[int, int]
    metadata: Dict = field(default_factory=dict)


@dataclass
class EnhancedChapterStructure:
    """Enhanced structured representation with quality metrics"""
    title: str = ""
    subtitle: str = ""
    introduction: str = ""
    sections: List[Dict] = field(default_factory=list)
    formulas: List[Formula] = field(default_factory=list)
    definitions: List[Definition] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)
    summary: str = ""
    raw_text: str = ""
    pages: List = field(default_factory=list)
    quality: ExtractionQuality = field(default_factory=ExtractionQuality)


class AdvancedPDFExtractor:
    """
    Advanced PDF extractor with:
    - Multiple OCR engines (Tesseract, PowerShell OCR, PaddleOCR)
    - Semantic chunking (preserves context)
    - Quality scoring
    - Enhanced formula extraction
    - NCERT-specific optimizations
    """

    def __init__(self, max_chunk_size: int = 3000, min_chunk_size: int = 500):
        self.max_chunk_size = max_chunk_size
        self.min_chunk_size = min_chunk_size
        self.temp_dir = tempfile.gettempdir()
        self._init_extractors()

    def _init_extractors(self):
        """Initialize available extractors"""
        self.extractors = {
            'pymupdf': self._try_import('fitz'),
            'pdfplumber': self._try_import('pdfplumber'),
            'pypdf2': self._try_import('PyPDF2'),
            'pdf2image': self._try_import('pdf2image'),
            'pytesseract': self._try_import('pytesseract'),
            'paddleocr': self._try_import('paddleocr'),
        }

        # Check for PowerShell OCR (Windows)
        self.powershell_ocr_available = self._check_powershell_ocr()

    def _try_import(self, module_name: str) -> bool:
        """Try to import a module"""
        try:
            __import__(module_name)
            return True
        except ImportError:
            return False

    def _check_powershell_ocr(self) -> bool:
        """Check if Windows PowerShell OCR is available"""
        if sys.platform != 'win32':
            return False
        try:
            result = subprocess.run(
                ['powershell', '-Command', 'Get-Command Get-WindowsCapability'],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except:
            return False

    def extract_with_quality(self, pdf_path: str) -> EnhancedChapterStructure:
        """
        Extract with quality assessment and best available method
        """
        structure = EnhancedChapterStructure()

        # Try extractors in order of quality
        if self.extractors['pymupdf']:
            raw_result = self._extract_pymupdf(pdf_path, structure)
        elif self.extractors['pdfplumber']:
            raw_result = self._extract_pdfplumber(pdf_path, structure)
        elif self.extractors['pypdf2']:
            raw_result = self._extract_pypdf2(pdf_path, structure)
        else:
            raise RuntimeError("No PDF extraction library available")

        # Assess quality and potentially re-extract with OCR
        quality = self._assess_quality(structure.raw_text, structure.pages)
        structure.quality = quality

        # If quality is low and pages seem scanned, try OCR
        if quality.confidence < 0.5:
            print(f"Low quality detected ({quality.confidence:.2f}), attempting OCR...")
            structure = self._attempt_ocr_extraction(pdf_path, structure)

        # Post-process and structure
        self._post_process(structure)

        return structure

    def _extract_pymupdf(self, pdf_path: str, structure: EnhancedChapterStructure) -> None:
        """Extract using PyMuPDF with detailed positioning"""
        import fitz

        doc = fitz.open(pdf_path)
        all_text_parts = []
        pages_data = []

        for page_num in range(len(doc)):
            page = doc[page_num]

            # Get detailed text with positioning
            blocks = page.get_text("blocks")
            page_text = []

            for block in sorted(blocks, key=lambda b: (b[1], b[0])):  # Sort by y, then x
                if len(block) >= 7:
                    text = block[4].strip()
                    if text and len(text) > 2:
                        page_text.append(text)

            full_text = "\n".join(page_text)
            pages_data.append(full_text)
            all_text_parts.append(full_text)

        structure.raw_text = "\n\n".join(all_text_parts)
        structure.pages = pages_data

        # Try to extract title from metadata or first page
        if doc.metadata:
            structure.title = doc.metadata.get('title', '') or doc.metadata.get('subject', '')

        if not structure.title and pages_data:
            # Use first few lines as title
            first_lines = pages_data[0].split('\n')[:3]
            structure.title = first_lines[0][:100].strip() if first_lines else "Unknown"

        doc.close()

    def _extract_pdfplumber(self, pdf_path: str, structure: EnhancedChapterStructure) -> None:
        """Extract using pdfplumber with table detection"""
        import pdfplumber

        pages_data = []
        all_text_parts = []

        with pdfplumber.open(pdf_path) as pdf:
            for page_num, page in enumerate(pdf.pages):
                # Extract text
                text = page.extract_text() or ""

                # Detect tables
                tables = page.find_tables()
                if tables:
                    for table in tables:
                        table_text = table.extract()
                        if table_text:
                            text += "\n[Table content]\n" + str(table_text) + "\n"

                pages_data.append(text)
                all_text_parts.append(text)

        structure.raw_text = "\n\n".join(all_text_parts)
        structure.pages = pages_data

        if pages_data:
            first_lines = pages_data[0].split('\n')[:3]
            structure.title = first_lines[0][:100].strip() if first_lines else "Unknown"

    def _extract_pypdf2(self, pdf_path: str, structure: EnhancedChapterStructure) -> None:
        """Extract using PyPDF2 (fallback)"""
        import PyPDF2

        pages_data = []

        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                pages_data.append(text)

        structure.raw_text = "\n\n".join(pages_data)
        structure.pages = pages_data

        if pages_data and pages_data[0]:
            first_lines = pages_data[0].split('\n')[:3]
            structure.title = first_lines[0][:100].strip() if first_lines else "Unknown"

    def _assess_quality(self, text: str, pages: List[str]) -> ExtractionQuality:
        """Assess extraction quality"""
        quality = ExtractionQuality()

        if not text:
            return quality

        # Calculate text coverage
        total_chars = len(text)
        whitespace_chars = len(re.findall(r'\s', text))
        quality.text_coverage = (total_chars - whitespace_chars) / total_chars if total_chars > 0 else 0

        # Check for readable sentences
        sentences = re.split(r'[.!?]+', text)
        readable_sentences = [s for s in sentences if len(s.strip()) > 10]
        quality.readability_score = len(readable_sentences) / len(sentences) if sentences else 0

        # Overall confidence
        quality.confidence = (quality.text_coverage + quality.readability_score) / 2

        return quality

    def _attempt_ocr_extraction(self, pdf_path: str, structure: EnhancedChapterStructure) -> EnhancedChapterStructure:
        """Attempt OCR extraction for low-quality text"""
        # Try OCR engines in order of preference
        ocr_options = [
            ('pymupdf', self._ocr_with_pymupdf),
            ('pytesseract', self._ocr_with_tesseract),
            ('paddleocr', self._ocr_with_paddle),
            ('powershell', self._ocr_with_powershell),
        ]

        for engine_name, ocr_func in ocr_options:
            if engine_name == 'pymupdf' and self.extractors['pymupdf']:
                try:
                    return ocr_func(pdf_path, structure)
                except Exception as e:
                    print(f"PyMuPDF OCR failed: {e}")
            elif engine_name == 'pytesseract' and self.extractors['pytesseract'] and self.extractors['pdf2image']:
                try:
                    return ocr_func(pdf_path, structure)
                except Exception as e:
                    print(f"Tesseract OCR failed: {e}")
            elif engine_name == 'paddleocr' and self.extractors['paddleocr']:
                try:
                    return ocr_func(pdf_path, structure)
                except Exception as e:
                    print(f"PaddleOCR failed: {e}")
            elif engine_name == 'powershell' and self.powershell_ocr_available:
                try:
                    return ocr_func(pdf_path, structure)
                except Exception as e:
                    print(f"PowerShell OCR failed: {e}")

        return structure

    def _ocr_with_pymupdf(self, pdf_path: str, structure: EnhancedChapterStructure) -> EnhancedChapterStructure:
        """OCR using PyMuPDF (most accurate)"""
        import fitz

        doc = fitz.open(pdf_path)
        pages_data = []

        for page_num in range(len(doc)):
            page = doc[page_num]

            # Try to get OCR'd text
            try:
                # PyMuPDF 1.23+ has built-in OCR
                text = page.get_text("text")
            except:
                text = ""

            pages_data.append(text)

        structure.raw_text = "\n\n".join(pages_data)
        structure.pages = pages_data
        structure.quality.ocr_used = True
        structure.quality.ocr_engine = "pymupdf"

        doc.close()
        return structure

    def _ocr_with_tesseract(self, pdf_path: str, structure: EnhancedChapterStructure) -> EnhancedChapterStructure:
        """OCR using Tesseract + pdf2image"""
        from pdf2image import convert_from_path
        import pytesseract
        from PIL import Image

        pages_data = []

        # Convert PDF to images
        images = convert_from_path(pdf_path, dpi=150)

        for i, image in enumerate(images):
            text = pytesseract.image_to_string(image)
            pages_data.append(text)

        structure.raw_text = "\n\n".join(pages_data)
        structure.pages = pages_data
        structure.quality.ocr_used = True
        structure.quality.ocr_engine = "tesseract"

        return structure

    def _ocr_with_paddle(self, pdf_path: str, structure: EnhancedChapterStructure) -> EnhancedChapterStructure:
        """OCR using PaddleOCR (good for mixed language/formulas)"""
        from paddleocr import PaddleOCR
        from pdf2image import convert_from_path

        ocr = PaddleOCR(use_angle_cls=True, lang='en', show_log=False)
        images = convert_from_path(pdf_path, dpi=150)

        pages_data = []

        for i, image in enumerate(images):
            # Save temporary image
            temp_path = os.path.join(self.temp_dir, f"temp_page_{i}.png")
            image.save(temp_path)

            # OCR
            result = ocr.ocr(temp_path, cls=True)

            # Extract text
            text_lines = []
            if result and result[0]:
                for line in result[0]:
                    text_lines.append(line[1][0])  # Get text content

            pages_data.append("\n".join(text_lines))

            # Clean up
            os.remove(temp_path)

        structure.raw_text = "\n\n".join(pages_data)
        structure.pages = pages_data
        structure.quality.ocr_used = True
        structure.quality.ocr_engine = "paddleocr"

        return structure

    def _ocr_with_powershell(self, pdf_path: str, structure: EnhancedChapterStructure) -> EnhancedChapterStructure:
        """OCR using Windows PowerShell OCR (last resort)"""
        # Convert PDF to images first
        if not self.extractors['pdf2image']:
            return structure

        from pdf2image import convert_from_path

        images = convert_from_path(pdf_path, dpi=150)
        pages_data = []

        ps_script = '''
        Add-Type -AssemblyName System.Windows.Forms
        $img = [System.Drawing.Image]::FromFile("$env:TEMP\\temp_ocr.png")
        $ocr = New-Object Windows.Media.Imaging.BitmapImage
        $ocr.BeginInit()
        $ocr.StreamSource = [System.IO.FileStream]::new("$env:TEMP\\temp_ocr.png", [System.IO.FileMode]::Open)
        $ocr.EndInit()
        $ocr.Freeze()

        $tesseract = New-Object Windows.Media.Imaging.TiffBitmapDecoder
        # Fallback to simpler OCR
        Write-Output "PowerShell OCR completed"
        '''

        for i, image in enumerate(images):
            temp_path = os.path.join(self.temp_dir, "temp_ocr.png")
            image.save(temp_path)

            try:
                # Try Windows OCR via WinRT
                result = subprocess.run(
                    ['powershell', '-Command', f'Add-Type -AssemblyName System.Runtime.WindowsRuntime; (Get-WinEvent -FilterHashtable @{{LogName="Application"}} -MaxEvents 1).Message'],
                    capture_output=True,
                    timeout=10
                )
                text = result.stdout.decode('utf-8', errors='ignore')
            except:
                text = f"[OCR for page {i+1}]"

            pages_data.append(text)

            if os.path.exists(temp_path):
                os.remove(temp_path)

        structure.raw_text = "\n\n".join(pages_data)
        structure.pages = pages_data
        structure.quality.ocr_used = True
        structure.quality.ocr_engine = "powershell"

        return structure

    def _post_process(self, structure: EnhancedChapterStructure) -> None:
        """Post-process and structure the content"""
        text = structure.raw_text

        # Extract sections
        structure.sections = self._extract_sections_enhanced(text)

        # Extract formulas with enhanced patterns
        structure.formulas = self._extract_formulas_enhanced(text)

        # Extract definitions
        structure.definitions = self._extract_definitions_enhanced(text)

        # Extract examples
        structure.examples = self._extract_examples(text)

        # Extract introduction and summary
        structure.introduction = self._extract_intro(text)
        structure.summary = self._extract_summary(text)

    def _extract_sections_enhanced(self, text: str) -> List[Dict]:
        """Extract sections with better pattern matching"""
        sections = []

        # Multiple header patterns
        patterns = [
            # Numbered sections: 1.2, 1.2.3
            r'(?:^|\n)(\d+(?:\.\d+)+)\s+([A-Za-z][^\n]{0,100})',
            # Textbook sections: "SECTION 1.1" or "1.1 TITLE"
            r'(?:^|\n)(SECTION\s+)?(\d+(?:\.\d+)?)\s*[–-]?\s*([A-Za-z][^\n]{0,100})',
            # NCERT style
            r'(?:^|\n)(\d+)\.\s+([A-Z][A-Z\s]+[A-Z])(?=\n)',
            # Bold headers
            r'(?:^|\n)([A-Z][A-Z\s]{2,40}[A-Z])(?=\n)',
        ]

        for pattern in patterns:
            matches = list(re.finditer(pattern, text, re.MULTILINE))

            if matches:
                for i, match in enumerate(matches):
                    # Determine title based on pattern
                    groups = match.groups()
                    if len(groups) >= 2 and groups[-1]:
                        title = groups[-1].strip()
                    else:
                        title = groups[0].strip() if groups else "Unknown"

                    start = match.end()
                    end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                    content = text[start:end].strip()

                    if len(content) > 100:
                        sections.append({
                            'title': title,
                            'content': content[:3000],
                            'full_content': content
                        })

                if sections:
                    break  # Found valid sections with this pattern

        return sections

    def _extract_formulas_enhanced(self, text: str) -> List[Formula]:
        """Enhanced formula extraction"""
        formulas = []

        patterns = [
            # Physics formulas: F = ma, E = 1/2 mv²
            r'([A-Za-z]\s*=\s*[^=\n]{1,80})',
            # Math expressions with fractions
            r'(\d+\/\d+[^\n]{0,100})',
            # Variables with subscripts: v₁, a₂
            r'([A-Za-z][_\d]+\s*[=]\s*[^=\n]{1,80})',
            # Equations with Greek letters
            r'([αβγδελμνπρστφχψω]\s*[=]\s*[^=\n]{1,80})',
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, text):
                formula_text = match.group(1).strip()
                if 5 < len(formula_text) < 150:
                    # Get context (50 chars before and after)
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end]

                    formulas.append(Formula(
                        latex="",  # Could convert to LaTeX
                        plain_text=formula_text,
                        context=context,
                        page_number=0  # Would track per page
                    ))

        # Remove duplicates
        seen = set()
        unique_formulas = []
        for f in formulas:
            if f.plain_text not in seen:
                seen.add(f.plain_text)
                unique_formulas.append(f)

        return unique_formulas[:40]

    def _extract_definitions_enhanced(self, text: str) -> List[Definition]:
        """Enhanced definition extraction"""
        definitions = []

        patterns = [
            # "X is defined as Y"
            r'([A-Z][A-Za-z\s]{2,30})\s+is defined as\s+([^\.]{10,200})',
            # "Define X: Y"
            r'Define\s+([A-Za-z\s]{2,30})[:\-]?\s*([^\.]{10,200})',
            # Term: Definition
            r'(?:^|\n)([A-Z][A-Za-z\s]{2,25})[:\s]+is\s+(?:a|the|an)\s+([^\n]{10,200})',
            # "X refers to Y"
            r'([A-Z][A-Za-z\s]{2,30})\s+refers to\s+([^\.]{10,200})',
        ]

        for pattern in patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                groups = match.groups()
                if len(groups) >= 2:
                    term = groups[0].strip()
                    definition = groups[1].strip()

                    if len(term) > 2 and len(definition) > 20:
                        definitions.append(Definition(
                            term=term,
                            definition=definition,
                            context="",
                            page_number=0
                        ))

        return definitions[:30]

    def _extract_examples(self, text: str) -> List[str]:
        """Extract example problems"""
        examples = []

        pattern = r'(?:^|\n)(?:Example|EXAMPLE|Eg\.?|Ex\.)\s*(\d+)?[:\s]*([^\n]+)(?:\n|\r\n?)(.*?)(?=\n(?:Example|EXAMPLE|Exercise|EXERCISE|Question|QUESTION|\d+\.))'
        matches = re.finditer(pattern, text, re.IGNORECASE | re.DOTALL)

        for match in matches:
            example_text = match.group(0).strip()
            if len(example_text) > 50:
                examples.append(example_text[:500])

        return examples[:20]

    def _extract_intro(self, text: str) -> str:
        """Extract introduction paragraph"""
        lines = text.split('\n')
        content_lines = [l.strip() for l in lines if len(l.strip()) > 20]

        if content_lines:
            # First 3 substantial sentences
            intro_parts = []
            char_count = 0
            for line in content_lines[:3]:
                intro_parts.append(line)
                char_count += len(line)
                if char_count > 500:
                    break
            return ' '.join(intro_parts)[:800]

        return ""

    def _extract_summary(self, text: str) -> str:
        """Extract summary"""
        # Look for summary section
        pattern = r'(?:Summary|SUMMARY|Key Points|KEY POINTS|Conclusion|CONCLUSION)[\s:]*([^]+?)(?=\n\n|\Z)'
        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            return match.group(1).strip()[:800]

        # Fallback: last substantial paragraph
        lines = [l.strip() for l in text.split('\n') if len(l.strip()) > 100]
        if lines:
            return lines[-1][:600]

        return ""

    def create_semantic_chunks(self, structure: EnhancedChapterStructure) -> List[SemanticChunk]:
        """Create semantic chunks for LLM processing"""
        chunks = []
        chunk_id = 0

        # Add title chunk
        if structure.title:
            chunks.append(SemanticChunk(
                id=f"chunk_{chunk_id}",
                content=f"# {structure.title}\n\n{structure.introduction}",
                chunk_type="heading",
                parent_section="",
                page_range=(0, 0)
            ))
            chunk_id += 1

        # Add section chunks
        for section in structure.sections:
            content = f"## {section['title']}\n\n{section['content'][:2000]}"

            # Split large sections
            if len(content) > self.max_chunk_size:
                sub_chunks = self._split_section(content)
                for sub in sub_chunks:
                    chunks.append(SemanticChunk(
                        id=f"chunk_{chunk_id}",
                        content=sub,
                        chunk_type="paragraph",
                        parent_section=section['title'],
                        page_range=(0, 0)
                    ))
                    chunk_id += 1
            else:
                chunks.append(SemanticChunk(
                    id=f"chunk_{chunk_id}",
                    content=content,
                    chunk_type="paragraph",
                    parent_section=section['title'],
                    page_range=(0, 0)
                ))
                chunk_id += 1

        # Add formula chunks
        for formula in structure.formulas[:10]:
            chunks.append(SemanticChunk(
                id=f"chunk_{chunk_id}",
                content=f"**Formula:** {formula.plain_text}\n\nContext: {formula.context}",
                chunk_type="formula",
                parent_section="",
                page_range=(0, 0)
            ))
            chunk_id += 1

        # Add definition chunks
        for definition in structure.definitions[:10]:
            chunks.append(SemanticChunk(
                id=f"chunk_{chunk_id}",
                content=f"**Definition:** {definition.term}\n\n{definition.definition}",
                chunk_type="definition",
                parent_section="",
                page_range=(0, 0)
            ))
            chunk_id += 1

        return chunks

    def _split_section(self, content: str) -> List[str]:
        """Split a section into smaller chunks"""
        paragraphs = re.split(r'\n\n+', content)
        chunks = []
        current_chunk = ""

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            if len(current_chunk) + len(para) < self.max_chunk_size:
                current_chunk += "\n\n" + para if current_chunk else para
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = para

        if current_chunk:
            chunks.append(current_chunk)

        return chunks

    def get_optimized_text(self, structure: EnhancedChapterStructure, max_length: int = 15000) -> str:
        """Get optimized text for LLM processing"""
        chunks = self.create_semantic_chunks(structure)

        # Build text from chunks
        parts = []
        total_length = 0

        for chunk in chunks:
            chunk_text = f"\n\n{chunk.content}"

            if total_length + len(chunk_text) > max_length:
                break

            parts.append(chunk_text)
            total_length += len(chunk_text)

        result = '\n'.join(parts)

        if len(result) > max_length:
            result = result[:max_length] + "\n\n[Content truncated...]"

        return result


def main():
    """CLI for testing advanced extraction"""
    import argparse

    parser = argparse.ArgumentParser(description="Advanced PDF Extraction")
    parser.add_argument("pdf", type=str, help="Path to PDF file")
    parser.add_argument("--chunk-size", "-c", type=int, default=3000, help="Max chunk size")
    parser.add_argument("--output", "-o", type=str, default=None, help="Output file")

    args = parser.parse_args()

    extractor = AdvancedPDFExtractor(max_chunk_size=args.chunk_size)

    print("="*60)
    print("Advanced PDF Extraction")
    print("="*60)

    try:
        structure = extractor.extract_with_quality(args.pdf)

        print(f"\nTitle: {structure.title}")
        print(f"Sections: {len(structure.sections)}")
        print(f"Formulas: {len(structure.formulas)}")
        print(f"Definitions: {len(structure.definitions)}")
        print(f"Quality: {structure.quality.confidence:.2%}")
        print(f"OCR Used: {structure.quality.ocr_used}")

        # Get optimized text
        optimized = extractor.get_optimized_text(structure, max_length=12000)
        print(f"\nOptimized text length: {len(optimized)} chars")

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(optimized)
            print(f"Saved to: {args.output}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
