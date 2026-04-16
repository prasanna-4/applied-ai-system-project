"""
Agentic workflow for the AI Music Advisor.

Three-step pipeline powered by Claude:
  1. PARSE   — Claude extracts structured UserProfile from natural language input
  2. RETRIEVE — Content-based recommender scores and ranks songs
  3. GENERATE — Claude writes a personalized, natural language recommendation reply

Claude is used with tool_use for structured output in the PARSE step and
prompt caching on the system prompt for the GENERATE step.
"""

import json
import os
from typing import Optional

import anthropic

from src.recommender import Recommender, UserProfile, Song, load_songs
from src.guardrails import get_logger, validate_user_input

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

CATALOG_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "songs.csv")

VALID_GENRES = [
    "pop", "rock", "lofi", "electronic", "jazz", "metal", "hip-hop",
    "r&b", "ambient", "synthwave", "indie pop", "country", "folk",
]
VALID_MOODS = [
    "happy", "chill", "intense", "sad", "moody", "relaxed", "focused",
]

PARSE_TOOL = {
    "name": "extract_music_preferences",
    "description": (
        "Extract the user's music preferences from their natural language input. "
        "Map their description to the closest values from the allowed lists."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "favorite_genre": {
                "type": "string",
                "enum": VALID_GENRES,
                "description": "Best matching genre from the allowed list.",
            },
            "favorite_mood": {
                "type": "string",
                "enum": VALID_MOODS,
                "description": "Best matching mood from the allowed list.",
            },
            "target_energy": {
                "type": "number",
                "description": "Energy level 0.0 (very calm) to 1.0 (very intense).",
                "minimum": 0.0,
                "maximum": 1.0,
            },
            "likes_acoustic": {
                "type": "boolean",
                "description": "True if the user prefers acoustic/organic sound over produced/electronic.",
            },
            "confidence": {
                "type": "number",
                "description": "How confident you are in this extraction (0.0-1.0).",
                "minimum": 0.0,
                "maximum": 1.0,
            },
            "reasoning": {
                "type": "string",
                "description": "Brief explanation of how you mapped the user input to these values.",
            },
        },
        "required": [
            "favorite_genre", "favorite_mood", "target_energy",
            "likes_acoustic", "confidence", "reasoning",
        ],
    },
}

PARSE_SYSTEM = (
    "You are a music preference analyst. Your job is to read a user's description "
    "of what they want to listen to and extract structured preferences using the "
    "provided tool. Always call the tool — never reply in plain text. "
    "If the user's request is ambiguous, make the most reasonable inference and "
    "reflect that uncertainty in the confidence score."
)

GENERATE_SYSTEM = (
    "You are an enthusiastic and knowledgeable music advisor. "
    "You receive a user's listening request and a list of song recommendations "
    "that were selected by a content-based algorithm. Your job is to write a "
    "warm, concise response (3-5 sentences) that:\n"
    "- Acknowledges what the user described\n"
    "- Introduces the top recommendation naturally\n"
    "- Mentions 1-2 additional picks briefly\n"
    "- Stays conversational and avoids bullet points\n"
    "Do not make up songs or artists not in the provided list."
)


class MusicAdvisorAgent:
    """
    Orchestrates the three-step agentic pipeline:
      parse → retrieve → generate
    """

    def __init__(self, catalog_path: str = CATALOG_PATH):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "Missing ANTHROPIC_API_KEY environment variable. "
                "Set it in your .env file or shell."
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.songs = load_songs(catalog_path)
        self.recommender = Recommender(self.songs)
        self.logger = get_logger("agent")

    # ------------------------------------------------------------------
    # Step 1 — PARSE
    # ------------------------------------------------------------------

    def parse_preferences(self, user_input: str) -> dict:
        """
        Uses Claude with tool_use to extract a structured UserProfile dict
        from the user's natural language request.

        Returns a dict with keys: favorite_genre, favorite_mood,
        target_energy, likes_acoustic, confidence, reasoning.
        """
        self.logger.info("PARSE | input=%r", user_input)

        response = self.client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=PARSE_SYSTEM,
            tools=[PARSE_TOOL],
            tool_choice={"type": "tool", "name": "extract_music_preferences"},
            messages=[{"role": "user", "content": user_input}],
        )

        # Extract the tool result block
        tool_use_block = next(
            (b for b in response.content if b.type == "tool_use"), None
        )
        if tool_use_block is None:
            raise ValueError("Claude did not call the extraction tool.")

        prefs = tool_use_block.input
        self.logger.info(
            "PARSE | genre=%s mood=%s energy=%.2f acoustic=%s confidence=%.2f",
            prefs["favorite_genre"], prefs["favorite_mood"],
            prefs["target_energy"], prefs["likes_acoustic"], prefs["confidence"],
        )
        return prefs

    # ------------------------------------------------------------------
    # Step 2 — RETRIEVE
    # ------------------------------------------------------------------

    def retrieve_songs(self, prefs: dict, k: int = 5) -> list:
        """
        Runs the content-based recommender against the parsed preferences
        and returns the top-k (song, score, explanation) tuples.
        """
        profile = UserProfile(
            favorite_genre=prefs["favorite_genre"],
            favorite_mood=prefs["favorite_mood"],
            target_energy=prefs["target_energy"],
            likes_acoustic=prefs["likes_acoustic"],
        )
        results = self.recommender.recommend(profile, k=k)
        self.logger.info(
            "RETRIEVE | top song=%r score=%.2f",
            results[0][0].title if results else "none",
            results[0][1] if results else 0.0,
        )
        return results

    # ------------------------------------------------------------------
    # Step 3 — GENERATE
    # ------------------------------------------------------------------

    def generate_response(
        self, user_input: str, prefs: dict, results: list
    ) -> str:
        """
        Calls Claude to write a natural language recommendation based on
        the retrieved songs. Uses prompt caching on the system prompt.
        """
        song_lines = []
        for i, (song, score, explanation) in enumerate(results, start=1):
            song_lines.append(
                f"{i}. \"{song.title}\" by {song.artist} "
                f"(genre: {song.genre}, mood: {song.mood}, "
                f"energy: {song.energy:.2f}, score: {score:.2f})"
            )
        songs_block = "\n".join(song_lines)

        user_message = (
            f"User request: {user_input}\n\n"
            f"Extracted preferences: genre={prefs['favorite_genre']}, "
            f"mood={prefs['favorite_mood']}, energy={prefs['target_energy']:.2f}, "
            f"acoustic={'yes' if prefs['likes_acoustic'] else 'no'}\n\n"
            f"Recommended songs:\n{songs_block}"
        )

        response = self.client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            system=[
                {
                    "type": "text",
                    "text": GENERATE_SYSTEM,
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            messages=[{"role": "user", "content": user_message}],
        )

        reply = response.content[0].text.strip()
        self.logger.info("GENERATE | reply_len=%d chars", len(reply))
        return reply

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def advise(self, user_input: str, k: int = 5) -> dict:
        """
        Full pipeline: validate → parse → retrieve → generate.

        Returns a dict with:
          - user_input: original text
          - prefs: extracted preferences with confidence + reasoning
          - recommendations: list of (song, score, explanation)
          - reply: Claude's natural language response
        """
        # Guardrail: validate and sanitize input
        cleaned = validate_user_input(user_input)

        prefs = self.parse_preferences(cleaned)
        results = self.retrieve_songs(prefs, k=k)
        reply = self.generate_response(cleaned, prefs, results)

        return {
            "user_input": cleaned,
            "prefs": prefs,
            "recommendations": results,
            "reply": reply,
        }
