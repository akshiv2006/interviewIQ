/* ============================================
   InterviewIQ — Main JavaScript
   Handles: Webcam, Speech Recognition, Timer,
            API calls, Report rendering
   ============================================ */

// ─── PAGE DETECTION ───────────────────────────
const page = document.body.classList.contains('interview-page') ? 'interview'
           : document.body.classList.contains('report-page') ? 'report'
           : 'home';

// ─── HOME PAGE INIT ───────────────────────────
if (page === 'home') {
  // Animate progress bars on load
  document.querySelectorAll('.fc-fill').forEach(el => {
    const width = el.style.width;
    el.style.width = '0';
    setTimeout(() => { el.style.width = width; el.style.transition = 'width 1.2s ease'; }, 300);
  });
}

// ─── INTERVIEW PAGE ───────────────────────────
if (page === 'interview') {
  let currentQuestion = 0;
  let mediaStream = null;
  let recognition = null;
  let timerInterval = null;
  let timeLeft = 120; // 2 minutes per question
  let currentTranscript = '';
  let recordingStartTime = null;
  let isRecording = false;
  const analyses = [];

  // Elements
  const permScreen    = document.getElementById('permScreen');
  const interviewUI   = document.getElementById('interviewUI');
  const procScreen    = document.getElementById('processingScreen');
  const grantBtn      = document.getElementById('grantPermBtn');
  const webcamFeed    = document.getElementById('webcamFeed');
  const qText         = document.getElementById('questionText');
  const qNumberLabel  = document.getElementById('qNumberLabel');
  const qCurrentEl    = document.getElementById('qCurrent');
  const qTotalEl      = document.getElementById('qTotal');
  const qProgFill     = document.getElementById('qProgFill');
  const timerVal      = document.getElementById('timerVal');
  const timerDisplay  = document.getElementById('timerDisplay');
  const transcriptEl  = document.getElementById('transcriptDisplay');
  const startBtn      = document.getElementById('startRecordBtn');
  const stopBtn       = document.getElementById('stopRecordBtn');
  const skipBtn       = document.getElementById('skipBtn');
  const statusMsg     = document.getElementById('statusMsg');
  const liveEye       = document.getElementById('liveEye');
  const liveMood      = document.getElementById('liveMood');

  qTotalEl.textContent = QUESTIONS.length;

  // ── Grant permission
  grantBtn.addEventListener('click', async () => {
    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      webcamFeed.srcObject = mediaStream;
      permScreen.classList.add('hidden');
      interviewUI.classList.remove('hidden');
      loadQuestion(0);
      startLiveMetricsSimulation();
      setStatus('Click "Start Recording" when you are ready to answer.', '');
    } catch (err) {
      alert('Camera/microphone access denied. Please allow access and refresh.');
    }
  });

  // ── Load question
  function loadQuestion(index) {
    currentQuestion = index;
    qText.textContent = QUESTIONS[index];
    qNumberLabel.textContent = `Q${index + 1}`;
    qCurrentEl.textContent = index + 1;
    const pct = ((index) / QUESTIONS.length) * 100;
    qProgFill.style.width = pct + '%';
    currentTranscript = '';
    transcriptEl.textContent = 'Your spoken words will appear here as you talk...';
    transcriptEl.classList.remove('active');
    resetTimer();
    setStatus('Click "Start Recording" when you are ready to answer.', '');
  }

  // ── Timer
  function resetTimer() {
    clearInterval(timerInterval);
    timeLeft = 120;
    updateTimerDisplay();
    timerDisplay.className = 'timer-badge';
  }

  function startTimer() {
    timerInterval = setInterval(() => {
      timeLeft--;
      updateTimerDisplay();
      if (timeLeft <= 30) timerDisplay.className = 'timer-badge warning';
      if (timeLeft <= 10) timerDisplay.className = 'timer-badge urgent';
      if (timeLeft <= 0) {
        clearInterval(timerInterval);
        if (isRecording) stopRecording();
      }
    }, 1000);
  }

  function updateTimerDisplay() {
    const m = Math.floor(timeLeft / 60).toString().padStart(2, '0');
    const s = (timeLeft % 60).toString().padStart(2, '0');
    timerVal.textContent = `${m}:${s}`;
  }

  // ── Speech Recognition
  function startSpeechRecognition() {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) {
      setStatus('Speech recognition not supported in this browser. Try Chrome.', 'error');
      return;
    }
    recognition = new SpeechRec();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = 'en-US';

    recognition.onresult = (e) => {
      let interim = '';
      let final = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        if (e.results[i].isFinal) {
          final += e.results[i][0].transcript + ' ';
        } else {
          interim += e.results[i][0].transcript;
        }
      }
      currentTranscript += final;
      transcriptEl.textContent = currentTranscript + interim;
      transcriptEl.classList.add('active');
    };

    recognition.onerror = (e) => {
      if (e.error !== 'no-speech') setStatus('Speech error: ' + e.error, 'error');
    };

    recognition.start();
  }

  // ── Start/Stop Recording
  startBtn.addEventListener('click', () => {
    isRecording = true;
    recordingStartTime = Date.now();
    startBtn.classList.add('hidden');
    stopBtn.classList.remove('hidden');
    skipBtn.disabled = true;
    startTimer();
    startSpeechRecognition();
    setStatus('🔴 Recording... Speak your answer clearly.', 'success');
  });

  stopBtn.addEventListener('click', stopRecording);
  skipBtn.addEventListener('click', () => {
    if (isRecording) stopRecording();
    else nextQuestion();
  });

  function stopRecording() {
    isRecording = false;
    clearInterval(timerInterval);
    if (recognition) { try { recognition.stop(); } catch(e) {} }

    const duration = recordingStartTime ? (Date.now() - recordingStartTime) / 1000 : 30;

    stopBtn.classList.add('hidden');
    startBtn.classList.add('hidden');
    skipBtn.disabled = false;
    setStatus('⏳ Analyzing your response...', '');

    // Build simulated metrics (in a full deployment, real OpenCV data comes here)
    const videoMetrics = getSimulatedVideoMetrics();
    const audioMetrics = getSimulatedAudioMetrics(currentTranscript, duration);

    // Send to Flask
    fetch('/api/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        transcript: currentTranscript.trim(),
        video_metrics: videoMetrics,
        audio_metrics: audioMetrics,
        question_index: currentQuestion,
        duration: duration,
      })
    })
    .then(r => r.json())
    .then(data => {
      analyses.push(data);
      setStatus('✅ Answer recorded!', 'success');
      setTimeout(nextQuestion, 1200);
    })
    .catch(() => {
      // Fallback: still save what we have
      analyses.push({
        transcript: currentTranscript,
        video: videoMetrics,
        audio: audioMetrics,
        nlp: { communication_score: 50, sentiment_score: 50, keyword_relevance: 50, filler_count: 0, filler_percentage: 0, word_count: currentTranscript.split(' ').length },
        question_index: currentQuestion,
      });
      setTimeout(nextQuestion, 800);
    });
  }

  function nextQuestion() {
    if (currentQuestion + 1 >= QUESTIONS.length) {
      finishInterview();
    } else {
      loadQuestion(currentQuestion + 1);
      startBtn.classList.remove('hidden');
      stopBtn.classList.add('hidden');
    }
  }

  // ── Finish interview
  function finishInterview() {
    interviewUI.classList.add('hidden');
    procScreen.classList.remove('hidden');

    // Animate processing steps
    const steps = ['ps1', 'ps2', 'ps3', 'ps4'];
    steps.forEach((id, i) => {
      setTimeout(() => {
        document.getElementById(id).classList.add('active');
        if (i > 0) document.getElementById(steps[i-1]).classList.remove('active');
        document.getElementById(steps[i-1])?.classList.add('done');
      }, i * 800);
    });

    setTimeout(() => {
      fetch('/api/final_report', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ analyses }),
      })
      .then(r => r.json())
      .then(data => { window.location.href = '/report/' + (data.report_id || ''); })
      .catch(() => { window.location.href = '/dashboard'; });
    }, 3600);
  }

  // ── Simulated metrics (replace with real OpenCV data in production)
  function getSimulatedVideoMetrics() {
    return {
      eye_contact: 55 + Math.random() * 35,
      facial_confidence: 50 + Math.random() * 40,
      attention_score: 60 + Math.random() * 30,
    };
  }

  function getSimulatedAudioMetrics(transcript, duration) {
    const words = transcript.trim().split(/\s+/).length;
    const wpm = duration > 0 ? (words / (duration / 60)) : 100;
    const clarity = wpm > 80 && wpm < 180 ? 70 + Math.random() * 20 : 45 + Math.random() * 20;
    return {
      speaking_confidence: 55 + Math.random() * 35,
      speech_clarity: clarity,
      speaking_duration: Math.round(duration),
    };
  }

  // ── Live metrics simulation (visual feedback)
  function startLiveMetricsSimulation() {
    let eyeVal = 70;
    let moodVal = 65;
    setInterval(() => {
      eyeVal = Math.max(20, Math.min(99, eyeVal + (Math.random() - 0.45) * 8));
      moodVal = Math.max(30, Math.min(95, moodVal + (Math.random() - 0.45) * 6));
      liveEye.textContent = Math.round(eyeVal) + '%';
      liveMood.textContent = Math.round(moodVal) + '%';
      liveEye.style.color = eyeVal > 60 ? 'var(--accent2)' : eyeVal > 40 ? 'var(--warn)' : 'var(--danger)';
    }, 1500);
  }

  function setStatus(msg, type) {
    statusMsg.textContent = msg;
    statusMsg.className = 'status-msg' + (type ? ' ' + type : '');
  }
}

// ─── REPORT PAGE ──────────────────────────────
if (page === 'report') {
  // Set date
  const dateEl = document.getElementById('reportDate');
  if (dateEl) dateEl.textContent = new Date().toLocaleDateString('en-US', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' });

  const R = (typeof reportData !== 'undefined') ? reportData : null;
  if (!R || !R.scores) {
    document.querySelector('.report-container').innerHTML +=
      '<div style="text-align:center;padding:40px;color:var(--text-muted)">No report data found. <a href="/interview" style="color:var(--accent)">Start an interview first.</a></div>';
  } else {
    renderReport(R);
  }

  function renderReport(data) {
    const scores = data.scores || {};
    const details = data.details || {};
    const tips = data.tips || [];
    const improvements = data.improvements || [];

    // Overall ring animation
    const overall = scores.overall || 0;
    const ring = document.getElementById('scoreRingFill');
    const scoreDisplay = document.getElementById('overallScoreDisplay');
    const circumference = 314;
    setTimeout(() => {
      ring.style.transition = 'stroke-dashoffset 1.5s ease';
      ring.style.strokeDashoffset = circumference - (circumference * overall / 100);
      let count = 0;
      const counter = setInterval(() => {
        count = Math.min(count + 1, Math.round(overall));
        scoreDisplay.textContent = count;
        if (count >= Math.round(overall)) clearInterval(counter);
      }, 15);
    }, 300);

    // Grade
    const gradeEl = document.getElementById('overallGrade');
    if (overall >= 80) { gradeEl.textContent = 'Excellent ✨'; gradeEl.style.color = 'var(--good)'; }
    else if (overall >= 65) { gradeEl.textContent = 'Good 👍'; gradeEl.style.color = 'var(--accent)'; }
    else if (overall >= 50) { gradeEl.textContent = 'Average 📈'; gradeEl.style.color = 'var(--warn)'; }
    else { gradeEl.textContent = 'Needs Work 💪'; gradeEl.style.color = 'var(--danger)'; }

    // Score Cards
    const cardDefs = [
      { id: 'eye', key: 'eye_contact', label: 'Eye Contact' },
      { id: 'conf', key: 'confidence', label: 'Confidence' },
      { id: 'speech', key: 'speech_clarity', label: 'Speech Clarity' },
      { id: 'answer', key: 'answer_quality', label: 'Answer Quality' },
      { id: 'face', key: 'facial_expression', label: 'Facial Expr.' },
    ];

    cardDefs.forEach(({ id, key }) => {
      const val = scores[key] || 0;
      const valEl = document.getElementById(`sc-${id}-val`);
      const barEl = document.getElementById(`sc-${id}-bar`);
      const badgeEl = document.getElementById(`sc-${id}-badge`);
      if (!valEl) return;

      valEl.textContent = Math.round(val) + '%';
      valEl.style.color = val >= 70 ? 'var(--good)' : val >= 50 ? 'var(--warn)' : 'var(--danger)';

      setTimeout(() => {
        barEl.style.width = val + '%';
        barEl.style.transition = 'width 1s ease';
        barEl.style.background = val >= 70
          ? 'linear-gradient(90deg, var(--good), #059669)'
          : val >= 50
          ? 'linear-gradient(90deg, var(--warn), #d97706)'
          : 'linear-gradient(90deg, var(--danger), #b91c1c)';
      }, 400);

      const cls = val >= 70 ? 'badge-good' : val >= 50 ? 'badge-warn' : 'badge-bad';
      const lbl = val >= 70 ? 'Good' : val >= 50 ? 'Average' : 'Needs Work';
      badgeEl.textContent = lbl;
      badgeEl.className = `sc-badge ${cls}`;
    });

    // Detailed metrics
    const setDetail = (id, val, suffix = '') => {
      const el = document.getElementById(id);
      if (el) el.textContent = typeof val === 'number' ? Math.round(val) + suffix : val;
    };
    setDetail('d-sentiment', details.sentiment, '%');
    setDetail('d-keyword', details.keyword_relevance, '%');
    setDetail('d-comm', details.communication, '%');
    setDetail('d-attention', details.attention, '%');
    setDetail('d-words', details.avg_word_count, ' words');
    const fillerEl = document.getElementById('d-fillers');
    if (fillerEl) {
      fillerEl.textContent = details.total_filler_words + ' words';
      fillerEl.className = details.total_filler_words > 10 ? 'warn-text' : '';
    }

    // Tips
    const tipsGood = document.getElementById('tipsGood');
    const tipsImprove = document.getElementById('tipsImprove');
    tips.forEach(t => {
      const div = document.createElement('div');
      div.className = 'tip-item good';
      div.innerHTML = `<span class="tip-icon">✅</span><span>${t}</span>`;
      tipsGood.appendChild(div);
    });
    improvements.forEach(t => {
      const div = document.createElement('div');
      div.className = 'tip-item improve';
      div.innerHTML = `<span class="tip-icon">💡</span><span>${t}</span>`;
      tipsImprove.appendChild(div);
    });

    // Transcripts
    const tContainer = document.getElementById('transcriptsContainer');
    const transcripts = data.transcripts || [];
    if (typeof QUESTIONS !== 'undefined' && transcripts.length) {
      transcripts.forEach((t, i) => {
        if (!t) return;
        const div = document.createElement('div');
        div.className = 'transcript-item';
        div.innerHTML = `
          <div class="ti-q">Q${i+1}: ${QUESTIONS[i] || ''}</div>
          <div class="ti-a">${t || '<em>No response recorded</em>'}</div>`;
        tContainer.appendChild(div);
      });
    } else if (transcripts.length) {
      transcripts.forEach((t, i) => {
        const div = document.createElement('div');
        div.className = 'transcript-item';
        div.innerHTML = `<div class="ti-q">Q${i+1}</div><div class="ti-a">${t || '<em>No response</em>'}</div>`;
        tContainer.appendChild(div);
      });
    }

    // Charts
    renderCharts(scores);
  }

  function renderCharts(scores) {
    const chartDefaults = {
      color: 'rgba(255,255,255,0.7)',
      borderColor: 'rgba(255,255,255,0.1)',
      font: { family: 'DM Sans, sans-serif' },
    };
    Chart.defaults.color = chartDefaults.color;

    // Radar chart
    const radarCtx = document.getElementById('radarChart');
    if (radarCtx) {
      new Chart(radarCtx, {
        type: 'radar',
        data: {
          labels: ['Eye Contact', 'Confidence', 'Speech Clarity', 'Answer Quality', 'Facial Expr.'],
          datasets: [{
            label: 'Your Score',
            data: [
              scores.eye_contact || 0,
              scores.confidence || 0,
              scores.speech_clarity || 0,
              scores.answer_quality || 0,
              scores.facial_expression || 0,
            ],
            borderColor: '#22d3ee',
            backgroundColor: 'rgba(34,211,238,0.12)',
            borderWidth: 2,
            pointBackgroundColor: '#22d3ee',
            pointRadius: 4,
          }]
        },
        options: {
          responsive: true,
          scales: {
            r: {
              min: 0, max: 100,
              ticks: { stepSize: 20, color: 'rgba(255,255,255,0.3)', backdropColor: 'transparent' },
              grid: { color: 'rgba(255,255,255,0.07)' },
              angleLines: { color: 'rgba(255,255,255,0.07)' },
              pointLabels: { color: 'rgba(255,255,255,0.6)', font: { size: 11 } },
            }
          },
          plugins: { legend: { display: false } },
        }
      });
    }

    // Bar chart
    const barCtx = document.getElementById('barChart');
    if (barCtx) {
      const vals = [
        scores.eye_contact || 0,
        scores.confidence || 0,
        scores.speech_clarity || 0,
        scores.answer_quality || 0,
        scores.facial_expression || 0,
      ];
      new Chart(barCtx, {
        type: 'bar',
        data: {
          labels: ['Eye Contact', 'Confidence', 'Clarity', 'Answer', 'Facial'],
          datasets: [{
            label: 'Score (%)',
            data: vals,
            backgroundColor: vals.map(v =>
              v >= 70 ? 'rgba(16,185,129,0.7)' : v >= 50 ? 'rgba(245,158,11,0.7)' : 'rgba(239,68,68,0.7)'
            ),
            borderColor: vals.map(v =>
              v >= 70 ? '#10b981' : v >= 50 ? '#f59e0b' : '#ef4444'
            ),
            borderWidth: 1,
            borderRadius: 8,
          }]
        },
        options: {
          responsive: true,
          scales: {
            y: { min: 0, max: 100, grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { stepSize: 20 } },
            x: { grid: { display: false } },
          },
          plugins: { legend: { display: false } },
        }
      });
    }
  }
}
