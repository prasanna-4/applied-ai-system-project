"""
Unit tests for the content-based recommender engine.

These tests run without any API key — they only test the pure scoring logic.
"""

import pytest
from src.recommender import Song, UserProfile, Recommender


def make_catalog() -> list:
    return [
        Song(id=1, title="Pop Hit", artist="A", genre="pop", mood="happy",
             energy=0.85, tempo_bpm=120, valence=0.9, danceability=0.8, acousticness=0.15),
        Song(id=2, title="Chill Loop", artist="B", genre="lofi", mood="chill",
             energy=0.38, tempo_bpm=78, valence=0.55, danceability=0.6, acousticness=0.75),
        Song(id=3, title="Metal Storm", artist="C", genre="metal", mood="intense",
             energy=0.97, tempo_bpm=168, valence=0.35, danceability=0.55, acousticness=0.05),
    ]


def make_pop_user() -> UserProfile:
    return UserProfile(
        favorite_genre="pop",
        favorite_mood="happy",
        target_energy=0.85,
        likes_acoustic=False,
    )


class TestRecommender:
    def test_recommend_returns_correct_count(self):
        rec = Recommender(make_catalog())
        results = rec.recommend(make_pop_user(), k=2)
        assert len(results) == 2

    def test_recommend_sorted_by_score_descending(self):
        rec = Recommender(make_catalog())
        results = rec.recommend(make_pop_user(), k=3)
        scores = [score for _, score, _ in results]
        assert scores == sorted(scores, reverse=True)

    def test_genre_match_gives_highest_score(self):
        rec = Recommender(make_catalog())
        results = rec.recommend(make_pop_user(), k=3)
        # Pop song should rank first for a pop user
        assert results[0][0].genre == "pop"

    def test_explain_recommendation_is_non_empty(self):
        rec = Recommender(make_catalog())
        user = make_pop_user()
        song = make_catalog()[0]
        explanation = rec.explain_recommendation(user, song)
        assert isinstance(explanation, str)
        assert len(explanation.strip()) > 0

    def test_genre_match_adds_two_points(self):
        rec = Recommender(make_catalog())
        user = make_pop_user()
        pop_song = make_catalog()[0]
        lofi_song = make_catalog()[1]

        # Manually score: pop song should be ≥2 points higher (genre bonus)
        results = rec.recommend(user, k=3)
        pop_entry = next(r for r in results if r[0].id == pop_song.id)
        lofi_entry = next(r for r in results if r[0].id == lofi_song.id)
        assert pop_entry[1] >= lofi_entry[1] + 2.0

    def test_acoustic_preference_adds_bonus(self):
        rec = Recommender([make_catalog()[1]])  # lofi/acoustic song only
        acoustic_user = UserProfile(
            favorite_genre="lofi", favorite_mood="chill",
            target_energy=0.38, likes_acoustic=True,
        )
        non_acoustic_user = UserProfile(
            favorite_genre="lofi", favorite_mood="chill",
            target_energy=0.38, likes_acoustic=False,
        )
        acoustic_score = rec.recommend(acoustic_user, k=1)[0][1]
        non_acoustic_score = rec.recommend(non_acoustic_user, k=1)[0][1]
        # Acoustic song gets +0.5 bonus for user who likes acoustic
        assert acoustic_score == pytest.approx(non_acoustic_score + 0.5)

    def test_k_larger_than_catalog_returns_all(self):
        rec = Recommender(make_catalog())
        results = rec.recommend(make_pop_user(), k=100)
        assert len(results) == len(make_catalog())
