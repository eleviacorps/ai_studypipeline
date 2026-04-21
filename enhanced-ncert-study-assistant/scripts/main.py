#!/usr/bin/env python3
"""
Main script for the enhanced NCERT study assistant
This script orchestrates all the enhanced functionality for generating comprehensive study materials
"""

import os
import json
import sys
from datetime import datetime
from typing import Dict, Any

# Import our custom modules
from scripts.question_generator import EnhancedContentGenerator
from scripts.flashcard_generator import FlashcardGenerator
from scripts.notes_generator import NotesGenerator
from scripts.quiz_generator import QuizGenerator

# Try to import advanced extractor first, fall back to basic
try:
    from scripts.pdf_extractor_advanced import AdvancedPDFExtractor, EnhancedChapterStructure
    PDFExtractor = AdvancedPDFExtractor
    ChapterStructure = EnhancedChapterStructure
    USE_ADVANCED = True
except ImportError:
    from scripts.pdf_extractor import PDFExtractor, ChapterStructure
    USE_ADVANCED = False

class EnhancedNCERTStudyAssistant:
    def __init__(self, output_directory: str = "outputs"):
        """Initialize the enhanced NCERT study assistant"""
        self.output_directory = output_directory
        self.question_generator = EnhancedContentGenerator()
        self.flashcard_generator = FlashcardGenerator()
        self.notes_generator = NotesGenerator()
        self.quiz_generator = QuizGenerator()

        # Create output directory if it doesn't exist
        os.makedirs(self.output_directory, exist_ok=True)

    def process_chapter_from_pdf(self, pdf_path: str, subject: str, chapter: str = None) -> str:
        """
        Process a chapter from a PDF file and generate all study materials

        Args:
            pdf_path (str): Path to the PDF file
            subject (str): The subject of the chapter
            chapter (str, optional): The chapter name (auto-detected from PDF if not provided)

        Returns:
            str: Path to the output directory
        """
        # Validate PDF exists
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        print(f"Extracting text from PDF: {pdf_path}")

        # Initialize PDF extractor
        pdf_extractor = PDFExtractor(max_chunk_size=25000)

        try:
            # Extract text from PDF - support both basic and advanced extractors
            if USE_ADVANCED:
                print("Using advanced extractor with quality assessment...")
                chapter_structure = pdf_extractor.extract_with_quality(pdf_path)
                chapter_content = pdf_extractor.get_optimized_text(chapter_structure, max_length=20000)

                # Log extraction quality
                print(f"Extraction quality: {chapter_structure.quality.confidence:.1%}")
                if chapter_structure.quality.ocr_used:
                    print(f"OCR engine: {chapter_structure.quality.ocr_engine}")
            else:
                print("Using basic extractor...")
                chapter_content, chapter_structure = pdf_extractor.extract_and_process_pdf(pdf_path)

            # Auto-detect chapter name from PDF title if not provided
            if not chapter:
                chapter = chapter_structure.title or self._extract_chapter_name(pdf_path)

            print(f"Detected chapter: {chapter}")
            print(f"Extracted {len(chapter_content)} characters for processing")

            # Show detailed extraction stats
            if USE_ADVANCED:
                print(f"Sections found: {len(chapter_structure.sections)}")
                print(f"Formulas found: {len(chapter_structure.formulas)}")
                print(f"Definitions found: {len(chapter_structure.definitions)}")
                print(f"OCR used: {chapter_structure.quality.ocr_used}")
            else:
                print(f"Sections found: {len(chapter_structure.sections)}")
                print(f"Formulas found: {len(chapter_structure.formulas)}")
                print(f"Definitions found: {len(chapter_structure.key_definitions)}")

        except Exception as e:
            raise RuntimeError(f"Failed to extract text from PDF: {e}")

        # Create chapter-specific output directory
        chapter_output_dir = os.path.join(self.output_directory, chapter.replace(" ", "_").lower())
        os.makedirs(chapter_output_dir, exist_ok=True)

        # Create subdirectories
        self._create_output_structure(chapter_output_dir)

        # Save extracted raw content first (pass USE_ADVANCED flag)
        self._save_extracted_content(chapter_structure, chapter_output_dir, USE_ADVANCED)

        # Debug: Save the text that will be sent to LLM
        debug_file = os.path.join(extracted_dir, "llm_input_text.md")
        with open(debug_file, 'w', encoding='utf-8') as f:
            f.write(f"# Text Sent to LLM for Processing\n\n")
            f.write(f"**Length:** {len(chapter_content)} characters\n\n")
            f.write(f"---\n\n")
            f.write(chapter_content)

        # Generate comprehensive questions
        print("Generating questions...")
        questions = self.question_generator.generate_comprehensive_questions(
            chapter_content, subject, chapter
        )
        self._save_questions(questions, chapter_output_dir)

        # Generate comprehensive flashcards
        print("Generating flashcards...")
        flashcards = self.flashcard_generator.generate_comprehensive_flashcards(
            chapter_content, subject, chapter
        )
        self._save_flashcards(flashcards, chapter_output_dir)

        # Generate comprehensive notes
        print("Generating notes...")
        notes = self.notes_generator.generate_comprehensive_notes(
            chapter_content, subject, chapter
        )
        self._save_notes(notes, chapter_output_dir)

        # Generate comprehensive quizzes
        print("Generating quizzes...")
        quizzes = self.quiz_generator.generate_comprehensive_quizzes(
            chapter_content, subject, chapter
        )
        self._save_quizzes(quizzes, chapter_output_dir)

        # Generate Obsidian-ready files
        print("Generating Obsidian files...")
        self._generate_obsidian_files(chapter_content, subject, chapter, chapter_output_dir)

        print(f"\nGeneration complete! Output saved to: {chapter_output_dir}")
        return chapter_output_dir

    def _extract_chapter_name(self, pdf_path: str) -> str:
        """Extract chapter name from PDF filename"""
        import re
        filename = os.path.basename(pdf_path)
        # Remove extension
        name = os.path.splitext(filename)[0]
        # Replace underscores and hyphens with spaces
        name = name.replace('_', ' ').replace('-', ' ')
        # Convert to title case
        name = name.title()
        # Clean up
        name = re.sub(r'\s+', ' ', name).strip()
        return name if name else "Unknown_Chapter"

    def process_chapter(self, chapter_content: str, subject: str, chapter: str) -> str:
        """
        DEPRECATED: Process a chapter from pre-extracted text content
        Use process_chapter_from_pdf() for PDF inputs

        Args:
            chapter_content (str): The content of the chapter
            subject (str): The subject of the chapter
            chapter (str): The chapter name

        Returns:
            str: Path to the output directory
        """
        # Log deprecation warning for debugging
        import warnings
        warnings.warn(
            "process_chapter() with raw text is deprecated. "
            "Use process_chapter_from_pdf() for PDF inputs.",
            DeprecationWarning
        )

        # Create chapter-specific output directory
        chapter_output_dir = os.path.join(self.output_directory, chapter.replace(" ", "_").lower())
        os.makedirs(chapter_output_dir, exist_ok=True)

        # Create subdirectories
        self._create_output_structure(chapter_output_dir)

        # Generate comprehensive questions
        questions = self.question_generator.generate_comprehensive_questions(
            chapter_content, subject, chapter
        )
        self._save_questions(questions, chapter_output_dir)

        # Generate comprehensive flashcards
        flashcards = self.flashcard_generator.generate_comprehensive_flashcards(
            chapter_content, subject, chapter
        )
        self._save_flashcards(flashcards, chapter_output_dir)

        # Generate comprehensive notes
        notes = self.notes_generator.generate_comprehensive_notes(
            chapter_content, subject, chapter
        )
        self._save_notes(notes, chapter_output_dir)

        # Generate comprehensive quizzes
        quizzes = self.quiz_generator.generate_comprehensive_quizzes(
            chapter_content, subject, chapter
        )
        self._save_quizzes(quizzes, chapter_output_dir)

        # Generate Obsidian-ready files
        self._generate_obsidian_files(chapter_content, subject, chapter, chapter_output_dir)

        return chapter_output_dir

    def _create_output_structure(self, base_dir: str) -> None:
        """Create the output directory structure"""
        directories = [
            "notes",
            "questions/mcqs/easy",
            "questions/mcqs/medium",
            "questions/mcqs/hard",
            "questions/short_answer",
            "questions/long_answer",
            "questions/case_studies",
            "flashcards/anki",
            "flashcards/markdown",
            "quizzes/mcq_quizzes/weekly",
            "quizzes/mcq_quizzes/monthly",
            "quizzes/mcq_quizzes/final",
            "quizzes/mixed",
            "obsidian",
            "exports"
        ]

        for directory in directories:
            os.makedirs(os.path.join(base_dir, directory), exist_ok=True)

    def _save_questions(self, questions: Dict[str, Any], output_dir: str) -> None:
        """Save questions to files"""
        questions_file = os.path.join(output_dir, "questions", "all_questions.json")
        with open(questions_file, 'w', encoding='utf-8') as f:
            json.dump(questions, f, indent=2, ensure_ascii=False)

        # Also save individual question types
        for q_type, q_list in questions["questions"].items():
            q_type_dir = os.path.join(output_dir, "questions", q_type)
            os.makedirs(q_type_dir, exist_ok=True)

            # Save questions by difficulty level
            for question in q_list:
                if "difficulty" in question:
                    difficulty_dir = os.path.join(q_type_dir, question["difficulty"])
                    os.makedirs(difficulty_dir, exist_ok=True)

    def _save_flashcards(self, flashcards: Dict[str, Any], output_dir: str) -> None:
        """Save flashcards to files"""
        # Save flashcards as JSON
        flashcards_file = os.path.join(output_dir, "flashcards", "all_flashcards.json")
        with open(flashcards_file, 'w', encoding='utf-8') as f:
            json.dump(flashcards, f, indent=2, ensure_ascii=False)

        # Export to CSV for Anki
        csv_file = os.path.join(output_dir, "flashcards", "anki", "flashcards.csv")
        self.flashcard_generator.export_flashcards_to_csv(flashcards, csv_file)

        # Save as markdown
        md_file = os.path.join(output_dir, "flashcards", "markdown", "flashcards.md")
        with open(md_file, 'w', encoding='utf-8') as f:
            f.write("# Flashcards\n\n")
            for category in flashcards.get("flashcards", {}):
                f.write(f"## {category.capitalize()}\n\n")
                for flashcard in flashcards["flashcards"][category]:
                    f.write(f"**Q:** {flashcard['front']}\n")
                    f.write(f"**A:** {flashcard['back']}\n\n")

    def _save_notes(self, notes: Dict[str, Any], output_dir: str) -> None:
        """Save notes to files"""
        notes_dir = os.path.join(output_dir, "notes")

        # Save chapter summary
        summary_file = os.path.join(notes_dir, "chapter_summary.md")
        with open(summary_file, 'w', encoding='utf-8') as f:
            f.write(notes["notes"]["chapter_summary"])

        # Save detailed concepts
        concepts_file = os.path.join(notes_dir, "detailed_concepts.md")
        with open(concepts_file, 'w', encoding='utf-8') as f:
            f.write(notes["notes"]["detailed_concepts"])

        # Save formula sheets
        formula_file = os.path.join(notes_dir, "formula_sheets.md")
        with open(formula_file, 'w', encoding='utf-8') as f:
            f.write(notes["notes"]["formula_sheets"])

        # Save revision notes
        revision_file = os.path.join(notes_dir, "revision_notes.md")
        with open(revision_file, 'w', encoding='utf-8') as f:
            f.write(notes["notes"]["revision_notes"])

    def _save_quizzes(self, quizzes: Dict[str, Any], output_dir: str) -> None:
        """Save quizzes to files"""
        # Save quizzes as JSON
        quizzes_file = os.path.join(output_dir, "quizzes", "all_quizzes.json")
        with open(quizzes_file, 'w', encoding='utf-8') as f:
            json.dump(quizzes, f, indent=2, ensure_ascii=False)

    def _save_extracted_content(self, chapter_structure, output_dir: str, use_advanced: bool = False) -> str:
        """Save the extracted PDF content for reference"""
        extracted_dir = os.path.join(output_dir, "extracted")
        os.makedirs(extracted_dir, exist_ok=True)

        # Get structure properties handling both basic and advanced structures
        try:
            title = chapter_structure.title
            sections = chapter_structure.sections
            # For formulas, handle both basic (List[str]) and advanced (List[Formula])
            if hasattr(chapter_structure, 'formulas') and chapter_structure.formulas:
                formula_count = len(chapter_structure.formulas)
            else:
                formula_count = 0
            # For definitions, handle both basic and advanced
            if hasattr(chapter_structure, 'definitions') and chapter_structure.definitions:
                definition_count = len(chapter_structure.definitions)
            elif hasattr(chapter_structure, 'key_definitions') and chapter_structure.key_definitions:
                definition_count = len(chapter_structure.key_definitions)
            else:
                definition_count = 0
            raw_text = chapter_structure.raw_text
        except Exception as e:
            print(f"Warning: Could not extract all structure properties: {e}")
            title = "Unknown"
            sections = []
            formula_count = 0
            definition_count = 0
            raw_text = str(chapter_structure) if hasattr(chapter_structure, 'raw_text') else str(chapter_structure)

        # Save raw extracted text
        raw_file = os.path.join(extracted_dir, "raw_text.md")
        with open(raw_file, 'w', encoding='utf-8') as f:
            f.write(f"# Extracted Content\n\n")
            f.write(f"**Title:** {title}\n\n")
            f.write(f"**Sections Found:** {len(sections)}\n")
            f.write(f"**Formulas Found:** {formula_count}\n")
            f.write(f"**Definitions Found:** {definition_count}\n")
            if use_advanced and hasattr(chapter_structure, 'quality') and chapter_structure.quality:
                f.write(f"**Extraction Quality:** {chapter_structure.quality.confidence:.1%}\n")
                f.write(f"**OCR Used:** {chapter_structure.quality.ocr_used}\n")
            f.write(f"\n---\n\n")
            f.write(raw_text if raw_text else "[No text extracted]")

    def _generate_obsidian_files(self, content: str, subject: str, chapter: str, output_dir: str) -> None:
        """Generate Obsidian-ready files"""
        obsidian_dir = os.path.join(output_dir, "obsidian")
        os.makedirs(obsidian_dir, exist_ok=True)

        # Generate Obsidian note
        obsidian_file = os.path.join(obsidian_dir, "chapter_notes.md")
        with open(obsidian_file, 'w', encoding='utf-8') as f:
            f.write(f"# {chapter}\n\n")
            f.write(f"Subject: {subject}\n\n")
            f.write("## Summary\n")
            f.write("This is a comprehensive summary of the chapter.\n\n")
            f.write("## Key Concepts\n")
            f.write("- Concept 1\n- Concept 2\n- Concept 3\n\n")
            f.write("## Flashcards\n")
            f.write("See flashcards.csv for flashcard data.\n\n")
            f.write("## Questions\n")
            f.write("See questions directory for question bank.\n\n")
            f.write("## Tags\n")
            f.write(f"#ncert #education #study #{subject.lower().replace(' ', '')}\n")

        # Generate flashcards CSV for Obsidian
        flashcards_file = os.path.join(obsidian_dir, "flashcards.csv")
        with open(flashcards_file, 'w', encoding='utf-8') as f:
            f.write("Front,Back\n")
            f.write("Sample Flashcard,Sample Answer\n")

# Example usage
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Enhanced NCERT Study Assistant")
    parser.add_argument("--pdf", "-p", type=str, help="Path to PDF file")
    parser.add_argument("--subject", "-s", type=str, default="Physics", help="Subject name")
    parser.add_argument("--chapter", "-c", type=str, default=None, help="Chapter name (auto-detected if not provided)")
    parser.add_argument("--output", "-o", type=str, default="outputs", help="Output directory")

    args = parser.parse_args()

    if args.pdf:
        assistant = EnhancedNCERTStudyAssistant(output_directory=args.output)

        print("="*60)
        print("Enhanced NCERT Study Assistant - PDF Processing")
        print("="*60)

        try:
            output_path = assistant.process_chapter_from_pdf(
                pdf_path=args.pdf,
                subject=args.subject,
                chapter=args.chapter
            )
            print(f"\nSuccess! Materials generated at: {output_path}")
        except Exception as e:
            print(f"\nError: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    else:
        print("Usage: python main.py --pdf <path/to/chapter.pdf> --subject Physics")
        print("\nOr use --help for all options")
        parser.print_help()
        sys.exit(0)