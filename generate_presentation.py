#!/usr/bin/env python3
"""Generate PowerPoint presentation from PRESENTATION_SLIDES.md"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN
from pptx.dml.color import RGBColor

# Create presentation
prs = Presentation()
prs.slide_width = Inches(10)
prs.slide_height = Inches(7.5)

# Define color scheme
COLOR_PRIMARY = RGBColor(0, 51, 102)  # Dark blue
COLOR_ACCENT = RGBColor(255, 107, 53)  # Orange
COLOR_TEXT = RGBColor(50, 50, 50)  # Dark gray
COLOR_LIGHT = RGBColor(240, 240, 240)  # Light gray

def add_title_slide(title, subtitle=""):
    """Add a title slide"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
    background = slide.background
    fill = background.fill
    fill.solid()
    fill.fore_color.rgb = COLOR_PRIMARY

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(9), Inches(1.5))
    title_frame = title_box.text_frame
    title_frame.word_wrap = True
    p = title_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(54)
    p.font.bold = True
    p.font.color.rgb = RGBColor(255, 255, 255)

    # Subtitle
    if subtitle:
        subtitle_box = slide.shapes.add_textbox(Inches(0.5), Inches(4.2), Inches(9), Inches(2))
        subtitle_frame = subtitle_box.text_frame
        subtitle_frame.word_wrap = True
        p = subtitle_frame.paragraphs[0]
        p.text = subtitle
        p.font.size = Pt(24)
        p.font.color.rgb = RGBColor(255, 255, 255)

def add_content_slide(title, content_lines):
    """Add a content slide with title and bullet points"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout

    # Add title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(9), Inches(0.8))
    title_frame = title_box.text_frame
    title_frame.word_wrap = True
    p = title_frame.paragraphs[0]
    p.text = title
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = COLOR_PRIMARY

    # Add accent line
    line = slide.shapes.add_shape(1, Inches(0.5), Inches(1.3), Inches(2), Inches(0))
    line.line.color.rgb = COLOR_ACCENT
    line.line.width = Pt(3)

    # Add content
    content_box = slide.shapes.add_textbox(Inches(0.7), Inches(1.6), Inches(8.6), Inches(5.5))
    text_frame = content_box.text_frame
    text_frame.word_wrap = True

    for i, line_text in enumerate(content_lines):
        if i == 0:
            p = text_frame.paragraphs[0]
        else:
            p = text_frame.add_paragraph()

        p.text = line_text
        p.font.size = Pt(16)
        p.font.color.rgb = COLOR_TEXT
        p.level = 0
        p.space_before = Pt(6)
        p.space_after = Pt(6)

# Slide 1: Title
add_title_slide(
    "AI Teaching Assistant",
    "DSPy-Based Query Decomposition + Multi-Query Retrieval\n\nMay 2026"
)

# Slide 2: The Problem
add_content_slide("The Challenge: Getting Grounded Answers", [
    "Student Question: \"What is retrieval-augmented generation?\"",
    "",
    "System needs to:",
    "• Understand the core question (not just keywords)",
    "• Break it into focused sub-questions",
    "• Retrieve relevant lecture material (8,000+ chunks)",
    "• Generate grounded response (with citations)",
    "• Prevent hallucinations"
])

# Slide 3: The Innovation
add_content_slide("Solution: DSPy Decomposition + Multi-Query Retrieval", [
    "Traditional RAG:",
    "Query → [Retrieve top-3] → Answer",
    "",
    "Our Approach:",
    "Query → [Decompose with DSPy] → 2-3 subqueries",
    "→ [Retrieve top-3 per query] → 6-9 unique chunks",
    "→ [LLM generates] → Complete answer",
    "",
    "Result: 2-3x more context from diverse sources"
])

# Slide 4: Step 1 - Decompose
add_content_slide("Step 1: Query Decomposition (DSPy ChainOfThought)", [
    "Input: \"What is retrieval-augmented generation?\"",
    "",
    "DSPy LLM-based Reasoning breaks down into:",
    "• What does RAG stand for? (definition)",
    "• How does retrieval work? (mechanism)",
    "• What are advantages/disadvantages? (evaluation)",
    "",
    "Output: List of focused subqueries optimized via MIPROv2"
])

# Slide 5: Step 2 - Retrieve
add_content_slide("Step 2: Multi-Query Retrieval from Qdrant", [
    "For each subquery:",
    "• Subquery 1 → Qdrant search → [chunk_A, chunk_B, chunk_C]",
    "• Subquery 2 → Qdrant search → [chunk_D, chunk_E, chunk_F]",
    "• Subquery 3 → Qdrant search → [chunk_G, chunk_H, chunk_I]",
    "",
    "Deduplicate by chunk_id",
    "",
    "Result: 6-9 unique chunks (vs 3 with single-query baseline)"
])

# Slide 6: Step 3 - Generate
add_content_slide("Step 3: LLM-Grounded Response Generation", [
    "Agent Input:",
    "• Lecture context (6-9 chunks with YouTube links)",
    "• Decomposed subqueries",
    "• Student original question",
    "",
    "Agent Output:",
    "• Summary (grounded in lectures)",
    "• Citations (from Qdrant—never hallucinated)",
    "• Visualizations (AI concept diagrams)",
    "• Follow-up questions (related topics)"
])

# Slide 7: Results
add_content_slide("Results: Quantified Improvement", [
    "DSPy Optimization Results:",
    "",
    "Baseline Accuracy: 65.00%",
    "Optimized Accuracy: 82.00%",
    "Improvement: +17.00%",
    "",
    "Interpretation:",
    "• Baseline: Retrieve 6.5/10 gold lecture chunks",
    "• Optimized: Retrieve 8.2/10 gold lecture chunks",
    "• +1.7 more relevant chunks per query"
])

# Slide 8: System Characteristics
add_content_slide("System Performance & Scale", [
    "Retrieval Performance:",
    "• Chunks per query: 6-9 (vs 3 baseline)",
    "• Unique videos retrieved: 2-3",
    "",
    "Response Time:",
    "• Ollama (CPU): ~67 seconds",
    "• Ray cluster (GPU): ~7 seconds",
    "",
    "Safety: 0% Hallucinated Citations",
    "All citations sourced directly from Qdrant"
])

# Slide 9: Architecture
add_content_slide("System Architecture", [
    "Student (Frontend: Next.js)",
    "↓",
    "FastAPI Backend",
    "↓",
    "QueryDecomposer (DSPy) → Subqueries",
    "↓",
    "Multi-Query Retriever (Qdrant) → 6-9 chunks",
    "↓",
    "LLM Agent (Ollama/Ray) → Generate response",
    "↓",
    "Response: Summary + Citations + Diagrams + Follow-ups"
])

# Slide 10: Demo Query 1
add_content_slide("Live Demo: \"What is RAG?\"", [
    "Expected System Behavior:",
    "",
    "1. Type question in chat UI",
    "2. Watch decomposition process",
    "3. See retrieved chunks from multiple weeks",
    "4. View final response with citations",
    "",
    "Expected Output:",
    "• Summary grounded in lectures",
    "• 3 citations from different weeks",
    "• Interactive RAG diagram",
    "• Follow-up questions"
])

# Slide 11: Demo Query 2
add_content_slide("Live Demo: \"Compare fine-tuning and RAG\"", [
    "This shows sophisticated reasoning:",
    "",
    "Decomposition breaks into:",
    "• What is fine-tuning?",
    "• What is RAG?",
    "• How do they differ?",
    "",
    "Expected Output:",
    "• Side-by-side comparison with trade-offs",
    "• Citations supporting each point",
    "• When to use each approach",
    "• Visualization showing the difference"
])

# Slide 12: Evaluation Framework
add_content_slide("Evaluation Framework", [
    "Comprehensive Testing Approach:",
    "",
    "Automated Metrics:",
    "• Response time, citations per query",
    "• Unique videos retrieved, visualizations generated",
    "• 25 diverse test queries across all topics",
    "",
    "Manual Scoring (optional):",
    "• Answer relevance, citation quality",
    "• Completeness, clarity, accuracy (1-5 scale)",
    "",
    "Framework ready for measuring future improvements"
])

# Slide 13: Future Work - RLVR
add_content_slide("Next Phase: RLVR (Tool Routing)", [
    "Current System:",
    "All queries use same tools",
    "",
    "RLVR (Retrieval-Augmented Learning Via Reinforcement):",
    "• Learn which tools help for which queries",
    "• Route intelligently per question type",
    "",
    "Expected Improvements:",
    "• Better citation selection",
    "• Fewer unnecessary tool calls",
    "• Faster response time",
    "• Higher answer quality"
])

# Slide 14: Educational Impact
add_content_slide("Student Experience Improvement", [
    "Before DSPy:",
    "• Query: \"What is RAG?\"",
    "• Result: Incomplete (missing use cases, context)",
    "",
    "After DSPy + Multi-Query:",
    "• Query: \"What is RAG?\"",
    "• Result: Complete understanding with evidence",
    "",
    "Key Features:",
    "✓ Grounded answers (verified citations)",
    "✓ Diverse context (multiple sources)",
    "✓ Interactive diagrams | Direct YouTube links"
])

# Slide 15: Key Innovation
add_content_slide("What Makes This Novel", [
    "1. LLM-Based Decomposition (not keyword splitting)",
    "",
    "2. Multi-Query Retrieval (2-3x more context)",
    "",
    "3. Grounded Answers (citations from Qdrant, zero hallucinations)",
    "",
    "4. Measurable Improvement (+17% retrieval accuracy)",
    "",
    "Foundation for continuous optimization"
])

# Slide 16: Success Criteria
add_content_slide("Project Goals: All Achieved ✅", [
    "Core Objectives:",
    "✅ DSPy ChainOfThought decomposition working",
    "✅ Multi-query retrieval integrated",
    "✅ MIPROv2 optimizer implemented",
    "✅ +17% retrieval accuracy improvement",
    "✅ Evaluation framework built",
    "",
    "Stretch Goals:",
    "✅ Auto LLM detection (Ray vs Ollama)",
    "✅ Citation integrity (no hallucinations)",
    "✅ Foundation laid for RLVR phase"
])

# Slide 17: Documentation
add_content_slide("Comprehensive Documentation", [
    "For Developers:",
    "• CLAUDE.md (architecture & constraints)",
    "• IMPLEMENTATION_SUMMARY.md (complete details)",
    "",
    "For Evaluation:",
    "• EVALUATION_FRAMEWORK.md (full guide)",
    "• DSPY_METRICS.md (detailed breakdown)",
    "",
    "For Presentation:",
    "• CAPSTONE_DEMO.md | DEMO_ONEPAGER.md",
    "• PRESENTATION_SLIDES.md (speaker notes)"
])

# Slide 18: Summary
add_content_slide("Teaching Agent: DSPy Decomposition Capstone", [
    "Key Takeaways:",
    "",
    "1. Problem Solved → Students get better, complete answers",
    "2. Innovation → DSPy decomposition + multi-query retrieval",
    "3. Measured → +17% improvement in retrieval accuracy",
    "4. Production-Ready → Auto-fallback, scalable, documented",
    "5. Foundation → Evaluation framework ready for next phase",
    "",
    "Impact: More complete answers • No hallucinations • Better learning"
])

# Slide 19: Q&A
add_content_slide("Questions & Discussion", [
    "Key Q&A Points:",
    "",
    "Q: Why decomposition matters?",
    "A: Breaks complex questions into focused sub-queries → more complete answer",
    "",
    "Q: Better than traditional RAG?",
    "A: 2-3x more chunks, diverse sources, +17% retrieval accuracy",
    "",
    "Q: How prevent hallucinations?",
    "A: Citations built from Qdrant directly, not LLM output"
])

# Slide 20: Thank You
add_title_slide(
    "Thank You",
    "shilpa.sarode@gmail.com\n\nReady for Demo & Next Phase"
)

# Save presentation
output_path = "/Users/shilpasarode/projects/git/teaching-agent/Teaching_Agent_Presentation.pptx"
prs.save(output_path)
print(f"✅ PowerPoint presentation created: {output_path}")
print(f"📊 Total slides: {len(prs.slides)}")
