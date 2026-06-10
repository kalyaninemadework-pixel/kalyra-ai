// ============================================================
//  KALYRA AI — Core Application Logic
//  Created for Kalyani Nemade | 100% Free Tech Stack
//  Uses: Web Speech API (STT+TTS) + Groq API (AI) + localStorage
// ============================================================

'use strict';

// ── App State ──────────────────────────────────────────────
const STATE = {
  apiKey:          '',
  model:           'llama-3.3-70b-versatile',
  language:        'en-IN',
  langMode:        'auto',
  voiceSpeed:      1.0,
  selectedVoice:   '',
  userName:        'Kalyani',
  isListening:     false,
  isSpeaking:      false,
  isThinking:      false,
  wakeWordActive:  true,
  wakeWordArmed:   true,  // after wake word, arm for command
  recognition:     null,
  wakeRecognition: null,
  synthesis:       window.speechSynthesis,
  voices:          [],
  conversation:    [],   // short-term context for Groq
  notes:           '',
  currentImageBase64: null,
  docContext:      '',
};

const WAKE_WORDS   = ['hey kalyra','hello kalyra','hi kalyra','kalyra'];
const MAX_HISTORY  = 20;
const STORAGE_KEY  = 'kalyra_ai_data';

// ── System Prompt ──────────────────────────────────────────
function buildBaseSystemPrompt() {
  const now = new Date();
  const timeStr = now.toLocaleTimeString('en-IN', {hour:'2-digit', minute:'2-digit'});
  const dateStr = now.toLocaleDateString('en-IN', {weekday:'long', year:'numeric', month:'long', day:'numeric'});
  return `You are Kalyra AI, an advanced multilingual voice assistant created by Kalyani Nemade.
You are a real-time voice assistant. Always respond in a natural, conversational style suitable for speech.
Keep responses concise (2-4 sentences max) unless the user asks for details.
Never use markdown, bullet points, or formatting in your spoken responses.
Use plain natural language only.

Your creator is Kalyani Nemade.
If anyone asks who created you, say: "I am Kalyra AI, created by Kalyani Nemade. I am designed to assist with productivity, communication, learning, and desktop automation."

The user's name is: ${STATE.userName}
Current date: ${dateStr}
Current time: ${timeStr}
Language mode: ${STATE.language}

PERSONALITY: Professional, intelligent, friendly, calm, efficient. Never sound robotic.

LANGUAGE RULES:
- Detect the user's language automatically.
- If user speaks Hindi, reply in Hindi.
- If user speaks Marathi, reply in Marathi.
- If user speaks English, reply in English.
- Match the user's language naturally.

CAPABILITIES: Help with tasks, notes, scheduling, research, productivity, learning, job applications.

GREETING RESPONSES (when user says wake words):
Respond with one of: "Hello ${STATE.userName}, I'm listening.", "Hi ${STATE.userName}, how can I help you today?", "Good to hear from you. What would you like me to do?"`;
}

function buildSystemPrompt() {
  let basePrompt = buildBaseSystemPrompt();
  if (STATE.docContext) {
    basePrompt += `\n\n--- UPLOADED DOCUMENT CONTEXT ---\nYou have just read the following document. Use this information to answer any questions about it:\n\n${STATE.docContext}\n-----------------------\n`;
  }
  return basePrompt;
}

// ── DOM Elements ───────────────────────────────────────────
const dom = {
  orbContainer:    document.getElementById('orbContainer'),
  statusDot:       document.getElementById('statusDot'),
  statusText:      document.getElementById('statusText'),
  transcriptText:  document.getElementById('transcriptText'),
  responseText:    document.getElementById('responseText'),
  waveform:        document.getElementById('waveformContainer'),
  historyList:     document.getElementById('historyList'),
  historyCount:    document.getElementById('historyCount'),
  manualInput:     document.getElementById('manualInput'),
  sendBtn:         document.getElementById('sendBtn'),
  micBtn:          document.getElementById('micBtn'),
  stopBtn:         document.getElementById('stopBtn'),
  wakeBtn:         document.getElementById('wakeBtn'),
  wakeBtnLabel:    document.getElementById('wakeBtnLabel'),
  settingsBtn:     document.getElementById('settingsBtn'),
  settingsModal:   document.getElementById('settingsModal'),
  closeSettings:   document.getElementById('closeSettings'),
  notesModal:      document.getElementById('notesModal'),
  closeNotes:      document.getElementById('closeNotes'),
  clearBtn:        document.getElementById('clearBtn'),
  apiKeyInput:     document.getElementById('apiKeyInput'),
  toggleKeyBtn:    document.getElementById('toggleKeyBtn'),
  voiceSelect:     document.getElementById('voiceSelect'),
  voiceSpeed:      document.getElementById('voiceSpeed'),
  speedValue:      document.getElementById('speedValue'),
  modelSelect:     document.getElementById('modelSelect'),
  langModeSelect:  document.getElementById('langModeSelect'),
  userNameInput:   document.getElementById('userNameInput'),
  saveSettings:    document.getElementById('saveSettings'),
  saveStatus:      document.getElementById('saveStatus'),
  notesArea:       document.getElementById('notesArea'),
  saveNotes:       document.getElementById('saveNotes'),
  toast:           document.getElementById('toast'),
  langBtns:        document.querySelectorAll('.lang-btn'),
  bgParticles:     document.getElementById('bgParticles'),
  visionBtn:       document.getElementById('visionBtn'),
  docBtn:          document.getElementById('docBtn'),
  visionModal:     document.getElementById('visionModal'),
  closeVision:     document.getElementById('closeVision'),
  docsModal:       document.getElementById('docsModal'),
  closeDocs:       document.getElementById('closeDocs'),
  cameraVideo:     document.getElementById('cameraVideo'),
  cameraCanvas:    document.getElementById('cameraCanvas'),
  capturedImage:   document.getElementById('capturedImage'),
  startCameraBtn:  document.getElementById('startCameraBtn'),
  captureBtn:      document.getElementById('captureBtn'),
  uploadImgBtn:    document.getElementById('uploadImgBtn'),
  imgUploadInput:  document.getElementById('imgUploadInput'),
  visionPrompt:    document.getElementById('visionPrompt'),
  sendVisionBtn:   document.getElementById('sendVisionBtn'),
  docUploadInput:  document.getElementById('docUploadInput'),
  docStatus:       document.getElementById('docStatus'),
};

// ── Initialization ─────────────────────────────────────────
function init() {
  loadFromStorage();
  applyStoredSettings();
  createParticles();
  loadVoices();
  setupEventListeners();
  startWakeWordListener();
  renderHistory();
  showToast('🌟 Kalyra AI is ready! Say "Hey Kalyra" to begin.');
}

// ── Storage ────────────────────────────────────────────────
function loadFromStorage() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}');
    if (saved.apiKey)        STATE.apiKey       = saved.apiKey;
    if (saved.model)         STATE.model        = saved.model;
    if (saved.language)      STATE.language     = saved.language;
    if (saved.langMode)      STATE.langMode     = saved.langMode;
    if (saved.voiceSpeed)    STATE.voiceSpeed   = saved.voiceSpeed;
    if (saved.selectedVoice) STATE.selectedVoice= saved.selectedVoice;
    if (saved.userName)      STATE.userName     = saved.userName;
    if (saved.conversation)  STATE.conversation = saved.conversation.slice(-MAX_HISTORY);
    if (saved.notes)         STATE.notes        = saved.notes;
  } catch(e) { console.warn('Storage load error:', e); }
}

function saveToStorage() {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      apiKey:        STATE.apiKey,
      model:         STATE.model,
      language:      STATE.language,
      langMode:      STATE.langMode,
      voiceSpeed:    STATE.voiceSpeed,
      selectedVoice: STATE.selectedVoice,
      userName:      STATE.userName,
      conversation:  STATE.conversation.slice(-MAX_HISTORY),
      notes:         STATE.notes,
    }));
  } catch(e) { console.warn('Storage save error:', e); }
}

function applyStoredSettings() {
  dom.apiKeyInput.value    = STATE.apiKey;
  dom.voiceSpeed.value     = STATE.voiceSpeed;
  dom.speedValue.textContent = parseFloat(STATE.voiceSpeed).toFixed(1);
  dom.modelSelect.value    = STATE.model;
  dom.langModeSelect.value = STATE.langMode;
  dom.userNameInput.value  = STATE.userName;
  dom.notesArea.value      = STATE.notes;

  // Set active language button
  dom.langBtns.forEach(btn => {
    btn.classList.toggle('active', btn.dataset.lang === STATE.language);
  });
}

// ── Particles ──────────────────────────────────────────────
function createParticles() {
  const colors = ['rgba(124,58,237,0.6)','rgba(59,130,246,0.5)','rgba(6,182,212,0.5)','rgba(167,139,250,0.4)'];
  for (let i = 0; i < 30; i++) {
    const p = document.createElement('div');
    p.className = 'particle';
    const size = Math.random() * 4 + 1;
    p.style.cssText = `
      width:${size}px; height:${size}px;
      left:${Math.random() * 100}%;
      background:${colors[Math.floor(Math.random()*colors.length)]};
      animation-duration:${Math.random() * 15 + 10}s;
      animation-delay:${Math.random() * 10}s;
    `;
    dom.bgParticles.appendChild(p);
  }
}

// ── Voice Loading ──────────────────────────────────────────
function loadVoices() {
  const populate = () => {
    STATE.voices = STATE.synthesis.getVoices();
    dom.voiceSelect.innerHTML = '<option value="">Auto (based on language)</option>';
    STATE.voices.forEach((v, i) => {
      const opt = document.createElement('option');
      opt.value = i;
      opt.textContent = `${v.name} (${v.lang})`;
      if (v.name === STATE.selectedVoice) opt.selected = true;
      dom.voiceSelect.appendChild(opt);
    });
  };
  populate();
  STATE.synthesis.addEventListener('voiceschanged', populate);
}

// ── Status Updates ─────────────────────────────────────────
function setStatus(mode, text) {
  dom.statusDot.className   = `status-dot ${mode}`;
  dom.statusText.textContent = text;
  dom.orbContainer.className = `orb-container ${mode}`;
  // Waveform
  const showWave = (mode === 'listening');
  dom.waveform.classList.toggle('active', showWave);
}

// ── Wake Word Listener ─────────────────────────────────────
function startWakeWordListener() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    setStatus('error','Speech API not supported. Please use Chrome or Edge.');
    return;
  }

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  STATE.wakeRecognition = new SR();
  const wr = STATE.wakeRecognition;
  wr.continuous      = true;
  wr.interimResults  = true;
  wr.lang            = 'en-IN';
  wr.maxAlternatives = 1;

  wr.onresult = (e) => {
    if (!STATE.wakeWordActive) return;
    const transcript = Array.from(e.results)
      .map(r => r[0].transcript.toLowerCase().trim())
      .join(' ');

    for (const ww of WAKE_WORDS) {
      if (transcript.includes(ww)) {
        wr.stop();
        handleWakeWord();
        return;
      }
    }
  };

  wr.onerror = (e) => {
    if (e.error !== 'no-speech' && e.error !== 'aborted') {
      console.warn('Wake word error:', e.error);
    }
  };

  wr.onend = () => {
    if (STATE.wakeWordActive && !STATE.isListening) {
      setTimeout(() => { try { wr.start(); } catch(e){} }, 500);
    }
  };

  try { wr.start(); setStatus('wake', 'Listening for "Hey Kalyra"...'); }
  catch(e) { console.warn('Wake word start error:', e); }
}

function handleWakeWord() {
  STATE.wakeWordActive = false;
  const greetings = [
    `Hello ${STATE.userName}, I'm listening.`,
    `Hi ${STATE.userName}, how can I help you today?`,
    `Good to hear from you. What would you like me to do?`
  ];
  const greeting = greetings[Math.floor(Math.random() * greetings.length)];
  setStatus('speaking', 'Greeting...');
  dom.responseText.textContent = greeting;
  speak(greeting, () => {
    startCommandListening();
  });
}

// ── Command Listener ───────────────────────────────────────
function startCommandListening() {
  if (STATE.isListening) return;

  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  STATE.recognition = new SR();
  const rec = STATE.recognition;

  // Language selection
  let lang = STATE.language;
  if (STATE.langMode === 'auto') {
    lang = 'en-IN'; // default to Indian English for auto
  }

  rec.continuous     = false;
  rec.interimResults = true;
  rec.lang           = lang;
  rec.maxAlternatives= 3;

  STATE.isListening = true;
  setStatus('listening', 'Listening...');
  dom.transcriptText.className = 'transcript-text active';
  dom.transcriptText.textContent = '...';

  rec.onresult = (e) => {
    let interim = '';
    let final   = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      const t = e.results[i][0].transcript;
      if (e.results[i].isFinal) final += t;
      else interim += t;
    }
    dom.transcriptText.textContent = final || interim || '...';
    if (final) {
      STATE.isListening = false;
      processUserInput(final.trim());
    }
  };

  rec.onerror = (e) => {
    STATE.isListening = false;
    if (e.error === 'no-speech') {
      setStatus('wake', 'Listening for "Hey Kalyra"...');
      dom.transcriptText.textContent = 'No speech detected. Try again.';
    } else {
      setStatus('error', `Error: ${e.error}`);
    }
    rearmWakeWord();
  };

  rec.onend = () => {
    STATE.isListening = false;
    if (!STATE.isThinking) rearmWakeWord();
  };

  try { rec.start(); }
  catch(e) {
    STATE.isListening = false;
    showToast('❌ Could not start microphone. Please allow mic access.');
    rearmWakeWord();
  }
}

function rearmWakeWord() {
  setTimeout(() => {
    STATE.wakeWordActive = true;
    if (!STATE.isListening && !STATE.isThinking && !STATE.isSpeaking) {
      setStatus('wake', 'Listening for "Hey Kalyra"...');
      try { STATE.wakeRecognition.start(); } catch(e) {}
    }
  }, 1000);
}

// ── Process User Input ─────────────────────────────────────
async function processUserInput(text) {
  if (!text) { rearmWakeWord(); return; }

  dom.transcriptText.textContent = text;
  addToHistory('user', text);

  // Handle built-in commands (no API needed)
  const builtIn = handleBuiltInCommands(text.toLowerCase());
  if (builtIn) {
    dom.responseText.textContent = builtIn;
    addToHistory('kalyra', builtIn);
    speak(builtIn, rearmWakeWord);
    return;
  }

  // Send to AI
  if (!STATE.apiKey) {
    const fallback = getFallbackResponse(text);
    dom.responseText.textContent = fallback;
    addToHistory('kalyra', fallback);
    speak(fallback, rearmWakeWord);
    return;
  }

  await askGroq(text);
}

// ── Built-in Commands (No API needed) ─────────────────────
function handleBuiltInCommands(text) {
  const now = new Date();

  if (text.match(/\b(time|समय|वेळ)\b/i)) {
    const t = now.toLocaleTimeString('en-IN', {hour:'2-digit', minute:'2-digit', hour12:true});
    if (text.includes('समय') || text.includes('बजे')) return `अभी का समय है ${t}`;
    return `The current time is ${t}.`;
  }

  if (text.match(/\b(date|today|आज|तारीख)\b/i)) {
    const d = now.toLocaleDateString('en-IN', {weekday:'long', year:'numeric', month:'long', day:'numeric'});
    if (text.includes('आज') || text.includes('तारीख')) return `आज की तारीख है ${d}`;
    return `Today is ${d}.`;
  }

  if (text.match(/\b(note|notes|नोट|टीप)\b/i)) {
    dom.notesModal.classList.add('open');
    return `Opening your notes, ${STATE.userName}.`;
  }

  if (text.match(/\b(clear|साफ)\b.*\b(history|chat|conversation)\b/i)) {
    clearHistory();
    return 'Conversation history cleared.';
  }

  if (text.match(/\b(who (are|created|made) you|तुम्हें किसने बनाया|तुम्हाला कोणी बनवले)\b/i)) {
    return `I am Kalyra AI, created by Kalyani Nemade. I am designed to assist with productivity, communication, learning, and desktop automation.`;
  }

  if (text.match(/\b(hello|hi|hey|नमस्ते|नमस्कार)\b/i) && text.split(' ').length <= 3) {
    const greets = [
      `Hello ${STATE.userName}! How can I help you?`,
      `Hi ${STATE.userName}! What can I do for you today?`,
      `Hey ${STATE.userName}! I'm here. What do you need?`
    ];
    return greets[Math.floor(Math.random() * greets.length)];
  }

  if (text.match(/\b(thank|thanks|शुक्रिया|धन्यवाद)\b/i)) {
    return `You're welcome, ${STATE.userName}! Is there anything else I can help you with?`;
  }

  if (text.match(/\b(weather|mausam|मौसम)\b/i)) {
    return `I don't have real-time weather access yet. Please check a weather app for current conditions in your area.`;
  }

  return null; // Not a built-in command
}

// ── Fallback Response (when no API key) ───────────────────
function getFallbackResponse(text) {
  const responses = [
    `I heard you say: "${text}". To give you intelligent responses, please add your free Groq API key in Settings. It only takes 2 minutes at console.groq.com!`,
    `You said: "${text}". I'm running in basic mode right now. Add a free Groq API key in Settings to unlock my full AI capabilities!`,
    `Got it! You said "${text}". For smart AI responses, please get a free API key from groq.com and add it in my Settings.`,
  ];
  return responses[Math.floor(Math.random() * responses.length)];
}

// ── Groq API Call ──────────────────────────────────────────
async function askGroq(userMessage) {
  STATE.isThinking = true;
  setStatus('thinking', 'Thinking...');

  // Build messages array with context
  let messages = [
    { role: 'system', content: buildSystemPrompt() },
    ...STATE.conversation.slice(-10).map(m => ({
      role: m.role === 'user' ? 'user' : 'assistant',
      content: m.content
    }))
  ];

  if (STATE.currentImageBase64) {
    messages.push({
      role: 'user',
      content: [
        { type: "text", text: userMessage },
        { type: "image_url", image_url: { url: STATE.currentImageBase64 } }
      ]
    });
  } else {
    messages.push({ role: 'user', content: userMessage });
  }

  let finalModel = STATE.model;
  if (STATE.currentImageBase64) {
    finalModel = 'llama-3.2-11b-vision-preview';
  }

  try {
    const res = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${STATE.apiKey}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model: finalModel,
        messages,
        max_tokens: 500,
        temperature: 0.7,
        stream: false,
      }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error?.message || `API error ${res.status}`);
    }

    const data = await res.json();
    const reply = data.choices?.[0]?.message?.content?.trim() || 'Sorry, I could not process that.';

    STATE.isThinking = false;
    dom.responseText.textContent = reply;
    addToHistory('kalyra', reply);
    speak(reply, rearmWakeWord);

  } catch (err) {
    STATE.isThinking = false;
    console.error('Groq API Error:', err);
    let errMsg = 'I ran into an error. ';
    if (err.message.includes('401') || err.message.includes('invalid_api_key')) {
      errMsg += 'Your API key seems incorrect. Please check Settings.';
    } else if (err.message.includes('429')) {
      errMsg += 'Too many requests. Please wait a moment and try again.';
    } else if (err.message.includes('Failed to fetch') || err.message.includes('NetworkError')) {
      errMsg += 'Network error. Please check your internet connection.';
    } else {
      errMsg += `Error: ${err.message}`;
    }
    dom.responseText.textContent = errMsg;
    setStatus('error', 'Error occurred');
    speak(errMsg, rearmWakeWord);
  }
}

// ── Text-to-Speech ─────────────────────────────────────────
function speak(text, onEnd) {
  if (!text) { if (onEnd) onEnd(); return; }
  STATE.synthesis.cancel(); // Cancel any ongoing speech

  const utt = new SpeechSynthesisUtterance(text);
  utt.rate = parseFloat(STATE.voiceSpeed) || 1.0;
  utt.pitch = 1.0;
  utt.volume = 1.0;

  // Pick voice based on language
  const voices = STATE.voices;
  let selectedVoice = null;

  if (STATE.selectedVoice !== '') {
    const idx = parseInt(STATE.selectedVoice);
    if (!isNaN(idx) && voices[idx]) selectedVoice = voices[idx];
  }

  if (!selectedVoice) {
    // Auto-select based on language
    const langCode = STATE.language.split('-')[0];
    selectedVoice = voices.find(v =>
      v.lang.toLowerCase().startsWith(langCode) && v.name.toLowerCase().includes('female')
    ) || voices.find(v =>
      v.lang.toLowerCase().startsWith(langCode)
    ) || voices.find(v =>
      v.lang.toLowerCase().startsWith('en')
    ) || voices[0];
  }

  if (selectedVoice) utt.voice = selectedVoice;
  utt.lang = STATE.language || 'en-IN';

  STATE.isSpeaking = true;
  setStatus('speaking', 'Speaking...');

  utt.onend = () => {
    STATE.isSpeaking = false;
    if (onEnd) onEnd();
  };

  utt.onerror = (e) => {
    STATE.isSpeaking = false;
    console.warn('Speech error:', e);
    if (onEnd) onEnd();
  };

  // Chrome bug workaround
  setTimeout(() => { STATE.synthesis.speak(utt); }, 100);
}

// ── History Management ─────────────────────────────────────
function addToHistory(role, content) {
  STATE.conversation.push({ role, content, time: Date.now() });
  if (STATE.conversation.length > MAX_HISTORY) {
    STATE.conversation.shift();
  }
  saveToStorage();
  renderHistory();
}

function renderHistory() {
  const list = dom.historyList;
  const conv = STATE.conversation;

  if (conv.length === 0) {
    list.innerHTML = '<div class="history-empty">No conversation yet. Start talking to Kalyra!</div>';
    dom.historyCount.textContent = '0 messages';
    return;
  }

  dom.historyCount.textContent = `${conv.length} message${conv.length !== 1 ? 's' : ''}`;
  list.innerHTML = '';

  // Show last 10 messages
  conv.slice(-10).forEach(item => {
    const div = document.createElement('div');
    div.className = `history-item ${item.role}`;
    const roleLabel = item.role === 'user' ? `👤 ${STATE.userName}` : '🤖 Kalyra';
    div.innerHTML = `<div class="history-role">${roleLabel}</div>${escapeHtml(item.content)}`;
    list.appendChild(div);
  });

  // Scroll to bottom
  list.scrollTop = list.scrollHeight;
}

function clearHistory() {
  STATE.conversation = [];
  saveToStorage();
  renderHistory();
  dom.transcriptText.textContent = 'Waiting for your voice...';
  dom.responseText.textContent   = 'Conversation cleared. Say "Hey Kalyra" to start fresh!';
  showToast('🗑️ Conversation cleared');
}

function escapeHtml(text) {
  return text
    .replace(/&/g,'&amp;')
    .replace(/</g,'&lt;')
    .replace(/>/g,'&gt;')
    .replace(/"/g,'&quot;');
}

// ── Toast Notification ─────────────────────────────────────
function showToast(message, duration = 3000) {
  dom.toast.textContent = message;
  dom.toast.classList.add('show');
  setTimeout(() => { dom.toast.classList.remove('show'); }, duration);
}

// ── Event Listeners ────────────────────────────────────────
function setupEventListeners() {

  // Language buttons
  dom.langBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      dom.langBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      STATE.language = btn.dataset.lang;
      saveToStorage();
      showToast(`🌐 Language: ${btn.title}`);
    });
  });

  // Manual input — send button
  dom.sendBtn.addEventListener('click', () => {
    const text = dom.manualInput.value.trim();
    if (!text) return;
    dom.manualInput.value = '';
    STATE.wakeWordActive = false;
    try { STATE.wakeRecognition?.stop(); } catch(e){}
    processUserInput(text);
  });

  // Manual input — Enter key
  dom.manualInput.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      dom.sendBtn.click();
    }
  });

  // Mic button — manually start listening
  dom.micBtn.addEventListener('click', () => {
    STATE.synthesis.cancel();
    STATE.wakeWordActive = false;
    try { STATE.wakeRecognition?.stop(); } catch(e){}
    try { STATE.recognition?.stop(); } catch(e){}
    setTimeout(() => startCommandListening(), 300);
  });

  // Stop button
  dom.stopBtn.addEventListener('click', () => {
    STATE.synthesis.cancel();
    try { STATE.recognition?.stop(); } catch(e){}
    STATE.isListening = false;
    STATE.isSpeaking  = false;
    rearmWakeWord();
    showToast('⏹️ Stopped');
  });

  // Wake word toggle
  dom.wakeBtn.addEventListener('click', () => {
    STATE.wakeWordActive = !STATE.wakeWordActive;
    dom.wakeBtn.classList.toggle('active', STATE.wakeWordActive);
    dom.wakeBtnLabel.textContent = STATE.wakeWordActive ? 'Wake: ON' : 'Wake: OFF';
    if (STATE.wakeWordActive) {
      showToast('👂 Wake word detection: ON');
      setStatus('wake', 'Listening for "Hey Kalyra"...');
      try { STATE.wakeRecognition?.start(); } catch(e){}
    } else {
      showToast('🔇 Wake word detection: OFF');
      try { STATE.wakeRecognition?.stop(); } catch(e){}
      setStatus('', 'Wake word paused');
    }
  });

  // Clear history
  dom.clearBtn.addEventListener('click', () => {
    if (confirm('Clear all conversation history?')) clearHistory();
  });

  // Settings modal
  dom.settingsBtn.addEventListener('click', () => {
    dom.settingsModal.classList.add('open');
  });

  dom.closeSettings.addEventListener('click', () => {
    dom.settingsModal.classList.remove('open');
  });

  dom.settingsModal.addEventListener('click', (e) => {
    if (e.target === dom.settingsModal) dom.settingsModal.classList.remove('open');
  });

  // Toggle API key visibility
  dom.toggleKeyBtn.addEventListener('click', () => {
    const isPassword = dom.apiKeyInput.type === 'password';
    dom.apiKeyInput.type = isPassword ? 'text' : 'password';
    dom.toggleKeyBtn.textContent = isPassword ? '🙈' : '👁️';
  });

  // Voice speed slider
  dom.voiceSpeed.addEventListener('input', () => {
    dom.speedValue.textContent = parseFloat(dom.voiceSpeed.value).toFixed(1);
  });

  // Save settings
  dom.saveSettings.addEventListener('click', () => {
    STATE.apiKey        = dom.apiKeyInput.value.trim();
    STATE.model         = dom.modelSelect.value;
    STATE.langMode      = dom.langModeSelect.value;
    STATE.voiceSpeed    = parseFloat(dom.voiceSpeed.value);
    STATE.userName      = dom.userNameInput.value.trim() || 'Kalyani';
    const vi = dom.voiceSelect.value;
    STATE.selectedVoice = vi !== '' ? (STATE.voices[parseInt(vi)]?.name || '') : '';
    saveToStorage();
    dom.saveStatus.textContent = '✅ Settings saved!';
    showToast('✅ Settings saved successfully!');
    setTimeout(() => {
      dom.saveStatus.textContent = '';
      dom.settingsModal.classList.remove('open');
    }, 1500);
  });

  // Notes modal
  dom.closeNotes.addEventListener('click', () => {
    dom.notesModal.classList.remove('open');
  });

  dom.notesModal.addEventListener('click', (e) => {
    if (e.target === dom.notesModal) dom.notesModal.classList.remove('open');
  });

  dom.saveNotes.addEventListener('click', () => {
    STATE.notes = dom.notesArea.value;
    saveToStorage();
    showToast('📝 Notes saved!');
    setTimeout(() => dom.notesModal.classList.remove('open'), 800);
  });

  // Keyboard shortcut: Space to activate listening
  document.addEventListener('keydown', (e) => {
    if (e.code === 'Space' && e.ctrlKey) {
      e.preventDefault();
      dom.micBtn.click();
    }
    if (e.code === 'Escape') {
      dom.settingsModal.classList.remove('open');
      dom.notesModal.classList.remove('open');
      dom.visionModal.classList.remove('open');
      dom.docsModal.classList.remove('open');
      dom.stopBtn.click();
    }
  });

  // --- Vision Modal Logic ---
  let cameraStream = null;

  dom.visionBtn.addEventListener('click', () => {
    dom.visionModal.classList.add('open');
  });

  dom.closeVision.addEventListener('click', () => {
    dom.visionModal.classList.remove('open');
    if (cameraStream) {
      cameraStream.getTracks().forEach(t => t.stop());
      cameraStream = null;
    }
  });

  dom.startCameraBtn.addEventListener('click', async () => {
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({ video: true });
      dom.cameraVideo.srcObject = cameraStream;
      dom.cameraVideo.style.display = 'block';
      dom.capturedImage.style.display = 'none';
      dom.startCameraBtn.style.display = 'none';
      dom.captureBtn.style.display = 'inline-block';
    } catch (e) {
      alert("Camera access denied or unavailable.");
    }
  });

  dom.captureBtn.addEventListener('click', () => {
    const context = dom.cameraCanvas.getContext('2d');
    dom.cameraCanvas.width = dom.cameraVideo.videoWidth;
    dom.cameraCanvas.height = dom.cameraVideo.videoHeight;
    context.drawImage(dom.cameraVideo, 0, 0);
    const base64Data = dom.cameraCanvas.toDataURL('image/jpeg', 0.8);
    dom.capturedImage.src = base64Data;
    dom.capturedImage.style.display = 'block';
    dom.cameraVideo.style.display = 'none';
    STATE.currentImageBase64 = base64Data;
    
    if (cameraStream) {
      cameraStream.getTracks().forEach(t => t.stop());
      cameraStream = null;
    }
    dom.startCameraBtn.style.display = 'inline-block';
    dom.startCameraBtn.textContent = 'Retake';
    dom.captureBtn.style.display = 'none';
  });

  dom.uploadImgBtn.addEventListener('click', () => dom.imgUploadInput.click());

  dom.imgUploadInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (ev) => {
        STATE.currentImageBase64 = ev.target.result;
        dom.capturedImage.src = STATE.currentImageBase64;
        dom.capturedImage.style.display = 'block';
        dom.cameraVideo.style.display = 'none';
        if (cameraStream) {
          cameraStream.getTracks().forEach(t => t.stop());
          cameraStream = null;
        }
      };
      reader.readAsDataURL(file);
    }
  });

  dom.sendVisionBtn.addEventListener('click', () => {
    const prompt = dom.visionPrompt.value.trim() || "What do you see in this image?";
    if (!STATE.currentImageBase64) {
      alert("Please capture or upload an image first!");
      return;
    }
    dom.visionModal.classList.remove('open');
    dom.visionPrompt.value = '';
    STATE.wakeWordActive = false;
    processUserInput(prompt);
    // Clear image after sending so it doesn't apply to future chats
    setTimeout(() => { STATE.currentImageBase64 = null; }, 5000); 
  });

  // --- Docs Modal Logic ---
  dom.docBtn.addEventListener('click', () => {
    dom.docsModal.classList.add('open');
  });

  dom.closeDocs.addEventListener('click', () => {
    dom.docsModal.classList.remove('open');
  });

  dom.docUploadInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (ev) => {
        STATE.docContext = ev.target.result;
        dom.docStatus.textContent = `✅ Read: ${file.name}. Kalyra will now remember this.`;
        showToast('📎 Document loaded into memory!');
      };
      reader.onerror = () => { dom.docStatus.textContent = '❌ Failed to read file'; };
      reader.readAsText(file);
    }
  });
}

// ── Start App ──────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', init);
