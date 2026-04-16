"""
AI Music Advisor — interactive CLI.

Run with:
    python -m src.main

The advisor accepts a natural language request, runs the three-step agentic
pipeline (parse → retrieve → generate), and prints a personalized reply.
Type 'quit' or 'exit' to stop.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

from src.agent import MusicAdvisorAgent
from src.guardrails import get_logger, validate_user_input

BANNER = """
╔══════════════════════════════════════════════════════╗
║          🎵  AI Music Advisor  🎵                    ║
║  Tell me what you want to listen to right now.       ║
║  Type 'quit' to exit.                                ║
╚══════════════════════════════════════════════════════╝
"""

EXAMPLE_PROMPTS = [
    "I'm studying late and need something calm to keep me focused",
    "Give me high-energy workout music, nothing acoustic",
    "I'm feeling a bit melancholy — something slow and emotional",
    "Fun happy pop songs for a road trip with friends",
]


def print_results(result: dict) -> None:
    """Pretty-prints the full pipeline output."""
    prefs = result["prefs"]
    recs = result["recommendations"]

    print(f"\n{'─'*56}")
    print(f"  Extracted preferences")
    print(f"{'─'*56}")
    print(f"  Genre     : {prefs['favorite_genre']}")
    print(f"  Mood      : {prefs['favorite_mood']}")
    print(f"  Energy    : {prefs['target_energy']:.2f}")
    print(f"  Acoustic  : {'yes' if prefs['likes_acoustic'] else 'no'}")
    print(f"  Confidence: {prefs['confidence']:.0%}")
    print(f"  Reasoning : {prefs['reasoning']}")

    print(f"\n{'─'*56}")
    print(f"  Top {len(recs)} songs retrieved")
    print(f"{'─'*56}")
    for i, (song, score, explanation) in enumerate(recs, start=1):
        print(f"  {i}. {song.title} — {song.artist}")
        print(f"     Score: {score:.2f}  |  {explanation}")

    print(f"\n{'─'*56}")
    print(f"  Advisor says")
    print(f"{'─'*56}")
    print(f"  {result['reply']}")
    print()


def main() -> None:
    logger = get_logger("main")

    print(BANNER)
    print("  Example requests:")
    for ex in EXAMPLE_PROMPTS:
        print(f"    • {ex}")
    print()

    try:
        agent = MusicAdvisorAgent()
    except RuntimeError as e:
        print(f"[ERROR] {e}")
        sys.exit(1)

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if user_input.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break

        if not user_input:
            continue

        try:
            validate_user_input(user_input)
        except ValueError as e:
            print(f"[Guardrail] {e}\n")
            continue

        try:
            result = agent.advise(user_input)
            print_results(result)
        except Exception as e:
            logger.error("Pipeline error: %s", e, exc_info=True)
            print(f"[ERROR] Something went wrong: {e}\n")


if __name__ == "__main__":
    main()
