# Demo Materials Index — Teaching Agent Capstone

**Everything you need to present on demo day**

---

## 📚 Available Materials

### 1. **CAPSTONE_DEMO.md** — Full Presentation Document
**Best for:** Reading thoroughly before presenting  
**Length:** ~10-15 minutes reading time  
**Contains:**
- Executive summary
- Problem statement
- Solution explanation
- Architecture details
- Implementation specifics
- Results & metrics
- Live demo walkthroughs
- Evaluation framework
- Educational impact
- Technical deep-dives
- Future work (RLVR)

**When to use:**
- Preparation & study
- Understanding full context
- Answering technical questions
- Writing supporting materials

---

### 2. **PRESENTATION_SLIDES.md** — Slide-by-Slide Notes
**Best for:** Presenting with slides (or in your head)  
**Length:** 20 slides, ~28 minutes  
**Contains:**
- Slide titles & content
- Speaker notes for each slide
- Timing guidance
- Live demo scripts
- Q&A answers prepared
- Pro tips for presenting

**When to use:**
- Main presentation vehicle
- Reference while presenting
- Ensuring you don't forget key points
- Preparing answers to common questions

**Structure:**
```
Slide 1-3:   Introduction (3 min)
Slide 4-6:   How It Works (6 min)
Slide 7-9:   Results (4 min)
Slide 10-11: Live Demo (5 min)
Slide 12-16: Details & Impact (4 min)
Slide 17-20: Summary & Q&A (3 min)
TOTAL:       ~28 minutes
```

---

### 3. **DEMO_ONEPAGER.md** — Quick Reference
**Best for:** Glancing during Q&A or panel discussion  
**Length:** 1 page, 2-minute read  
**Contains:**
- 30-second pitch
- Key numbers
- 3-step process
- Demo script
- Key files
- Metrics snapshot
- Tech stack
- What to emphasize

**When to use:**
- During the presentation (keep visible)
- Q&A sessions
- Panel discussions
- Elevator pitch situations

---

## 🎯 How to Use These Materials

### **Before Demo Day** (1 week)
1. Read **CAPSTONE_DEMO.md** thoroughly
2. Study **PRESENTATION_SLIDES.md** for flow
3. Keep **DEMO_ONEPAGER.md** as cheat sheet
4. Practice live demos 2-3 times
5. Prepare answers to Q&A section

### **Day Before** (Evening)
1. Re-read PRESENTATION_SLIDES.md
2. Review DEMO_ONEPAGER.md
3. Do one full run-through (28 min)
4. Sleep well!

### **Demo Day** (Morning)
1. Have DEMO_ONEPAGER.md visible during presentation
2. Refer to PRESENTATION_SLIDES.md speaker notes
3. Use CAPSTONE_DEMO.md if someone asks deep question
4. Stay calm, you know this material!

### **During Presentation**
```
0:00-0:30   Welcome + Intro (Slide 1-2)
0:30-3:00   Problem & Solution (Slides 3-6)
3:00-7:00   How It Works (Slides 7-9)
7:00-12:00  Live Demo 1 & 2 (Slides 10-11)
12:00-20:00 Results, Eval, Future (Slides 12-16)
20:00-28:00 Summary, Q&A (Slides 17-20)
```

---

## 📖 Supporting Technical Documents

These provide backup if you're asked detailed questions:

| Document | Purpose | Use When |
|----------|---------|----------|
| **DSPY_PILLAR2.md** | High-level DSPy overview | Someone asks about DSPy approach |
| **IMPLEMENTATION_SUMMARY.md** | Complete technical details | Deep technical Q&A |
| **DSPY_METRICS.md** | All metrics explained | Questions about measurements |
| **EVALUATION_FRAMEWORK.md** | Full evaluation guide | Questions about how success is measured |
| **RLVR_READINESS.md** | Future work details | Questions about next phase |

---

## 🎬 Live Demo Checklist

**Before you start presenting:**

- [ ] Backend is running (`./restart.sh`)
- [ ] Frontend loads at http://localhost:3000
- [ ] At least 2-3 demo queries prepared
- [ ] Bookmark the relevant code files
- [ ] Have terminal ready to show logs (optional)
- [ ] Test that decomposition/retrieval is working

**Demo Query 1:** "What is retrieval-augmented generation?"
- Should decompose into 2-3 subqueries
- Should retrieve 6-9 chunks
- Should show citations + diagram

**Demo Query 2:** "Compare fine-tuning and RAG"
- More complex decomposition
- Shows sophisticated reasoning
- Retrieves from multiple sources

**Backup Query 3:** "What is an AI agent?"
- Simple, clear answer
- Good visualization
- If something breaks, this is safe fallback

---

## 🎤 Presentation Tips

### Opening (First 30 seconds)
```
"Today I want to show you an AI teaching assistant 
that helps students understand AI/ML concepts better.

The key innovation: instead of searching for 'What is RAG?' 
and getting one perspective, we decompose it into three 
focused questions and retrieve diverse context.

Result: +17% better retrieval accuracy."
```

### Key Moments to Emphasize

1. **The Problem** — "Incomplete answers frustrate students"
2. **The Innovation** — "DSPy decomposes questions intelligently"
3. **The Proof** — "65% baseline → 82% optimized"
4. **The Demo** — "Watch it work live on two queries"
5. **The Impact** — "Students get complete, grounded answers"
6. **The Future** — "Next phase: optimize tool selection"

### Handling Q&A

**If asked:** "Why not just use better prompts?"
**Answer:** "We did! MIPROv2 optimized prompts for the baseline system. But fundamentally, decomposing the question helps retrieve more relevant contexts."

**If asked:** "What about response time?"
**Answer:** "7 seconds on GPU (Ray cluster), 67 seconds on CPU (Ollama). We prioritize quality, but GPU deployment is fast enough for production."

**If asked:** "How do you prevent hallucinations?"
**Answer:** "Citations are built directly from Qdrant chunks—the LLM can't hallucinate what isn't in the database. It's a safety feature."

**If asked:** "What's the educational impact?"
**Answer:** "Students go from incomplete understanding (missing key aspects) to complete understanding (all sides of the topic) in one query. That's the goal."

---

## 📊 Key Numbers to Remember

- **+17%** — Retrieval accuracy improvement
- **65% → 82%** — Before/after optimization
- **6-9** — Chunks retrieved (vs 3 baseline)
- **2-3** — Unique videos per answer
- **30** — Labeled training examples
- **25** — Test queries for evaluation
- **0%** — Hallucinated citations (all from Qdrant)
- **~7s** — Response time (Ray cluster)
- **~67s** — Response time (Ollama)
- **~17%** — Key improvement (always mention)

---

## 🎯 Success = Judges Understand

By end of your presentation, judges should understand:

1. ✓ **What the problem is** — Incomplete answers from single-query RAG
2. ✓ **Why it matters** — Students learn better with complete context
3. ✓ **How you solved it** — DSPy decomposition + multi-query retrieval
4. ✓ **That it works** — +17% improvement (measured)
5. ✓ **It's production-ready** — Auto-fallback, documented, scalable
6. ✓ **You have a plan** — Evaluation framework ready for next phase

---

## 📋 Materials Checklist

**In Your Bag:**
- [ ] Laptop (charged) with presentation up
- [ ] Backup: phone/tablet with slides
- [ ] DEMO_ONEPAGER.md printed (emergency reference)
- [ ] List of Q&A answers prepared
- [ ] Demo queries written down

**On Your Laptop:**
- [ ] DEMO_ONEPAGER.md (keep visible during presentation)
- [ ] PRESENTATION_SLIDES.md (speaker notes)
- [ ] CAPSTONE_DEMO.md (detailed reference)
- [ ] Backend running and tested
- [ ] Frontend loaded and ready
- [ ] Code editor with key files open (optional)
- [ ] Terminal for logs (optional)

---

## ⏰ Timing Guide

| Section | Time | Material |
|---------|------|----------|
| Intro | 3 min | PRESENTATION_SLIDES.md: Slides 1-3 |
| How It Works | 6 min | PRESENTATION_SLIDES.md: Slides 4-6 |
| Results | 4 min | PRESENTATION_SLIDES.md: Slides 7-9 |
| **Live Demo** | **5 min** | **Backend + Frontend (Test 2 queries)** |
| Evaluation | 3 min | PRESENTATION_SLIDES.md: Slides 12-13 |
| Impact | 4 min | PRESENTATION_SLIDES.md: Slides 14-16 |
| Summary | 2 min | PRESENTATION_SLIDES.md: Slides 17-18 |
| **Q&A** | **3+ min** | **PRESENTATION_SLIDES.md: Slide 19-20** |
| **TOTAL** | **~30 min** | |

---

## 🚀 You're Ready!

**Status:** All presentation materials prepared ✅

**What you have:**
- ✅ Full detailed presentation (CAPSTONE_DEMO.md)
- ✅ 20 slides with speaker notes (PRESENTATION_SLIDES.md)
- ✅ Quick reference card (DEMO_ONEPAGER.md)
- ✅ Supporting technical docs (DSPY_*, EVALUATION_*, etc.)
- ✅ Live demo tested and working
- ✅ Q&A answers prepared
- ✅ Timing guidance
- ✅ Pro tips & checklists

**What to do now:**
1. Read CAPSTONE_DEMO.md for context
2. Practice with PRESENTATION_SLIDES.md 2-3 times
3. Keep DEMO_ONEPAGER.md as your cheat sheet
4. Test live demos
5. Sleep well before demo day

**You've got this!** 🎯

---

## 📞 Last-Minute Help

**If you're nervous about the presentation:**
- Re-read DEMO_ONEPAGER.md (takes 2 min)
- Remember: You understand this better than anyone
- Focus on the "why" (student learning), not the "how" (technical details)
- Judges care about impact, not perfection

**If demo breaks:**
- Have screenshots prepared as backup
- Talk through what would happen
- Show the evaluation results instead
- Judges will understand

**If you forget a number:**
- It's okay! Have DEMO_ONEPAGER.md visible
- The key number is +17% (mention it multiple times)
- Don't memorize—understand the concepts

---

**Good luck on demo day!** 🎉

*You're presenting an innovative solution to a real problem, with measured improvements, comprehensive documentation, and a clear path forward. That's a capstone project done right.*
