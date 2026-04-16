"""
Evaluation test harness for the AI Music Advisor.

Runs predefined test cases through the full pipeline (requires ANTHROPIC_API_KEY)
and prints a pass/fail summary with confidence scores.

Usage:
    python -m tests.test_harness

Each test case defines:
  - input: natural language request
  - expected_genre: expected dominant genre in top recommendation
  - expected_mood:  expected mood in top recommendation (optional, None = skip)
  - min_confidence: minimum acceptable parse confidence
"""

import os
import sys
import time

from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------

TEST_CASES = [
    {
        "id": "TC-01",
        "input": "I need calm, quiet music for studying — something acoustic and low-energy",
        "expected_genre": "lofi",
        "expected_mood": "chill",
        "min_confidence": 0.7,
        "description": "Study / low-energy / acoustic request",
    },
    {
        "id": "TC-02",
        "input": "Give me the most intense, high-energy metal or rock music you have",
        "expected_genre": "metal",
        "expected_mood": "intense",
        "min_confidence": 0.8,
        "description": "High-energy / intense genre request",
    },
    {
        "id": "TC-03",
        "input": "Something happy and danceable for a Saturday morning",
        "expected_genre": "pop",
        "expected_mood": "happy",
        "min_confidence": 0.65,
        "description": "Happy / dance / pop request",
    },
    {
        "id": "TC-04",
        "input": "Jazz or blues, something smooth and relaxed after a long day",
        "expected_genre": "jazz",
        "expected_mood": "relaxed",
        "min_confidence": 0.7,
        "description": "Explicit genre + relaxed mood",
    },
    {
        "id": "TC-05",
        "input": "Moody electronic vibes for a late night drive",
        "expected_genre": "electronic",
        "expected_mood": "moody",
        "min_confidence": 0.65,
        "description": "Mood-first / electronic request",
    },
    {
        "id": "TC-06",
        "input": "Folk or acoustic songs that are a little sad — feeling nostalgic",
        "expected_genre": "folk",
        "expected_mood": "sad",
        "min_confidence": 0.7,
        "description": "Emotional / acoustic / folk request",
    },
]

# ---------------------------------------------------------------------------
# Harness runner
# ---------------------------------------------------------------------------


def run_harness() -> None:
    try:
        from src.agent import MusicAdvisorAgent
    except RuntimeError as e:
        print(f"[SETUP ERROR] {e}")
        sys.exit(1)

    try:
        agent = MusicAdvisorAgent()
    except RuntimeError as e:
        print(f"[SETUP ERROR] {e}")
        sys.exit(1)

    print("\n" + "=" * 62)
    print("  AI Music Advisor — Evaluation Harness")
    print("=" * 62)
    print(f"  Running {len(TEST_CASES)} test cases...\n")

    results_summary = []

    for tc in TEST_CASES:
        print(f"  [{tc['id']}] {tc['description']}")
        print(f"        Input: \"{tc['input'][:60]}...\"" if len(tc['input']) > 60
              else f"        Input: \"{tc['input']}\"")

        try:
            t0 = time.time()
            result = agent.advise(tc["input"], k=5)
            elapsed = time.time() - t0

            prefs = result["prefs"]
            top_song, top_score, _ = result["recommendations"][0]

            # Evaluate
            genre_ok = prefs["favorite_genre"] == tc["expected_genre"]
            mood_ok = (
                tc["expected_mood"] is None
                or prefs["favorite_mood"] == tc["expected_mood"]
            )
            conf_ok = prefs["confidence"] >= tc["min_confidence"]

            passed = genre_ok and mood_ok and conf_ok
            status = "PASS" if passed else "FAIL"

            failures = []
            if not genre_ok:
                failures.append(
                    f"genre={prefs['favorite_genre']} (expected {tc['expected_genre']})"
                )
            if not mood_ok:
                failures.append(
                    f"mood={prefs['favorite_mood']} (expected {tc['expected_mood']})"
                )
            if not conf_ok:
                failures.append(
                    f"confidence={prefs['confidence']:.2f} < {tc['min_confidence']}"
                )

            results_summary.append(
                {
                    "id": tc["id"],
                    "status": status,
                    "confidence": prefs["confidence"],
                    "top_song": f"{top_song.title} — {top_song.artist}",
                    "elapsed": elapsed,
                    "failures": failures,
                }
            )

            print(f"        Status    : {status}")
            print(f"        Genre     : {prefs['favorite_genre']} ({'✓' if genre_ok else '✗'})")
            print(f"        Mood      : {prefs['favorite_mood']} ({'✓' if mood_ok else '✗'})")
            print(f"        Confidence: {prefs['confidence']:.0%} ({'✓' if conf_ok else '✗'})")
            print(f"        Top song  : {top_song.title} — {top_song.artist} (score {top_score:.2f})")
            print(f"        Elapsed   : {elapsed:.1f}s")
            if failures:
                print(f"        Failures  : {'; '.join(failures)}")
            print()

        except Exception as e:
            print(f"        [ERROR] {e}\n")
            results_summary.append(
                {"id": tc["id"], "status": "ERROR", "confidence": 0, "failures": [str(e)]}
            )

    # Summary
    passed = sum(1 for r in results_summary if r["status"] == "PASS")
    failed = sum(1 for r in results_summary if r["status"] == "FAIL")
    errors = sum(1 for r in results_summary if r["status"] == "ERROR")
    avg_conf = (
        sum(r["confidence"] for r in results_summary if r["confidence"] > 0)
        / max(1, len([r for r in results_summary if r["confidence"] > 0]))
    )

    print("=" * 62)
    print(f"  RESULTS: {passed} passed / {failed} failed / {errors} errors  "
          f"out of {len(TEST_CASES)} total")
    print(f"  Average parse confidence: {avg_conf:.0%}")
    print("=" * 62 + "\n")

    sys.exit(0 if failed == 0 and errors == 0 else 1)


if __name__ == "__main__":
    run_harness()
