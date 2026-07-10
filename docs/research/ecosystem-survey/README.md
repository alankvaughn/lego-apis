# README — LEGO Data Ecosystem Research: Document Guide

This research thread produced five source documents and one active reference document derived from them. This README explains what each one is, where it came from, how much to trust it, and which one to reach for depending on what you need.

---

## The documents

### Active reference (reach for this first)

**`lego-data-reference.md`** — one level up at `docs/research/lego-data-reference.md`

The active consultation document. Organized by topic rather than by source. Each entry names the authoritative source for that topic, the assumptions baked in, caveats or unknowns, and — where unknowns exist — a verification hypothesis. This is what you open when designing or building something that touches LEGO data. It grows as new topics are encountered.

Not a replacement for the research archive below — it's a working projection of it. The research archive is what you check when the "why" behind a call matters.

---

### Research archive (the backing material)

#### 1. `lego-data-ecosystem.md` — the original survey

Produced first, from direct primary-source web research (official documentation, organizations' own sites, historical records). Organized around five research questions: official LEGO data, community sources, data lineage, update cadence, and APIs. Solid and accurate as far as it goes, but written before any cross-checking against independent takes, so it doesn't flag its own uncertainty or contested points.

#### 2. `deep-research-report.md` — an independently-produced alternate survey

Arrived as outside input, not produced as part of this thread. Dense, well-organized, and largely corroborates document 1. Its main weakness: it's full of unrendered citation tokens (`citeturnXsearchY...`) that look like leftover markup from another AI research tool's citation system — meaning its specific numbers and quotes are *asserted*, not independently checkable from the text alone. Several of its claims are novel and plausible but unverified.

#### 3. `LEGO-Data-Ecosystem-Survey.txt` — a second alternate survey

Also arrived as outside input. Much more generic and templated, with no citations. Contains at least two apparent factual errors when checked against document 1's directly-verified material (its characterization of New Elementary and its characterization of Brick Insights).

#### 4. `lego-ecosystem-assessment.md` — the comparison/reconciliation

A systematic diff of documents 2 and 3 against document 1: what each new document adds, where they contradict each other or document 1, how document 1 should be updated, and what open questions remain. The narrative version of the comparison.

#### 5. `lego-ecosystem-master-v2.md` — the rebuilt master reference

The result of folding document 4's conclusions back into a single document, restructured specifically to preserve confidence levels rather than flatten everything into uniform-sounding prose. Every non-trivial claim is tagged **[Verified]**, **[Corroborated]**, **[Single-source]**, **[Contested]**, or **[Rejected]**. Carries an explicit 9-item open-questions backlog and a "rejected claims" section for transparency. This is the primary archive.

---

## How they relate to each other

```
Documents 1–3 (survey inputs, varying quality and provenance)
          │
          ▼
Document 4 (assessment — the diff/reconciliation)
          │
          ▼
Document 5 (master v2 — rebuilt, confidence-tagged archive)
          │
          ▼
lego-data-reference.md (active reference — topic-indexed working document)
```

Documents 1–5 are the research trail. The reference document is the thing you actually use.

---

## Which one to reach for

- **Designing or building something that touches LEGO data?** → `lego-data-reference.md` (one level up)
- **Need the reasoning behind a specific confidence call?** → Document 5 (`lego-ecosystem-master-v2.md`)
- **Want to see what changed between passes and why?** → Document 4 (`lego-ecosystem-assessment.md`)
- **Curious what the alternate sources actually said in their own framing?** → Documents 2 and 3 directly
- **Want one solid pass with no contradiction-tracking overhead?** → Document 1 (`lego-data-ecosystem.md`) — still accurate, just not aware of the disagreements surfaced later

---

## Important limitation of this whole document set

The confidence tags in document 5 (and inherited by the reference document) are only as good as what they're built on. **[Verified]** means a primary source was directly retrieved and read — not that every detail was re-derived from scratch. **[Corroborated]** means two of the three input documents agree, which increases confidence but is not the same as independent fact-checking — two AI-produced documents can converge on the same wrong answer if they drew on similar training data or made similar inferential leaps. Document 3 has no citations. Document 2's citation tokens don't resolve to checkable sources from the text alone.

Treat **[Verified]** items as solid, **[Corroborated]** items as good-but-not-bulletproof, and **[Single-source]**/**[Contested]** items as a research backlog, not a settled record. The Verification Queue in `lego-data-reference.md` is the action list for resolving those open items before building on them.
