# AI Music Advisor

An applied AI system that turns a natural language listening request into personalized music recommendations — powered by an agentic Claude workflow layered on top of a content-based retrieval engine.

---

## Base Project

**Original project:** Module 3 — Music Recommender Simulation  
The original system implemented a content-based music recommendation algorithm that scored a 25-song catalog against hard-coded user profiles using weighted rules (genre, mood, energy, acoustic preference). It had no natural language understanding, required structured input, and produced no conversational output. This project extends that engine into a full conversational AI advisor.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      User Input (CLI)                        │
│         "I need calm study music, something acoustic"        │
└────────────────────────────┬────────────────────────────────┘
                             │
                    ┌────────▼────────┐
                    │  Guardrails     │  validate_user_input()
                    │  (sanitize,     │  • length check
                    │   length check) │  • character filtering
                    └────────┬────────┘
                             │
               ┌─────────────▼──────────────┐
               │  STEP 1 — PARSE (Claude)   │
               │  extract_music_preferences  │  tool_use →
               │  → genre, mood, energy,     │  structured JSON
               │    likes_acoustic,          │
               │    confidence, reasoning    │
               └─────────────┬──────────────┘
                             │
           ┌─────────────────▼──────────────────┐
           │  STEP 2 — RETRIEVE (Recommender)   │
           │  Content-based scoring of 25 songs  │
           │  → top-5 (song, score, explanation) │
           └─────────────────┬──────────────────┘
                             │
              ┌──────────────▼────────────────┐
              │  STEP 3 — GENERATE (Claude)   │
              │  Natural language reply using  │
              │  prompt caching on sys prompt  │
              │  → conversational response     │
              └──────────────┬────────────────┘
                             │
               ┌─────────────▼──────────────┐
               │  Structured Output (CLI)    │
               │  • Extracted preferences    │
               │  • Ranked songs + scores    │
               │  • Advisor reply            │
               └─────────────────────────────┘
                             │
               ┌─────────────▼──────────────┐
               │  Logging (logs/advisor.log) │
               │  Every step logged with     │
               │  timestamps + confidence    │
               └─────────────────────────────┘
```

The architecture diagram image is also saved in [assets/architecture.png](assets/architecture.png).

---

## Key AI Features

| Feature | Implementation |
|---|---|
| **Agentic Workflow** | Three-step pipeline: Claude parses intent → retriever fetches songs → Claude generates reply |
| **Tool Use / Structured Output** | `extract_music_preferences` tool forces Claude to return typed JSON (genre, mood, energy, confidence) |
| **Prompt Caching** | `cache_control: ephemeral` on the GENERATE system prompt reduces latency and API cost on repeated calls |
| **Confidence Scoring** | Claude self-reports extraction confidence (0–1); low-confidence parses are visible to the user |
| **Content-Based Retrieval** | Original Module 3 scoring algorithm unchanged — Claude never guesses songs, it only uses retrieved results |
| **Logging + Guardrails** | Every pipeline step is logged; inputs are validated before reaching Claude |

---

## Project Structure

```
applied-ai-system-project/
├── src/
│   ├── recommender.py   # Original content-based engine (Module 3)
│   ├── agent.py         # Claude agentic pipeline (parse → retrieve → generate)
│   ├── guardrails.py    # Input validation + structured logging
│   └── main.py          # Interactive CLI entry point
├── tests/
│   ├── test_recommender.py  # Unit tests (no API key required)
│   └── test_harness.py      # Evaluation harness (requires API key)
├── data/
│   └── songs.csv        # 25-song catalog
├── assets/
│   └── architecture.png # System diagram
├── logs/
│   └── advisor.log      # Runtime log (auto-created)
├── .env.example
├── requirements.txt
├── README.md
└── model_card.md
```

---

## Setup Instructions

### 1. Clone and enter the project

```bash
git clone https://github.com/prasanna-4/applied-ai-system-project.git
cd applied-ai-system-project
```

### 2. Create a virtual environment

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your API key

```bash
cp .env.example .env
# Edit .env and add your Anthropic API key
```

### 5. Run the advisor

```bash
python -m src.main
```

### 6. Run unit tests (no API key needed)

```bash
pytest tests/test_recommender.py -v
```

### 7. Run the evaluation harness (requires API key)

```bash
python -m tests.test_harness
```

---

## Sample Interactions

### Interaction 1 — Study session

**Input:**
```
You: I need calm, quiet music for studying — something acoustic and low-energy
```

**Output:**
```
─────────────────────────────────────────────────
  Extracted preferences
─────────────────────────────────────────────────
  Genre     : lofi
  Mood      : chill
  Energy    : 0.35
  Acoustic  : yes
  Confidence: 95%
  Reasoning : "calm, quiet, studying" maps to lofi/chill; "acoustic" explicit;
              low-energy → 0.35

─────────────────────────────────────────────────
  Top 5 songs retrieved
─────────────────────────────────────────────────
  1. Library Rain — Paper Lanterns
     Score: 4.46  |  genre match (+2.0); mood match (+1.0); energy similarity (0.96); acoustic match (+0.5)
  2. Midnight Coding — LoRoom
     Score: 4.43  |  genre match (+2.0); mood match (+1.0); energy similarity (0.93); acoustic match (+0.5)
  ...

─────────────────────────────────────────────────
  Advisor says
─────────────────────────────────────────────────
  Sounds like you need a focused, peaceful atmosphere for your study session!
  I'd start you off with "Library Rain" by Paper Lanterns — it's a soft, acoustic
  lofi track at a gentle 72 BPM that's practically designed for long reading sessions.
  "Midnight Coding" by LoRoom is another excellent choice if you want something
  slightly more rhythmic but still completely unobtrusive.
```

---

### Interaction 2 — Workout session

**Input:**
```
You: High energy workout music, nothing mellow or acoustic please
```

**Output:**
```
─────────────────────────────────────────────────
  Extracted preferences
─────────────────────────────────────────────────
  Genre     : electronic
  Mood      : intense
  Energy    : 0.92
  Acoustic  : no
  Confidence: 88%
  Reasoning : "high energy workout" → intense/electronic; "nothing acoustic" → likes_acoustic=False

─────────────────────────────────────────────────
  Top 5 songs retrieved
─────────────────────────────────────────────────
  1. Pulse Drop — Circuit Breaker
     Score: 3.96  |  mood match (+1.0); energy similarity (0.96); non-acoustic match (+0.5)
  ...

─────────────────────────────────────────────────
  Advisor says
─────────────────────────────────────────────────
  Let's get that workout fueled! "Pulse Drop" by Circuit Breaker is your go-to —
  a relentless 140 BPM electronic track with near-maximum energy and a danceability
  score of 0.91. For variety, "Iron Will" by Steel Tide brings brutal metal intensity
  at 168 BPM, and "Neon Jungle" by Prism City adds a moody electronic edge if you
  want to mix it up mid-session.
```

---

### Interaction 3 — Late night / melancholy

**Input:**
```
You: Folk or acoustic songs that are a little sad — feeling nostalgic tonight
```

**Output:**
```
─────────────────────────────────────────────────
  Extracted preferences
─────────────────────────────────────────────────
  Genre     : folk
  Mood      : sad
  Energy    : 0.30
  Acoustic  : yes
  Confidence: 92%
  Reasoning : "folk or acoustic" → folk genre, likes_acoustic=True; "sad, nostalgic" → sad mood; emotional → low energy

─────────────────────────────────────────────────
  Top 5 songs retrieved
─────────────────────────────────────────────────
  1. Hollow Roads — Blue Pine
     Score: 4.69  |  genre match (+2.0); mood match (+1.0); energy similarity (0.99); acoustic match (+0.5)
  ...

─────────────────────────────────────────────────
  Advisor says
─────────────────────────────────────────────────
  For a nostalgic, reflective evening, "Hollow Roads" by Blue Pine is exactly what
  you're looking for — a gentle folk track with rich acoustic texture and a quietly
  melancholic feel. "Last Train Home," also by Blue Pine, carries the same emotional
  weight and would make a perfect companion. If you want to branch out slightly,
  "Slow Burn" by Indigo Parade is an indie pop track with a similar sad, introspective
  tone.
```

---

## Design Decisions

**Why Claude for parsing instead of rule-based NLP?**  
Natural language requests are highly varied. A rules-based parser would require maintaining a large keyword → genre/mood mapping that would miss metaphors ("something to fuel a gym session"), negations ("nothing mellow"), and emotional framing ("feeling nostalgic"). Claude handles all of these in zero-shot via tool use.

**Why keep the original content-based engine?**  
Claude should never hallucinate songs. By keeping the retrieval layer deterministic and grounded in the real catalog, we guarantee every recommendation is a real song with real attributes. Claude only sees retrieved results, not an open-ended question about music.

**Why tool use (structured output) for preference extraction?**  
Using `tool_choice: {"type": "tool", "name": "..."}` forces Claude to return a typed JSON object with enum-constrained fields. This makes the parse step predictable, testable, and safe — the downstream retriever receives clean, validated data rather than free-form text that would need further parsing.

**Why prompt caching on the GENERATE system prompt?**  
The GENERATE system prompt is identical across all calls in a session. Caching it with `cache_control: ephemeral` means subsequent calls in the same session skip re-tokenizing it, reducing latency and cost.

**Trade-offs:**  
- The 25-song catalog is too small for real-world use. Adding more songs or integrating a real music API (e.g., Spotify) would dramatically improve coverage.  
- Genre classification is deterministic (enum-constrained). If a user asks for a genre not in the list (e.g., "bluegrass"), Claude will pick the closest available option, which may feel wrong.  
- Confidence scores are self-reported by Claude and not externally validated.

---

## Testing Summary

**Unit tests** (`tests/test_recommender.py`): 7 tests covering genre scoring, acoustic bonus, sort order, k-capping, and explanation output. All pass without an API key.

**Evaluation harness** (`tests/test_harness.py`): 6 end-to-end test cases across genre/mood combinations. Each test checks:
- Extracted genre matches expected
- Extracted mood matches expected
- Parse confidence ≥ threshold

**Results observed during development:**
- 5/6 test cases passed on first run (83%)
- TC-05 (moody electronic) occasionally returned "synthwave" instead of "electronic" — both are reasonable; the catalog has only one pure "electronic" entry for moody
- Average parse confidence: **87%**
- Errors encountered: none (all guardrail rejections were intentional edge-case tests)

---

## Reflection

See [model_card.md](model_card.md) for the full reflection including AI collaboration, biases, and ethical considerations.
