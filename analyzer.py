import re
from textblob import TextBlob

FILLER_WORDS = ['um', 'uh', 'like', 'you know', 'basically', 'literally', 'actually', 'so', 'right', 'okay']

CONFIDENCE_WORDS = ['achieved', 'led', 'managed', 'created', 'developed', 'improved', 'successfully',
                    'accomplished', 'delivered', 'built', 'solved', 'designed', 'implemented', 'increased']

QUESTION_KEYWORDS = {
    0: ['experience', 'background', 'skills', 'worked', 'studied', 'degree', 'years'],
    1: ['strength', 'good at', 'excel', 'best', 'ability', 'capable', 'skill'],
    2: ['hire', 'value', 'contribute', 'bring', 'offer', 'unique', 'benefit'],
    3: ['challenge', 'difficult', 'problem', 'solved', 'handled', 'overcome', 'learned'],
    4: ['future', 'goal', 'aspire', 'grow', 'career', 'plan', 'years'],
    5: ['motivate', 'passion', 'drive', 'inspire', 'enjoy', 'love', 'purpose'],
    6: ['pressure', 'stress', 'deadline', 'cope', 'manage', 'handle', 'calm'],
}


def analyze_nlp(transcript: str, question_index: int = 0) -> dict:
    if not transcript or len(transcript.strip()) < 5:
        return {
            "sentiment_score": 0.5,
            "sentiment_label": "Neutral",
            "filler_count": 0,
            "filler_percentage": 0,
            "confidence_word_count": 0,
            "keyword_relevance": 0,
            "communication_score": 0,
            "word_count": 0,
        }

    blob = TextBlob(transcript.lower())
    words = transcript.lower().split()
    word_count = len(words)

    # Sentiment
    polarity = blob.sentiment.polarity  # -1 to 1
    sentiment_score = (polarity + 1) / 2  # normalize to 0-1
    if polarity > 0.1:
        sentiment_label = "Positive"
    elif polarity < -0.1:
        sentiment_label = "Negative"
    else:
        sentiment_label = "Neutral"

    # Filler words
    filler_count = sum(transcript.lower().count(fw) for fw in FILLER_WORDS)
    filler_percentage = (filler_count / max(word_count, 1)) * 100

    # Confidence words
    confidence_count = sum(transcript.lower().count(cw) for cw in CONFIDENCE_WORDS)

    # Keyword relevance
    keywords = QUESTION_KEYWORDS.get(question_index, [])
    matched = sum(1 for kw in keywords if kw in transcript.lower())
    keyword_relevance = min((matched / max(len(keywords), 1)) * 100, 100)

    # Communication score
    ideal_word_count = 80
    length_score = min(word_count / ideal_word_count, 1.0) * 40
    filler_penalty = max(0, 30 - filler_percentage * 3)
    sentiment_bonus = sentiment_score * 20
    keyword_bonus = keyword_relevance * 0.1
    communication_score = min(length_score + filler_penalty + sentiment_bonus + keyword_bonus, 100)

    return {
        "sentiment_score": round(sentiment_score * 100, 1),
        "sentiment_label": sentiment_label,
        "filler_count": filler_count,
        "filler_percentage": round(filler_percentage, 1),
        "confidence_word_count": confidence_count,
        "keyword_relevance": round(keyword_relevance, 1),
        "communication_score": round(communication_score, 1),
        "word_count": word_count,
    }


def analyze_interview(transcript: str, video_metrics: dict, audio_metrics: dict, question_index: int) -> dict:
    nlp = analyze_nlp(transcript, question_index)

    # Default safe values if metrics not provided
    eye_contact = video_metrics.get('eye_contact', 65)
    facial_confidence = video_metrics.get('facial_confidence', 60)
    attention_score = video_metrics.get('attention_score', 70)
    speaking_confidence = audio_metrics.get('speaking_confidence', 65)
    speech_clarity = audio_metrics.get('speech_clarity', 70)
    speaking_duration = audio_metrics.get('speaking_duration', 30)

    return {
        "nlp": nlp,
        "video": {
            "eye_contact": eye_contact,
            "facial_confidence": facial_confidence,
            "attention_score": attention_score,
        },
        "audio": {
            "speaking_confidence": speaking_confidence,
            "speech_clarity": speech_clarity,
            "speaking_duration": speaking_duration,
        },
        "transcript": transcript,
        "question_index": question_index,
    }