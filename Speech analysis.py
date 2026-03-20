"""
speech_analysis.py
Server-side helper (optional). Core speech-to-text is handled
in the browser via the Web Speech API (script.js).
This module processes the resulting transcript to extract audio metrics.
"""

import re

FILLER_WORDS = ['um', 'uh', 'like', 'you know', 'basically', 'literally',
                'actually', 'so yeah', 'right', 'okay so']


def analyze_speech_metrics(transcript: str, duration_seconds: float = 30.0) -> dict:
    """Extract audio/speech metrics from a transcript string."""
    if not transcript:
        return {
            "speaking_confidence": 50,
            "speech_clarity": 50,
            "speaking_duration": duration_seconds,
            "words_per_minute": 0,
            "pause_estimate": 0,
        }

    words = transcript.strip().split()
    word_count = len(words)

    # Words per minute
    minutes = max(duration_seconds / 60, 0.1)
    wpm = word_count / minutes

    # Ideal WPM range: 120-160
    if 100 <= wpm <= 170:
        clarity_score = 85
    elif 80 <= wpm < 100 or 170 < wpm <= 200:
        clarity_score = 65
    else:
        clarity_score = 45

    # Filler word penalty
    filler_hits = sum(transcript.lower().count(fw) for fw in FILLER_WORDS)
    filler_ratio = filler_hits / max(word_count, 1)
    clarity_score = max(clarity_score - filler_ratio * 30, 20)

    # Confidence heuristic: longer sentences, fewer hesitations
    sentences = re.split(r'[.!?]+', transcript)
    avg_sentence_len = word_count / max(len(sentences), 1)
    confidence_score = min(50 + avg_sentence_len * 2 - filler_ratio * 20, 95)

    return {
        "speaking_confidence": round(confidence_score, 1),
        "speech_clarity": round(clarity_score, 1),
        "speaking_duration": round(duration_seconds, 1),
        "words_per_minute": round(wpm, 1),
        "pause_estimate": max(0, round(duration_seconds - (word_count / 2.5), 1)),
    }