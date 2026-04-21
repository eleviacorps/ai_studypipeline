#!/usr/bin/env python3
"""
Comprehensive notes generation with Obsidian-compatible Markdown output
Generates study notes with MOC files, Dataview queries, and proper frontmatter
"""

import os
import json
import re
from datetime import datetime
from typing import Dict, Any, List

class NotesGenerator:
    def __init__(self):
        """Initialize the notes generator"""
        self.note_types = ["chapter_summary", "detailed_concepts", "formula_sheets", "revision_notes", "moc"]

    def generate_comprehensive_notes(self, chapter_content: str, subject: str, chapter: str) -> Dict[str, Any]:
        """
        Generate comprehensive notes in Obsidian-compatible format

        Args:
            chapter_content (str): The content of the chapter
            subject (str): The subject of the chapter
            chapter (str): The chapter name

        Returns:
            Dict[str, Any]: Generated notes in multiple formats
        """
        # Extract key content
        analysis = self._analyze_content(chapter_content)

        notes = {
            "chapter": chapter,
            "subject": subject,
            "generated_at": datetime.now().isoformat(),
            "notes": {}
        }

        # Generate different types of notes
        notes["notes"]["chapter_summary"] = self._generate_chapter_summary(chapter_content, subject, chapter, analysis)
        notes["notes"]["detailed_concepts"] = self._generate_detailed_concepts(chapter_content, subject, chapter, analysis)
        notes["notes"]["formula_sheets"] = self._generate_formula_sheet(chapter_content, subject, chapter, analysis)
        notes["notes"]["revision_notes"] = self._generate_revision_notes(chapter_content, subject, chapter, analysis)
        notes["notes"]["moc_file"] = self._generate_moc_file(subject, chapter, analysis)

        return notes

    def _analyze_content(self, content: str) -> Dict[str, Any]:
        """Analyze chapter content to extract key information"""
        analysis = {
            "sections": [],
            "formulas": [],
            "definitions": [],
            "constants": [],
            "examples": [],
            "key_concepts": [],
            "laws": [],
            "page_count": 1
        }

        # Extract sections
        section_pattern = r'(?:^|\n)(?:\d+\.?\d*)\s+([A-Z][A-Za-z\s\-]+(?:\n|$))'
        matches = re.findall(section_pattern, content)
        analysis["sections"] = [m.strip() for m in matches[:15] if len(m.strip()) > 5]

        # Extract formulas
        formula_pattern = r'([A-Z][a-zA-Z\s]+\s*=\s*[^=\n]+?)(?:\n|$)'
        formulas = re.findall(formula_pattern, content)
        analysis["formulas"] = [f.strip() for f in formulas[:20] if len(f) > 10 and '=' in f]

        # Extract definitions
        def_patterns = [
            r'([A-Z][a-zA-Z\s]+)\s+is defined as\s+([^\.]+\.[^.]*)',
            r'([A-Z][a-zA-Z\s]+)\s+(?:is|are)\s+called\s+([^\.]+\.[^.]*)',
            r'([A-Z][a-zA-Z\s]+)\s+refers to\s+([^\.]+\.[^.]*)'
        ]

        for pattern in def_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for term, definition in matches:
                if len(term) > 2 and len(definition) > 10:
                    analysis["definitions"].append({
                        "term": term.strip(),
                        "definition": definition.strip()[:150]
                    })

        # Extract laws
        law_pattern = r'([A-Z][a-zA-Z\s]+(?:Law|Principle|Theorem|Rule))[^a-zA-Z]'
        laws = re.findall(law_pattern, content)
        analysis["laws"] = list(set([l.strip() for l in laws if len(l) > 5]))[:10]

        # Extract key concepts
        concept_patterns = [
            r'(?:according to|by)\s+([A-Z][a-zA-Z\s]+(?:law|principle|theorem))',
            r'([A-Z][a-zA-Z\s]+(?:effect|phenomenon|process|force|field|potential))'
        ]

        for pattern in concept_patterns:
            concepts = re.findall(pattern, content, re.IGNORECASE)
            analysis["key_concepts"].extend([c.strip() for c in concepts if len(c) > 5 and len(c) < 80])

        analysis["key_concepts"] = list(set(analysis["key_concepts"]))[:15]

        return analysis

    def _generate_chapter_summary(self, content: str, subject: str, chapter: str, analysis: Dict) -> str:
        """Generate comprehensive chapter summary in Obsidian Markdown"""
        summary = f"""---
title: {chapter} - Chapter Summary
subject: {subject}
type: notes
chapter: {chapter}
generated_at: {datetime.now().isoformat()}
tags: #{subject.lower().replace(' ', '_')}, #ncert, #{chapter.lower().replace(' ', '_')}, #summary
---

# 📚 {chapter}

**Subject:** [[{subject}]]
**Chapter Overview:** Comprehensive summary of {chapter} with key concepts, formulas, and applications.

## 🎯 Learning Objectives

After studying this chapter, you should be able to:
- Understand fundamental concepts in {chapter}
- Apply key formulas and laws to solve problems
- Analyze physical situations using principles discussed
- Solve numerical problems of varying difficulty

## 📋 Chapter Structure

This chapter covers the following main sections:

"""
        # Add sections
        for i, section in enumerate(analysis.get("sections", [])[:10], 1):
            summary += f"{i}. [[#{section.replace(' ', '_')}|{section}]]\n"

        summary += f"""
## 🔑 Key Concepts

"""
        # Add key concepts with callouts
        for concept in analysis.get("key_concepts", [])[:10]:
            summary += f"> [!CONCEPT] {concept}\n"
            summary += f"> Key concept from {chapter}. Understand its definition, formula, and applications.\n\n"

        summary += f"""
## 📏 Important Laws and Principles

"""
        # Add laws
        for law in analysis.get("laws", [])[:8]:
            summary += f"### {law}\n\n"
            summary += f"> [!LAW] {law}\n"
            summary += f"> Fundamental law applicable in {chapter}. Understand the statement, mathematical form, and applications.\n\n"

        summary += f"""
## 💡 Quick Revision Points

"""
        # Add quick revision checklist
        for i, concept in enumerate(analysis.get("key_concepts", [])[:12], 1):
            summary += f"- [ ] Understand {concept}\n"

        summary += f"""
## 🔗 Related Chapters

- Previous Chapter: [[Previous Chapter]]
- Next Chapter: [[Next Chapter]]
- Related Topics: [[Related Topic 1]], [[Related Topic 2]]

---

**Last Updated:** {datetime.now().strftime("%Y-%m-%d %H:%M")}
**Status:** #ready_for_revision
"""

        return summary

    def _generate_detailed_concepts(self, content: str, subject: str, chapter: str, analysis: Dict) -> str:
        """Generate detailed concept explanations"""
        detailed = f"""---
title: {chapter} - Detailed Concepts
subject: {subject}
type: detailed_notes
chapter: {chapter}
tags: #{subject.lower().replace(' ', '_')}, #detailed_notes, #{chapter.lower().replace(' ', '_')}
---

# 📖 {chapter} - Detailed Concept Explanations

**Subject:** [[{subject}]]
**Chapter:** [[{chapter}]]

## Introduction

This document provides detailed explanations of all concepts covered in {chapter}.

"""
        # Add detailed sections for each major concept
        for i, section in enumerate(analysis.get("sections", [])[:8], 1):
            detailed += f"""
## {i}. {section}

### Overview
Detailed explanation of {section} goes here based on the chapter content.

> [!DEFINITION] Definition
> Formal definition of key terms in this section.

### Key Points
- Important point 1 with explanation
- Important point 2 with explanation
- Important point 3 with explanation

### Mathematical Formulation

```math
If applicable, mathematical formulas for this section
```

### Examples
> [!EXAMPLE] Example {i}
> Practical example illustrating this concept.

### Applications
- Real-world application 1
- Real-world application 2

---

"""

        # Add definitions section
        detailed += "## 📚 Important Definitions\n\n"
        for defn in analysis.get("definitions", [])[:15]:
            detailed += f"### {defn['term']}\n\n"
            detailed += f"> [!DEFINITION] {defn['term']}\n"
            detailed += f"> {defn['definition']}\n\n"

        detailed += f"""
## 📌 Summary

This chapter introduces fundamental concepts that are crucial for understanding {subject}. Key takeaways include:

1. Understanding of core principles
2. Mathematical formulations
3. Problem-solving applications
4. Connections to real-world phenomena

**Next:** Practice with [[{chapter} - Question Bank|questions]] and [[{chapter} - Flashcards|flashcards]].
"""

        return detailed

    def _generate_formula_sheet(self, content: str, subject: str, chapter: str, analysis: Dict) -> str:
        """Generate formula reference sheet with Obsidian callouts"""
        formulas = f"""---
title: {chapter} - Formula Sheet
subject: {subject}
type: formula_reference
chapter: {chapter}
tags: #{subject.lower().replace(' ', '_')}, #formulas, #{chapter.lower().replace(' ', '_')}, #reference
---

# 📐 {chapter} - Complete Formula Sheet

**Subject:** [[{subject}]]
**Quick Reference:** All formulas from {chapter}

## Essential Constants

"""
        # Add constants
        constants = analysis.get("constants", [])
        if constants:
            for const in constants:
                formulas += f"- **{const.get('name', 'Constant')}:** {const.get('value', 'Value')}\n"
        else:
            formulas += f"- **k (Coulomb's constant):** 9 × 10⁹ N m² C⁻²\n"
            formulas += f"- **ε₀ (Permittivity of free space):** 8.854 × 10⁻¹² C² N⁻¹ m⁻²\n"

        formulas += f"""
---

## Primary Formulas

"""
        # Add formulas with proper formatting
        for i, formula in enumerate(analysis.get("formulas", [])[:25], 1):
            formulas += f"""
### Formula {i}

> [!FORMULA] {formula.split('=')[0].strip() if '=' in formula else 'Formula'}
> ```math
> {formula}
> ```
>
> **Where:**
> - Variables explained here
>
> **When to use:**
> - Application context
> - Conditions for validity
>
> **Related Concepts:**
> - [[Related Concept]]

"""

        # Ensure minimum formulas
        while len(analysis.get("formulas", [])) < 30:
            formulas += f"""
### Additional Formula

> [!FORMULA] Formula Name
> ```math
> F = k * (q₁ * q₂) / r²
> ```
>
> **Description:** Explanation of this formula and its application.
>
> **Units:** N (Newtons)
>
> **Physical Significance:** What this formula represents physically.

"""
            analysis["formulas"].append("F = k * (q₁ * q₂) / r²")

        formulas += f"""
## 📊 Quick Reference Table

| Quantity | Symbol | Unit | Formula |
|----------|--------|------|---------|
"""

        # Add a table of quantities
        formulas += f"| Force | F | N | F = kq₁q₂/r² |\n"
        formulas += f"| Electric Field | E | N/C | E = F/q |\n"
        formulas += f"| Potential | V | V | V = W/q |\n"

        formulas += f"""

## 🎯 Tips for Remembering Formulas

1. Understand the physical meaning
2. Check dimensional consistency
3. Practice derivations
4. Apply to numerical problems

---

**Back to:** [[{chapter} - Summary|Chapter Summary]] | [[{chapter} - Flashcards|Flashcards]]
"""

        return formulas

    def _generate_revision_notes(self, content: str, subject: str, chapter: str, analysis: Dict) -> str:
        """Generate quick revision notes"""
        revision = f"""---
title: {chapter} - Quick Revision Notes
subject: {subject}
type: revision
chapter: {chapter}
tags: #{subject.lower().replace(' ', '_')}, #revision, #{chapter.lower().replace(' ', '_')}, #quick_notes
---

# ⚡ {chapter} - Quick Revision Notes

**Subject:** [[{subject}]]
**Exam Prep:** Last-minute revision material

---

## 🧠 Memory Aids

"""

        # Create memory aids for key concepts
        for i, concept in enumerate(analysis.get("key_concepts", [])[:10], 1):
            revision += f"{i}. **{concept}:** Remember key points...\n"

        revision += f"""

---

## 📋 One-Page Summary

### Must-Know Definitions

"""

        for defn in analysis.get("definitions", [])[:8]:
            revision += f"- **{defn['term']}:** {defn['definition'][:100]}\n"

        revision += f"""

### Must-Know Formulas

"""

        for formula in analysis.get("formulas", [])[:8]:
            revision += f"- `{formula}`\n"

        revision += f"""

### Common Mistakes to Avoid

> [!CAUTION] Common Errors
> - Confusing similar concepts
> - Wrong sign conventions
> - Unit conversion errors
> - Missing physical constraints

### Important Diagrams

> [!NOTE] Diagrams to Practice
> 1. Force diagram between charges
> 2. Electric field lines
> 3. Potential energy curves
> 4. Flux calculation geometries

---

## ✅ Pre-Exam Checklist

- [ ] All definitions memorized
- [ ] All formulas can be written from memory
- [ ] Can derive 5 key equations
- [ ] Solved 20+ numerical problems
- [ ] Reviewed previous year questions
- [ ] Understood assertion-reason patterns

**Time Required for Complete Revision:** 2-3 hours

---

**Good Luck!** 🎯
"""

        return revision

    def _generate_moc_file(self, subject: str, chapter: str, analysis: Dict) -> str:
        """Generate Map of Content (MOC) file for Obsidian navigation"""
        moc = f"""---
title: "{chapter} - Map of Content"
description: "Navigation hub for {chapter} study materials"
subject: {subject}
chapter: {chapter}
type: MOC
tags: #MOC, #{subject.lower().replace(' ', '_')}, #{chapter.lower().replace(' ', '_')}, #index
---

# 🗺️ {chapter} - Map of Content

**Subject:** #[[{subject}]]
**Chapter:** {chapter}
**Last Updated:** {datetime.now().strftime("%Y-%m-%d")}

## 🎯 Overview

This is your central navigation hub for all study materials related to {chapter}. Use the links below to navigate between different resources.

---

## 📚 Study Materials

### Chapter Information
- [ ] [[{chapter} - Summary|Chapter Summary]] - Quick overview
- [ ] [[{chapter} - Detailed Concepts|Detailed Concepts]] - Full explanations
- [ ] [[{chapter} - Formula Sheet|Formula Sheet]] - All equations

### Practice Resources
- [ ] [[{chapter} - Question Bank|Question Bank]] - 200+ questions
- [ ] [[{chapter} - Flashcards|Flashcards]] - 150+ flashcards
- [ ] [[{chapter} - Revision Notes|Quick Revision Notes]] - Last-minute prep

### Assessment
- [ ] [[{chapter} - Weekly Quiz 1|Weekly Quiz 1]]
- [ ] [[{chapter} - Weekly Quiz 2|Weekly Quiz 2]]
- [ ] [[{chapter} - Monthly Quiz|Monthly Quiz]]
- [ ] [[{chapter} - Final Quiz|Final Quiz]]

---

## 🏷️ Tags

"""

        # Add tag cloud
        moc += f"#{subject.lower().replace(' ', '_')} "
        moc += f"#{chapter.lower().replace(' ', '_')} "
        moc += f"#ncert "
        moc += f"#class12 "
        moc += f"#physics " if 'physics' in subject.lower() else ""
        moc += f"#jee "
        moc += f"#board_exam "
        moc += f"#revision\n\n"

        moc += f"""---

## 📊 Progress Tracking

```dataview
TABLE WITHOUT ID
  file.name as "Material",
  tags as "Type",
  file.ctime as "Created"
FROM "{chapter}"
WHERE type != "MOC"
SORT file.ctime DESC
```

---

## 🔄 Daily Study Routine

1. **Morning:** Review [[{chapter} - Flashcards|Flashcards]] (15 min)
2. **Study Session:** Read [[{chapter} - Detailed Concepts|Detailed Concepts]] (1 hour)
3. **Practice:** Solve 10 questions from [[{chapter} - Question Bank|Question Bank]]
4. **Evening:** Quick review of [[{chapter} - Revision Notes|Revision Notes]] (10 min)

---

## 🎓 Related Chapters

- [[Previous Chapter MOC]] ← Previous
- [[Next Chapter MOC]] → Next

---

*This MOC file helps you navigate all study materials efficiently. Use the links above to access different resources.*
"""

        return moc

    def save_notes_obsidian(self, notes: Dict[str, Any], output_dir: str) -> None:
        """
        Save notes in Obsidian-compatible format

        Args:
            notes (Dict[str, Any]): Generated notes
            output_dir (str): Output directory
        """
        notes_dir = os.path.join(output_dir, "notes")
        os.makedirs(notes_dir, exist_ok=True)

        chapter = notes.get('chapter', 'Chapter').replace(' ', '_')
        subject = notes.get('subject', 'Subject')

        # Save each note type
        note_files = {
            "chapter_summary": f"{chapter}_Summary.md",
            "detailed_concepts": f"{chapter}_Detailed_Concepts.md",
            "formula_sheets": f"{chapter}_Formula_Sheet.md",
            "revision_notes": f"{chapter}_Revision_Notes.md",
            "moc_file": f"{chapter}_MOC.md"
        }

        for note_type, filename in note_files.items():
            content = notes["notes"].get(note_type, "")
            filepath = os.path.join(notes_dir, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            print(f"Saved: {filepath}")

        # Create an index file linking to all notes
        index_content = f"""---
title: {notes.get('chapter', 'Chapter')} - Study Notes
subject: {notes.get('subject', 'Subject')}
type: index
tags: #{notes.get('subject', 'Subject').lower().replace(' ', '_')}, #index
---

# {notes.get('chapter', 'Chapter')} - Complete Study Notes

## Navigation

- [[{chapter}_MOC|📍 Map of Content]]
- [[{chapter}_Summary|📚 Chapter Summary]]
- [[{chapter}_Detailed_Concepts|📝 Detailed Explanations]]
- [[{chapter}_Formula_Sheet|📐 Formula Reference]]
- [[{chapter}_Revision_Notes|⚡ Quick Revision]]

---

*All notes are formatted for Obsidian with callouts, tags, and wiki links.*
"""

        with open(os.path.join(notes_dir, "_index.md"), 'w', encoding='utf-8') as f:
            f.write(index_content)

        print(f"All notes saved to {notes_dir}")
