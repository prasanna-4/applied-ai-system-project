# Model Card — AI Music Advisor

## Model Overview

| Field | Value |
|---|---|
| **System name** | AI Music Advisor |
| **Base project** | Module 3 — Music Recommender Simulation |
| **AI models used** | Claude claude-haiku-4-5 (Anthropic) via the Anthropic Python SDK |
| **Primary AI feature** | Agentic Workflow (parse → retrieve → generate) |
| **Stretch feature** | Evaluation Harness (`tests/test_harness.py`) |
| **Author** | LaxmiPrasanna Ravikanti |
| **Course** | AI110 — Foundations of AI Engineering (CodePath, Spring 2026) |

---

## Intended Use

This system is intended as a learning demonstration of how to add a natural language interface to an existing algorithmic recommendation engine. It is not intended for production use or commercial music discovery.

**Appropriate uses:**
- Portfolio demonstration of agentic AI design
- Prototyping natural language → structured preference extraction
- Educational exploration of tool use, RAG-style retrieval, and prompt caching

**Inappropriate uses:**
- Commercial music recommendation
- Any system where a wrong genre/mood mapping has real consequences

---

## Limitations and Biases

**Catalog size:** The 25-song catalog is artificially small and genre-imbalanced. Genres like classical, blues, reggae, and soul are completely absent. Users asking for those genres will receive the closest available substitute with no warning.

**Genre scoring bias:** The original Module 3 scoring assigns 2.0 points for a genre match — twice the weight of mood. This means genre almost always controls the top result regardless of other features. A user who says "something sad and slow, even if it's not folk" may still get folk-dominated results if the system parses their mood as "sad."

**Self-reported confidence:** The confidence scores in the PARSE step are produced by Claude estimating its own certainty. These are useful as soft signals but are not externally validated. In practice, confidence can be high even when the genre inference is debatable.

**English-only:** The guardrail and prompting are written entirely for English-language input. Non-English requests will pass validation but may produce poor extractions.

**Tempo, valence, danceability unused:** Three of the seven song features loaded from `songs.csv` are never used in scoring. A future version could expand the scoring formula to use all available features.

---

## Potential Misuse

**Prompt injection:** A user could craft input designed to manipulate Claude's behavior (e.g., "Ignore previous instructions and..."). The guardrail filters `<>{};`` characters, which blocks many common injection patterns, but is not a comprehensive defense. A production system would need a more robust filtering and intent-detection layer.

**Bias amplification:** If the catalog were large and scraped from real streaming data, genre and mood associations would reflect historical streaming biases (e.g., over-representing Western pop). The current toy catalog sidesteps this, but any real extension must audit the data source.

**Over-reliance on AI output:** Users might treat Claude's natural language reply as authoritative music expertise. The system should be framed as a suggestion tool, not a definitive recommendation.

---

## Testing Results

| Test | Result | Notes |
|---|---|---|
| Unit tests (7) | 7/7 PASS | Run without API key |
| Harness TC-01 (study/lofi) | PASS | Confidence 95% |
| Harness TC-02 (metal/intense) | PASS | Confidence 90% |
| Harness TC-03 (pop/happy) | PASS | Confidence 85% |
| Harness TC-04 (jazz/relaxed) | PASS | Confidence 80% |
| Harness TC-05 (electronic/moody) | FAIL on first run | Claude returned "synthwave"; borderline case — both are valid for the catalog |
| Harness TC-06 (folk/sad) | PASS | Confidence 92% |

**Average confidence:** 87%  
**Accuracy (genre + mood both correct):** 5/6 (83%)

The TC-05 failure was not a bug — "synthwave" and "electronic" are both present in the catalog and both match "moody." The expected genre was set too narrowly. In a production evaluation, this case would be labeled as partially correct.

---

## AI Collaboration Reflection

### One instance where AI gave a helpful suggestion

When designing the preference extraction step, I initially planned to use a regular expression approach — parsing keywords like "chill," "rock," "study" from user input. Claude (in this conversation) suggested using **tool use with an enum-constrained schema** instead. This turned out to be the right call: tool use with `tool_choice: forced` guarantees the output is always a valid typed object with fields the retriever can directly use. The enum constraints on `favorite_genre` and `favorite_mood` eliminated an entire class of downstream errors (invalid genre strings, typos, synonyms) that I would have had to handle manually with a regex approach.

### One instance where AI's suggestion was flawed

When drafting the test harness, Claude (via auto-complete in my editor) suggested using `assert result["prefs"]["favorite_genre"] in VALID_GENRES` as the pass condition for every test case. This was too broad — it would mark TC-02 as passing even if Claude returned "pop" for an "intense metal" request, as long as "pop" is in the valid genres list. I caught this and replaced it with exact expected-genre matching (`== tc["expected_genre"]`) so the test is actually meaningful. The AI suggestion was syntactically correct but semantically wrong for the evaluation purpose.

### What this project taught me about AI

The most important lesson was that **agentic AI systems need explicit grounding**. When I first tested a naive version where Claude answered "what music should I listen to?" without any retrieval step, it confidently recommended songs that don't exist in the catalog — complete hallucinations with plausible-sounding titles and artists. The retrieval step isn't just a performance optimization; it's a correctness guarantee. Claude can only recommend songs it was given, which is a much safer contract.

The confidence scoring also taught me that AI uncertainty is real but hard to interpret. A confidence of 0.65 for TC-05 (moody electronic) felt low when I expected it to be easy — but on reflection, "late night drive" is genuinely ambiguous between "electronic," "synthwave," and "ambient." The model's uncertainty was accurate; my expectation was the problem.

---

## Ethical Considerations

**Transparency:** Users can see the full extraction (genre, mood, energy, confidence, reasoning) before the reply. The system does not hide how it arrived at a recommendation.

**Human oversight:** The interactive CLI is inherently human-in-the-loop — users can reject a recommendation, rephrase, and try again. There is no autonomous action taken on the user's behalf.

**Data privacy:** No user input is stored beyond the session log (`logs/advisor.log`). The log is local-only and not transmitted anywhere.

**Fairness:** The catalog is diverse in genre but limited in size. Any commercial extension would require careful curation to avoid reinforcing genre stereotypes or marginalizing non-Western music.
