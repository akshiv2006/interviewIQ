def calculate_scores(analyses: list) -> dict:
    if not analyses:
        return {}

    totals = {
        "eye_contact": [],
        "facial_confidence": [],
        "attention_score": [],
        "speaking_confidence": [],
        "speech_clarity": [],
        "communication_score": [],
        "sentiment_score": [],
        "keyword_relevance": [],
        "filler_percentage": [],
        "word_count": [],
    }

    transcripts = []
    filler_counts = []

    for a in analyses:
        video = a.get("video", {})
        audio = a.get("audio", {})
        nlp = a.get("nlp", {})

        totals["eye_contact"].append(video.get("eye_contact", 65))
        totals["facial_confidence"].append(video.get("facial_confidence", 60))
        totals["attention_score"].append(video.get("attention_score", 70))
        totals["speaking_confidence"].append(audio.get("speaking_confidence", 65))
        totals["speech_clarity"].append(audio.get("speech_clarity", 70))
        totals["communication_score"].append(nlp.get("communication_score", 60))
        totals["sentiment_score"].append(nlp.get("sentiment_score", 50))
        totals["keyword_relevance"].append(nlp.get("keyword_relevance", 50))
        totals["filler_percentage"].append(nlp.get("filler_percentage", 5))
        totals["word_count"].append(nlp.get("word_count", 50))
        filler_counts.append(nlp.get("filler_count", 0))
        transcripts.append(a.get("transcript", ""))

    def avg(lst):
        return round(sum(lst) / len(lst), 1) if lst else 0

    eye_contact_avg = avg(totals["eye_contact"])
    facial_confidence_avg = avg(totals["facial_confidence"])
    attention_avg = avg(totals["attention_score"])
    speaking_conf_avg = avg(totals["speaking_confidence"])
    speech_clarity_avg = avg(totals["speech_clarity"])
    communication_avg = avg(totals["communication_score"])
    sentiment_avg = avg(totals["sentiment_score"])
    keyword_avg = avg(totals["keyword_relevance"])
    filler_pct_avg = avg(totals["filler_percentage"])

    # Weighted final score
    # Eye Contact: 20%, Confidence: 20%, Speech Clarity: 20%, Answer Quality: 20%, Facial Expression: 20%
    confidence_combined = (speaking_conf_avg + facial_confidence_avg) / 2
    answer_quality = (communication_avg * 0.5 + keyword_avg * 0.3 + sentiment_avg * 0.2)
    overall = round(
        eye_contact_avg * 0.20 +
        confidence_combined * 0.20 +
        speech_clarity_avg * 0.20 +
        answer_quality * 0.20 +
        attention_avg * 0.20,
        1
    )

    # Generate tips
    tips = []
    improvements = []

    if eye_contact_avg < 60:
        improvements.append("Maintain better eye contact with the camera")
    else:
        tips.append("Good eye contact maintained")

    if filler_pct_avg > 8:
        improvements.append(f"Reduce filler words — detected {sum(filler_counts)} total fillers")
    else:
        tips.append("Minimal use of filler words")

    if speech_clarity_avg < 65:
        improvements.append("Speak more clearly and at a measured pace")
    else:
        tips.append("Clear and articulate speech")

    if speaking_conf_avg < 60:
        improvements.append("Project more confidence in your voice")
    else:
        tips.append("Confident speaking tone")

    if keyword_avg < 50:
        improvements.append("Focus your answers more directly on the question asked")
    else:
        tips.append("Relevant and on-topic responses")

    if avg(totals["word_count"]) < 30:
        improvements.append("Provide more detailed answers — aim for 60-100 words per response")

    return {
        "scores": {
            "eye_contact": eye_contact_avg,
            "confidence": round(confidence_combined, 1),
            "speech_clarity": speech_clarity_avg,
            "answer_quality": round(answer_quality, 1),
            "facial_expression": facial_confidence_avg,
            "overall": overall,
        },
        "details": {
            "sentiment": sentiment_avg,
            "keyword_relevance": keyword_avg,
            "communication": communication_avg,
            "attention": attention_avg,
            "filler_percentage": round(filler_pct_avg, 1),
            "avg_word_count": round(avg(totals["word_count"]), 0),
            "total_filler_words": sum(filler_counts),
        },
        "tips": tips,
        "improvements": improvements,
        "questions_answered": len(analyses),
        "transcripts": transcripts,
    }