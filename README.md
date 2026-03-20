# InterviewIQ — AI Interview Analyzer

A Flask-based web application that simulates a mock interview and analyzes
candidate performance using webcam, microphone, speech recognition, and NLP.

## Quick Start

### 1. Install dependencies

```bash
cd project
pip install -r requirements.txt

# Download TextBlob corpora (one-time)
python -m textblob.download_corpora
```

### 2. Run the app

```bash
python app.py
```

Then open `http://localhost:5000` in **Google Chrome** (required for Web Speech API).

---

## Features

| Feature | Technology |
|---|---|
| Face Detection | OpenCV + MediaPipe (video_analysis.py) |
| Eye Contact Tracking | MediaPipe Face Mesh |
| Speech-to-Text | Web Speech API (browser) |
| NLP Analysis | TextBlob |
| Sentiment Analysis | TextBlob polarity scoring |
| Filler Word Detection | Custom keyword matching |
| Score Calculation | Weighted average (scoring.py) |
| Charts | Chart.js |

## Project Structure

```
project/
├── app.py               ← Flask routes
├── analyzer.py          ← NLP + combined analysis
├── scoring.py           ← Final score calculation
├── speech_analysis.py   ← Server-side speech utilities
├── video_analysis.py    ← OpenCV + MediaPipe analysis
├── requirements.txt
├── templates/
│   ├── index.html       ← Home page
│   ├── interview.html   ← Live interview page
│   └── report.html      ← Performance report
└── static/
    ├── css/style.css
    └── js/script.js     ← Webcam, Speech API, report rendering
```

## Scoring Weights

| Metric | Weight |
|---|---|
| Eye Contact | 20% |
| Confidence | 20% |
| Speech Clarity | 20% |
| Answer Quality | 20% |
| Facial Expression | 20% |

## Enabling Full Video Analysis (OpenCV)

Uncomment the optional deps in `requirements.txt` and install:

```bash
pip install opencv-python mediapipe SpeechRecognition pyaudio moviepy
```

Then in `app.py` you can call `analyze_video_file(path)` from `video_analysis.py`
after saving the recorded video blob to disk.

## Browser Support

- ✅ Google Chrome (recommended — full Web Speech API support)
- ✅ Microsoft Edge
- ⚠️  Firefox (limited speech recognition support)
- ❌ Safari (no Web Speech API)
