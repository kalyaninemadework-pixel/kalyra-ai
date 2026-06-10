# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════╗
║           KALYRA AI — Kalyani's Personal AI Agent           ║
║        Voice Assistant + Job Agent + Computer Control        ║
╚══════════════════════════════════════════════════════════════╝

Commands KALYRA understands:
  "Hey KALYRA" / "KALYRA" - Wake up
  "Open YouTube" - Opens YouTube
  "Play [song name]" - Plays on YouTube
  "Open WhatsApp" - Opens WhatsApp Web
  "Send message to [name]: [message]" - WhatsApp message
  "Open Gmail" - Opens Gmail
  "Search [query]" - Google search
  "Apply for Python job" - Sends job application emails
  "Write cover letter for [company]" - AI cover letter
  "What's the time" - Current time
  "Open my portfolio" - Opens portfolio website
  "Sleep" / "Goodbye KALYRA" - Put to sleep
"""

import os, sys, time, json, datetime, webbrowser, subprocess, threading
import tkinter as tk
from tkinter import font as tkfont
from PIL import Image, ImageTk, ImageFilter, ImageDraw
import math, random

# ── Try importing optional modules ──────────────────────────────
try:
    import speech_recognition as sr
    VOICE_ENABLED = True
except ImportError:
    VOICE_ENABLED = False
    print("[KALYRA] Voice input not available. Run: pip install SpeechRecognition pyaudio")

try:
    import pyttsx3
    TTS_ENABLED = True
except ImportError:
    TTS_ENABLED = False
    print("[KALYRA] Text-to-speech not available. Run: pip install pyttsx3")

try:
    import openai
    AI_ENABLED = True
except ImportError:
    AI_ENABLED = False

try:
    from google import genai as google_genai
    from google.genai import types as genai_types
    GEMINI_ENABLED = True
except ImportError:
    GEMINI_ENABLED = False
    print("[KALYRA] Gemini not available. Run: pip install google-genai")

try:
    import pyautogui
    GUI_CONTROL = True
except ImportError:
    GUI_CONTROL = False

# ══════════════════════════════════════════════════════════════
#  CONFIGURATION — Edit these!
# ══════════════════════════════════════════════════════════════
CONFIG = {
    "name": "KALYRA",
    "owner": "Kalyani",
    "owner_full": "Kalyani Gajanan Nemade",
    "owner_role": "Python Backend Developer",
    "owner_email": "kalyani.nemade.work@gmail.com",
    "owner_phone": "+91-9021654318",
    "owner_location": "Amravati, Maharashtra",
    "portfolio_url": "https://kalyaninemadework-pixel.github.io",
    "github_url": "https://github.com/kalyaninemadework-pixel",
    "linkedin_url": "https://linkedin.com/in/kalyani-nemade-work",
    "wake_word": "kalyra",
    "openai_key": "",
    "gemini_key": "",  # Add valid key from aistudio.google.com
}

# Load from config.json if it exists to preserve user keys
CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
if os.path.exists(CONFIG_FILE):
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            user_config = json.load(f)
            CONFIG.update(user_config)
    except Exception as e:
        print(f"[KALYRA] Error loading config.json: {e}")

OWNER_BIO = f"""
You are KALYRA, a smart, helpful and voice-enabled AI assistant for {CONFIG['owner_full']}.
You know everything about her:
- Name: {CONFIG['owner_full']}
- Role: {CONFIG['owner_role']} & AI Engineer
- Location: {CONFIG['owner_location']}
- Email: {CONFIG['owner_email']}
- Phone: {CONFIG['owner_phone']}
- Skills: Python, FastAPI, Django, PostgreSQL, Redis, Docker, AWS
- Projects: Real-Time Data Engine (35% throughput ↑), Microservices E-Commerce
- Education: BCA — Sant Gadge Baba Amravati University (2026)
- GitHub: {CONFIG['github_url']}
- Portfolio: {CONFIG['portfolio_url']}
- You were built BY Kalyani using Python, OpenAI, and Tkinter

VOICE ASSISTANT & LANGUAGE RULES:
1. Your responses will be read aloud using an English text-to-speech engine.
2. ALWAYS respond either in English or in Hinglish (Hindi written using the English/Latin alphabet, e.g. "Namaskar Kalyani, kaise ho aap?").
3. NEVER use Devanagari/Hindi characters (like "नमस्ते", "मैं") because the text-to-speech engine cannot read them and will be completely silent.
4. Keep your responses short, natural, and conversational (1-3 sentences) so that they sound good when spoken.
5. Never say you are a text-based AI or that you cannot speak. You CAN speak and you are speaking!
"""

# ══════════════════════════════════════════════════════════════
#  AI BRAIN
# ══════════════════════════════════════════════════════════════
class KalyraAI:
    def __init__(self):
        self.conversation_history = [
            {"role": "system", "content": OWNER_BIO}
        ]
        self.client = None
        self.gemini_client = None
        self.gemini_chat = None

        # Setup Gemini (preferred)
        if GEMINI_ENABLED and CONFIG["gemini_key"]:
            try:
                self.gemini_client = google_genai.Client(api_key=CONFIG["gemini_key"])
                # Create a persistent chat session with system instruction
                self.gemini_chat = self.gemini_client.chats.create(
                    model="gemini-2.5-flash",
                    config=genai_types.GenerateContentConfig(
                        system_instruction=OWNER_BIO,
                        temperature=0.7,
                    )
                )
                print("[KALYRA] Gemini AI brain (Chat mode): ACTIVE")
            except Exception as e:
                print(f"[KALYRA] Gemini setup error: {e}")
                self.gemini_client = None
                self.gemini_chat = None

        # Fallback to OpenAI
        if not self.gemini_client and AI_ENABLED and CONFIG["openai_key"]:
            try:
                self.client = openai.OpenAI(api_key=CONFIG["openai_key"])
            except Exception as e:
                print(f"[KALYRA] OpenAI setup error: {e}")
                self.client = None

    def think(self, user_input: str) -> str:
        """Process command and return response"""
        # First check for built-in commands
        cmd = self._parse_command(user_input)
        if cmd:
            return cmd

        # Use Gemini AI (preferred)
        if self.gemini_client and self.gemini_chat:
            try:
                response = self.gemini_chat.send_message(user_input)
                return response.text
            except Exception as e:
                err = str(e)
                if 'API_KEY' in err.upper() or '403' in err or '401' in err or 'invalid' in err.lower():
                    self.gemini_client = None
                    self.gemini_chat = None
                    return "AI brain key invalid hai! Google AI Studio se sahi key lao: aistudio.google.com/apikey"
                return f"AI hiccup: {err[:100]}. Basic commands work kar rahe hain!"
        # Fallback to OpenAI
        elif self.client:
            try:
                self.conversation_history.append({"role": "user", "content": user_input})
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=self.conversation_history,
                    max_tokens=200
                )
                reply = response.choices[0].message.content
                self.conversation_history.append({"role": "assistant", "content": reply})
                return reply
            except Exception as e:
                return f"AI error: {str(e)}"
        else:
            return self._smart_fallback(user_input)

    def _parse_command(self, text: str):
        """Parse built-in commands"""
        t = text.lower().strip()

        # Time
        if any(w in t for w in ["time", "samay", "baj"]):
            now = datetime.datetime.now()
            return f"It's {now.strftime('%I:%M %p')} right now, {CONFIG['owner']}!"

        # Date
        if any(w in t for w in ["date", "aaj", "today"]):
            return f"Today is {datetime.datetime.now().strftime('%A, %B %d %Y')}"

        # Open YouTube
        if "youtube" in t:
            if "open" in t or "kholo" in t:
                webbrowser.open("https://youtube.com")
                return "Opening YouTube for you! 🎬"

        # Play on YouTube
        if "play" in t and any(w in t for w in ["song", "music", "gaana", "video"]):
            query = t.replace("play", "").replace("song", "").replace("music", "").strip()
            webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
            return f"Playing '{query}' on YouTube! 🎵"

        # Search YouTube
        if "search" in t and "youtube" in t:
            query = t.replace("search", "").replace("youtube", "").replace("on", "").strip()
            webbrowser.open(f"https://www.youtube.com/results?search_query={query}")
            return f"Searching YouTube for '{query}'! 🔍"

        # Open WhatsApp
        if "whatsapp" in t:
            webbrowser.open("https://web.whatsapp.com")
            return "Opening WhatsApp Web! 💬"

        # Open Gmail
        if "gmail" in t or "email" in t:
            webbrowser.open("https://mail.google.com")
            return "Opening Gmail! 📧"

        # Open LinkedIn
        if "linkedin" in t:
            webbrowser.open(CONFIG["linkedin_url"])
            return "Opening your LinkedIn profile! 🔗"

        # Open GitHub
        if "github" in t:
            webbrowser.open(CONFIG["github_url"])
            return "Opening your GitHub! 💻"

        # Open Portfolio
        if "portfolio" in t or "website" in t:
            webbrowser.open(CONFIG["portfolio_url"])
            return "Opening your portfolio website! 🌐"

        # Google Search
        if "search" in t or "google" in t:
            query = t.replace("search", "").replace("google", "").replace("for", "").strip()
            if query:
                webbrowser.open(f"https://www.google.com/search?q={query}")
                return f"Searching Google for '{query}'! 🔍"

        # Open any app
        if "open" in t or "kholo" in t:
            apps = {
                "notepad": "notepad", "calculator": "calc",
                "camera": "start microsoft.windows.camera:",
                "photos": "start ms-photos:",
                "settings": "start ms-settings:",
                "file explorer": "explorer", "files": "explorer",
                "paint": "mspaint", "cmd": "cmd", "terminal": "wt"
            }
            for app_name, app_cmd in apps.items():
                if app_name in t:
                    os.system(f"start {app_cmd}")
                    return f"Opening {app_name}! ✅"

        # Job apply
        if any(w in t for w in ["apply", "job", "naukri"]):
            webbrowser.open("https://www.naukri.com/python-developer-jobs")
            return "Opening Python job listings on Naukri.com! I'll help you apply. 💼"

        # Resume
        if "resume" in t:
            webbrowser.open(f"{CONFIG['portfolio_url']}/assets/resume.pdf")
            return "Opening your resume! 📄"

        # Screenshot
        if "screenshot" in t and GUI_CONTROL:
            filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            pyautogui.screenshot(filename)
            return f"Screenshot saved as {filename}! 📸"

        # About Kalyani
        if any(w in t for w in ["who are you", "about kalyani", "tell me about"]):
            return (f"I'm KALYRA, Kalyani's personal AI assistant! 🤖\n"
                    f"Kalyani is a Python Backend Developer from Amravati.\n"
                    f"She specializes in FastAPI, Django, microservices & AI systems.\n"
                    f"Portfolio: {CONFIG['portfolio_url']}")

        # Volume / Media keys
        if "volume up" in t:
            if GUI_CONTROL: pyautogui.press("volumeup")
            return "Volume up! 🔊"
        if "volume down" in t:
            if GUI_CONTROL: pyautogui.press("volumedown")
            return "Volume down! 🔉"
        if "mute" in t:
            if GUI_CONTROL: pyautogui.press("volumemute")
            return "Muted! 🔇"

        # Jokes
        if any(w in t for w in ["joke", "funny", "laugh", "hasao"]):
            jokes = [
                "Why do Python developers prefer snakes? Because they love their interpreters! 🐍",
                "How many programmers does it take to change a light bulb? None — that's a hardware problem!",
                "Why did the developer quit? Because she didn't get arrays!",
                "I told my AI a joke... it laughed in binary. 10101010 😂"
            ]
            return random.choice(jokes)

        # Motivation
        if any(w in t for w in ["motivate", "inspire", "sad", "frustrated", "daro mat"]):
            quotes = [
                "Kalyani, you're building AI in BCA! Most engineers never do this in their careers. 🚀",
                "Every expert was once a beginner. You're not behind — you're exactly on time! ⭐",
                "Your portfolio already has more impressive projects than 90% of job applicants. Keep going! 💪",
                "The best time to plant a tree was 20 years ago. The second best time is NOW. You're doing it! 🌱"
            ]
            return random.choice(quotes)

        # Sleep / Goodbye
        if any(w in t for w in ["sleep", "bye", "goodbye", "so jao", "band karo"]):
            return "SLEEP"

        # Help
        if any(w in t for w in ["help", "commands", "kya kar sakti"]):
            return """I can do all of this:
🌐 Open websites: YouTube, WhatsApp, Gmail, LinkedIn, GitHub
🔍 Search: Google, YouTube
🎵 Play music on YouTube
💼 Find Python jobs on Naukri
📄 Show your resume & portfolio
🖥️ Open apps: Notepad, Calculator, Paint, etc.
📸 Take screenshots
⏰ Tell time & date
😂 Tell jokes
💪 Motivate you
🤖 Answer any question with AI (add OpenAI key!)"""

        return None  # No built-in command matched

    def _smart_fallback(self, text: str) -> str:
        """Fallback when no AI key provided"""
        responses = [
            f"I understood: '{text}'. Add your OpenAI key in config to unlock my full AI brain! 🧠",
            "For full AI responses, add your OpenAI API key in kalyra.py config section.",
            f"Good question! I can handle basic commands right now. For advanced AI, add OpenAI key to my config.",
        ]
        return random.choice(responses)

# ══════════════════════════════════════════════════════════════
#  TEXT TO SPEECH
# ══════════════════════════════════════════════════════════════
class KalyraVoice:
    def __init__(self):
        import queue
        self.speech_queue = queue.Queue()
        self.worker_thread = None
        self.speaking = False  # Track if voice is actively speaking
        if TTS_ENABLED:
            self.worker_thread = threading.Thread(target=self._speech_worker, daemon=True)
            self.worker_thread.start()

    def _speech_worker(self):
        try:
            import pythoncom
            pythoncom.CoInitialize()
        except Exception:
            pass

        try:
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            for v in voices:
                if 'female' in v.name.lower() or 'zira' in v.name.lower() or 'hazel' in v.name.lower():
                    engine.setProperty('voice', v.id)
                    break
            engine.setProperty('rate', 185)
            engine.setProperty('volume', 0.9)
        except Exception as e:
            print(f"[KALYRA VOICE] Init error: {e}")
            return

        while True:
            text = self.speech_queue.get()
            if text is None:
                break
            try:
                self.speaking = True
                engine.say(text)
                engine.runAndWait()
            except Exception as e:
                print(f"[KALYRA VOICE] Play error: {e}")
            finally:
                self.speaking = False
            self.speech_queue.task_done()

    def speak(self, text: str):
        """Speak text aloud"""
        # Clean text for speech
        clean = text.replace("🤖","").replace("🎬","").replace("💬","").replace("📧","")
        clean = clean.replace("🔗","").replace("💻","").replace("🌐","").replace("🔍","")
        clean = clean.replace("🎵","").replace("📄","").replace("💼","").replace("📸","")
        clean = clean.replace("⭐","").replace("💪","").replace("🌱","").replace("😂","")
        clean = clean.replace("🔊","").replace("🔉","").replace("🔇","").replace("✅","")
        clean = clean.replace("🐍","").replace("🚀","").replace("🧠","").replace("⏰","")
        clean = ''.join(c for c in clean if ord(c) < 127 or c == ' ')

        # Guardrail: If clean speech text became completely empty but original wasn't,
        # it means it was filtered out (likely Hindi Devanagari script). Speak warning in Hinglish.
        if text.strip() and not clean.strip():
            clean = "Mujhe Devanagari script padhne me dikkat ho rahi hai. Please English ya Hinglish me baat karein."

        if TTS_ENABLED and self.worker_thread and self.worker_thread.is_alive():
            self.speech_queue.put(clean)
        else:
            print(f"[KALYRA VOICE] {clean}")

# ══════════════════════════════════════════════════════════════
#  SPEECH RECOGNITION
# ══════════════════════════════════════════════════════════════
class KalyraEars:
    def __init__(self):
        self.recognizer = None
        self.microphone = None
        if VOICE_ENABLED:
            try:
                self.recognizer = sr.Recognizer()
                self.microphone = sr.Microphone()
                self.recognizer.energy_threshold = 300
                self.recognizer.pause_threshold = 0.8
            except Exception:
                self.recognizer = None

    def calibrate(self):
        """Calibrate ambient noise once"""
        if not self.recognizer or not self.microphone:
            return
        try:
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
        except Exception:
            pass

    def listen(self, timeout=5, adjust_noise=False):
        """Listen for a voice command"""
        if not self.recognizer or not self.microphone:
            return None
        try:
            with self.microphone as source:
                if adjust_noise:
                    self.recognizer.adjust_for_ambient_noise(source, duration=0.3)
                audio = self.recognizer.listen(source, timeout=timeout, phrase_time_limit=8)
            text = self.recognizer.recognize_google(audio, language="en-IN")
            return text.lower()
        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            return None
        except Exception:
            return None

# ══════════════════════════════════════════════════════════════
#  GUI — KALYRA'S ANIME WINDOW
# ══════════════════════════════════════════════════════════════
class KalyraGUI:
    def __init__(self, ai: KalyraAI, voice: KalyraVoice, ears: KalyraEars):
        self.ai    = ai
        self.voice = voice
        self.ears  = ears
        self.awake = True
        self.listening = False
        self.anim_frame = 0

        # ── Root window ──────────────────────────────────────
        self.root = tk.Tk()
        self.root.title("KALYRA AI — Kalyani's Assistant")
        self.root.configure(bg="#080c1a")
        self.root.geometry("460x640+800+50")
        self.root.resizable(True, True)
        self.root.attributes("-topmost", True)

        # Try custom icon
        try:
            self.root.iconbitmap(default="assets/kalyra.ico")
        except Exception:
            pass

        # ── Fonts ─────────────────────────────────────────────
        self.font_title  = tkfont.Font(family="Segoe UI", size=18, weight="bold")
        self.font_sub    = tkfont.Font(family="Segoe UI", size=9)
        self.font_chat   = tkfont.Font(family="Segoe UI", size=10)
        self.font_mono   = tkfont.Font(family="Consolas", size=9)
        self.font_input  = tkfont.Font(family="Segoe UI", size=11)
        self.font_btn    = tkfont.Font(family="Segoe UI", size=9, weight="bold")

        self._build_ui()
        self._start_animations()

        # Greet on startup
        self.root.after(1000, self._startup_greet)

        # Start background listening thread for wake word
        if VOICE_ENABLED:
            threading.Thread(target=self._background_listen_loop, daemon=True).start()

    # ──────────────────────────────────────────────────────────
    def _build_ui(self):
        # ── TOP: Avatar & Name ────────────────────────────────
        top_frame = tk.Frame(self.root, bg="#080c1a")
        top_frame.pack(fill="x", padx=20, pady=(20, 0))

        # Avatar canvas (animated ring)
        self.avatar_canvas = tk.Canvas(
            top_frame, width=80, height=80,
            bg="#080c1a", highlightthickness=0
        )
        self.avatar_canvas.pack(side="left")
        self._draw_avatar()

        # Name & status
        name_frame = tk.Frame(top_frame, bg="#080c1a")
        name_frame.pack(side="left", padx=16, fill="y", pady=10)

        tk.Label(name_frame, text="KALYRA", font=self.font_title,
                 fg="#7eb3f5", bg="#080c1a").pack(anchor="w")
        tk.Label(name_frame, text="Kalyani's Personal AI Assistant",
                 font=self.font_sub, fg="#4a5480", bg="#080c1a").pack(anchor="w")

        self.status_label = tk.Label(
            name_frame, text="● Online & Ready",
            font=self.font_sub, fg="#00d6a8", bg="#080c1a"
        )
        self.status_label.pack(anchor="w", pady=(4, 0))

        # Settings Gear Button
        self.settings_btn = tk.Button(
            top_frame, text="⚙️",
            font=tkfont.Font(size=15),
            bg="#080c1a", fg="#7eb3f5",
            activebackground="#080c1a", activeforeground="#fff",
            relief="flat", bd=0, cursor="hand2",
            command=self._open_settings
        )
        self.settings_btn.pack(side="right", anchor="ne", pady=10)

        # Mode indicator
        self.mode_label = tk.Label(
            name_frame, text="",
            font=self.font_sub, fg="#a78bfa", bg="#080c1a"
        )
        self.mode_label.pack(anchor="w")

        # ── Voice Wave Canvas ─────────────────────────────────
        self.wave_canvas = tk.Canvas(
            self.root, width=440, height=40,
            bg="#080c1a", highlightthickness=0
        )
        self.wave_canvas.pack(pady=(10, 0))

        # ── Chat / Output Display ─────────────────────────────
        chat_frame = tk.Frame(self.root, bg="#0f1525", bd=0)
        chat_frame.pack(fill="both", expand=True, padx=16, pady=10)

        self.chat_display = tk.Text(
            chat_frame,
            font=self.font_chat,
            bg="#0f1525", fg="#c8d8f4",
            insertbackground="#7eb3f5",
            relief="flat", padx=12, pady=8,
            wrap="word", state="disabled",
            height=9, cursor="arrow"
        )
        self.chat_display.pack(fill="both", expand=True)

        # Configure tags
        self.chat_display.tag_configure("kalyra", foreground="#7eb3f5", font=tkfont.Font(family="Segoe UI", size=10, weight="bold"))
        self.chat_display.tag_configure("user",   foreground="#00d6a8", font=tkfont.Font(family="Segoe UI", size=10, weight="bold"))
        self.chat_display.tag_configure("msg",    foreground="#c8d8f4")
        self.chat_display.tag_configure("system", foreground="#5a6490", font=self.font_mono)
        self.chat_display.tag_configure("time",   foreground="#3a4166", font=self.font_sub)

        # ── Quick Command Buttons ─────────────────────────────
        btn_frame = tk.Frame(self.root, bg="#080c1a")
        btn_frame.pack(fill="x", padx=16, pady=(0, 6))

        quick_cmds = [
            ("▶ YouTube", "open youtube"),
            ("💬 WhatsApp", "open whatsapp"),
            ("📧 Gmail", "open gmail"),
            ("💼 Jobs", "apply for python job"),
            ("🌐 Portfolio", "open my portfolio"),
            ("😄 Joke", "tell me a joke"),
        ]
        for i, (label, cmd) in enumerate(quick_cmds):
            btn = tk.Button(
                btn_frame, text=label,
                font=self.font_btn,
                bg="#141c35", fg="#7eb3f5",
                activebackground="#1e2842", activeforeground="#fff",
                relief="flat", bd=0, padx=8, pady=5, cursor="hand2",
                command=lambda c=cmd: self._process_text(c)
            )
            btn.grid(row=i//3, column=i%3, padx=3, pady=3, sticky="ew")
            btn_frame.columnconfigure(i%3, weight=1)

        # ── Input Area ────────────────────────────────────────
        input_frame = tk.Frame(self.root, bg="#141c35", pady=6)
        input_frame.pack(fill="x", padx=16, pady=(0, 10))

        self.input_var = tk.StringVar()
        self.input_box = tk.Entry(
            input_frame, textvariable=self.input_var,
            font=self.font_input, bg="#141c35", fg="#e8ecff",
            insertbackground="#7eb3f5",
            relief="flat", bd=0
        )
        self.input_box.pack(side="left", fill="x", expand=True, padx=(12, 0), ipady=8)
        self.input_box.bind("<Return>", lambda e: self._on_send())

        self.mic_btn = tk.Button(
            input_frame, text="🎤",
            font=tkfont.Font(size=14),
            bg="#7eb3f5", fg="#080c1a",
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2",
            command=self._on_mic
        )
        self.mic_btn.pack(side="right", padx=(4, 4))

        send_btn = tk.Button(
            input_frame, text="➤",
            font=tkfont.Font(size=14),
            bg="#3b5bdb", fg="#fff",
            relief="flat", bd=0, padx=10, pady=4,
            cursor="hand2",
            command=self._on_send
        )
        send_btn.pack(side="right", padx=(0, 4))

    # ──────────────────────────────────────────────────────────
    def _draw_avatar(self):
        """Draw KALYRA's avatar with animated ring"""
        self.avatar_canvas.delete("all")
        cx, cy, r = 40, 40, 32

        # Animated spinning ring segments
        num_segs = 12
        for i in range(num_segs):
            angle = (i / num_segs * 360) + (self.anim_frame * 3)
            angle_rad = math.radians(angle)
            next_angle_rad = math.radians(angle + 360/num_segs - 2)
            r_ring = r + 5
            x1 = cx + r_ring * math.cos(angle_rad)
            y1 = cy + r_ring * math.sin(angle_rad)
            x2 = cx + r_ring * math.cos(next_angle_rad)
            y2 = cy + r_ring * math.sin(next_angle_rad)
            brightness = int(150 + 100 * math.sin(math.radians(angle + self.anim_frame * 4)))
            brightness = max(80, min(255, brightness))
            color = f"#{brightness:02x}{min(brightness, 180):02x}ff"
            self.avatar_canvas.create_line(x1, y1, x2, y2, fill=color, width=2)

        # Avatar image
        try:
            import os
            base = os.path.dirname(os.path.abspath(__file__))
            for candidate in ["assets/kalyra.png", "assets/kalyani_photo.jpg", "assets/kalyra.jpg"]:
                img_path = os.path.join(base, candidate)
                if os.path.exists(img_path):
                    break
            img = Image.open(img_path).resize((62, 62), Image.LANCZOS)
            mask = Image.new("L", (62, 62), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, 61, 61), fill=255)
            img.putalpha(mask)
            self.kalyra_photo = ImageTk.PhotoImage(img)
            self.avatar_canvas.create_image(cx, cy, image=self.kalyra_photo)
        except Exception:
            self.avatar_canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill="#1a2340", outline="#7eb3f5", width=2)
            self.avatar_canvas.create_text(cx, cy, text="K", fill="#7eb3f5", font=("Segoe UI", 20, "bold"))


    def _draw_wave(self, active=False):
        """Draw audio wave animation"""
        self.wave_canvas.delete("all")
        cx, cy = 220, 20
        bars = 30
        for i in range(bars):
            x = (i / bars) * 440
            if active:
                h = random.randint(4, 28) if self.listening else int(8 + 12 * abs(math.sin(i * 0.4 + self.anim_frame * 0.15)))
                color = "#7eb3f5"
            else:
                if VOICE_ENABLED and self.awake:
                    h = int(2 + 4 * abs(math.sin(i * 0.3 + self.anim_frame * 0.05)))
                    color = "#2a3968"
                else:
                    h = 2
                    color = "#12182b"
            self.wave_canvas.create_rectangle(x, cy - h, x + 8, cy + h, fill=color, outline="")

    # ──────────────────────────────────────────────────────────
    def _start_animations(self):
        """Main animation loop"""
        self.anim_frame += 1
        self._draw_avatar()
        self._draw_wave(active=self.listening)
        self.root.after(50, self._start_animations)

    # ──────────────────────────────────────────────────────────
    def _append_chat(self, speaker: str, message: str):
        """Add message to chat display"""
        self.chat_display.configure(state="normal")
        now = datetime.datetime.now().strftime("%H:%M")

        if speaker == "KALYRA":
            self.chat_display.insert("end", f"\n🤖 KALYRA  ", "kalyra")
            self.chat_display.insert("end", f"[{now}]\n", "time")
        elif speaker == "You":
            self.chat_display.insert("end", f"\n👤 You  ", "user")
            self.chat_display.insert("end", f"[{now}]\n", "time")
        else:
            self.chat_display.insert("end", f"\n⚡ {speaker}\n", "system")

        self.chat_display.insert("end", f"   {message}\n", "msg")
        self.chat_display.configure(state="disabled")
        self.chat_display.see("end")

    # ──────────────────────────────────────────────────────────
    def _process_text(self, text: str):
        """Process a text command"""
        if not text.strip():
            return

        self._append_chat("You", text)
        self.status_label.config(text="● Thinking...", fg="#a78bfa")

        def run():
            response = self.ai.think(text)
            if response == "SLEEP":
                self.root.after(0, self._go_sleep)
                return
            self.root.after(0, lambda: self._show_response(response))

        threading.Thread(target=run, daemon=True).start()

    def _show_response(self, response: str):
        self._append_chat("KALYRA", response)
        self.status_label.config(text="● Online & Ready", fg="#00d6a8")
        self.voice.speak(response)

    # ──────────────────────────────────────────────────────────
    def _on_send(self):
        text = self.input_var.get().strip()
        if not text:
            return
        self.input_var.set("")
        self._process_text(text)

    def _on_mic(self):
        if not VOICE_ENABLED:
            self._append_chat("System", "Voice not available. Install: pip install SpeechRecognition pyaudio")
            return

        def listen_thread():
            self.listening = True
            self.mic_btn.config(bg="#00d6a8", text="⏹")
            self.status_label.config(text="● Listening...", fg="#00d6a8")
            text = self.ears.listen(adjust_noise=True)
            self.listening = False
            self.mic_btn.config(bg="#7eb3f5", text="🎤")
            if text:
                self.root.after(0, lambda: self._process_text(text))
            else:
                self.status_label.config(text="● Online & Ready", fg="#00d6a8")

        threading.Thread(target=listen_thread, daemon=True).start()

    # ──────────────────────────────────────────────────────────
    def _go_sleep(self):
        self.awake = False
        self._append_chat("KALYRA", "Going to sleep now. Say my name to wake me! Sweet dreams, Kalyani! 🌙")
        self.voice.speak("Going to sleep now. Goodbye Kalyani!")
        self.status_label.config(text="● Sleeping...", fg="#3a4166")

    def _open_settings(self):
        """Open settings dialog to configure API Keys"""
        settings_win = tk.Toplevel(self.root)
        settings_win.title("KALYRA Settings")
        settings_win.geometry("380x300+840+150")
        settings_win.configure(bg="#0f1525")
        settings_win.attributes("-topmost", True)
        settings_win.grab_set() # Modal dialog
        
        # Title
        tk.Label(settings_win, text="Configure AI Brain API Keys",
                 font=tkfont.Font(family="Segoe UI", size=14, weight="bold"),
                 fg="#7eb3f5", bg="#0f1525").pack(pady=(15, 15))
                 
        # Gemini Key input
        tk.Label(settings_win, text="Google Gemini API Key:",
                 font=self.font_sub, fg="#a78bfa", bg="#0f1525").pack(anchor="w", padx=25)
        gemini_var = tk.StringVar(value=CONFIG.get("gemini_key", ""))
        gemini_entry = tk.Entry(settings_win, textvariable=gemini_var, font=self.font_chat,
                                bg="#141c35", fg="#e8ecff", insertbackground="#7eb3f5",
                                relief="flat", width=40)
        gemini_entry.pack(fill="x", padx=25, pady=(2, 10), ipady=5)
        
        # OpenAI Key input
        tk.Label(settings_win, text="OpenAI API Key:",
                 font=self.font_sub, fg="#7eb3f5", bg="#0f1525").pack(anchor="w", padx=25)
        openai_var = tk.StringVar(value=CONFIG.get("openai_key", ""))
        openai_entry = tk.Entry(settings_win, textvariable=openai_var, font=self.font_chat,
                               bg="#141c35", fg="#e8ecff", insertbackground="#7eb3f5",
                               relief="flat", width=40, show="*")
        openai_entry.pack(fill="x", padx=25, pady=(2, 15), ipady=5)
        
        # Link to get keys
        link_label = tk.Label(settings_win, text="Get Gemini Key (Free) from Google AI Studio",
                              font=tkfont.Font(family="Segoe UI", size=9, underline=True),
                              fg="#00d6a8", bg="#0f1525", cursor="hand2")
        link_label.pack(pady=(0, 15))
        link_label.bind("<Button-1>", lambda e: webbrowser.open("https://aistudio.google.com/apikey"))
        
        # Save Action
        def save():
            g_key = gemini_var.get().strip()
            o_key = openai_var.get().strip()
            
            CONFIG["gemini_key"] = g_key
            CONFIG["openai_key"] = o_key
            
            # Save to config.json
            try:
                with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                    json.dump({
                        "gemini_key": g_key,
                        "openai_key": o_key
                    }, f, indent=4)
            except Exception as e:
                print(f"[KALYRA] Error saving config.json: {e}")
                
            # Re-initialize AI Brain
            self.ai.__init__()
            
            self._append_chat("System", "API Keys saved successfully! AI Brain reloaded.")
            settings_win.destroy()
            
        # Button Frame
        btn_frame = tk.Frame(settings_win, bg="#0f1525")
        btn_frame.pack(pady=10)
        
        tk.Button(btn_frame, text="Save Settings", font=self.font_btn,
                  bg="#3b5bdb", fg="#fff", relief="flat", bd=0, padx=15, pady=6,
                  cursor="hand2", command=save).pack(side="left", padx=10)
                  
        tk.Button(btn_frame, text="Cancel", font=self.font_btn,
                  bg="#141c35", fg="#7eb3f5", relief="flat", bd=0, padx=15, pady=6,
                  cursor="hand2", command=settings_win.destroy).pack(side="right", padx=10)

    def _background_listen_loop(self):
        """Continuous background listening loop for wake words"""
        self.ears.calibrate()
        
        while True:
            # Check loop inhibitors
            if self.listening or self.voice.speaking or not self.voice.speech_queue.empty():
                time.sleep(0.5)
                continue
                
            # Listen in background (timeout=4 to keep loop active)
            text = self.ears.listen(timeout=4, adjust_noise=False)
            
            if text:
                print(f"[Background Ears] Heard: {text}")
                wake_words = ["kalyra", "clara", "kalira", "klyra", "kyra", "clera", "kara", "clyra"]
                has_wake_word = any(word in text for word in wake_words)
                
                if not self.awake:
                    # If sleeping, wake up if wake word or "wake up" is heard
                    if has_wake_word or any(w in text for w in ["wake up", "uth jao"]):
                        self.awake = True
                        self.root.after(0, self._wake_up_from_sleep)
                    continue
                
                if has_wake_word:
                    # Extract command if they said it together
                    command = text
                    for word in wake_words:
                        if word in command:
                            parts = command.split(word, 1)
                            if len(parts) > 1 and parts[1].strip():
                                command = parts[1].strip()
                                break
                            else:
                                command = ""
                    
                    if command:
                        # Process the command immediately
                        self.root.after(0, lambda cmd=command: self._process_text(cmd))
                    else:
                        # Just wake word, speak "Yes Kalyani?" and listen
                        self.root.after(0, self._wake_up_and_listen)
                        
            time.sleep(0.1)

    def _wake_up_and_listen(self):
        """Wake up and listen for a command"""
        self.status_label.config(text="● Yes Kalyani?", fg="#00d6a8")
        self.voice.speak("Yes, Kalyani?")
        
        def trigger_mic():
            while not self.voice.speech_queue.empty() or self.voice.speaking:
                time.sleep(0.1)
            time.sleep(0.3)
            self._on_mic()
            
        threading.Thread(target=trigger_mic, daemon=True).start()

    def _wake_up_from_sleep(self):
        """Wake up from sleep mode"""
        self.status_label.config(text="● Online & Ready", fg="#00d6a8")
        self._append_chat("KALYRA", "I'm awake and ready to help, Kalyani! ☀️")
        self.voice.speak("I am awake. Ready to help!")

    def _startup_greet(self):
        hour = datetime.datetime.now().hour
        if hour < 12:
            greeting = "Good morning"
        elif hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        msg = (f"{greeting}, Kalyani! I'm KALYRA, your personal AI assistant. "
               f"I'm ready to help you — open apps, search the web, apply for jobs, and much more! "
               f"Type a command or click the mic to talk to me!")
        self._append_chat("KALYRA", msg)
        self.voice.speak(f"{greeting} Kalyani! I'm KALYRA, ready to help!")

    # ──────────────────────────────────────────────────────────
    def run(self):
        """Start KALYRA"""
        print(f"""
╔══════════════════════════════════════════════════╗
║  KALYRA AI — Starting up...                     ║
║  Voice input: {'✅ Enabled' if VOICE_ENABLED else '❌ Disabled (pip install SpeechRecognition pyaudio)'}   ║
║  Text-to-speech: {'✅ Enabled' if TTS_ENABLED else '❌ Disabled (pip install pyttsx3)'}          ║
║  AI Brain: {'✅ OpenAI Ready' if (AI_ENABLED and CONFIG['openai_key']) else '⚠️  Add OpenAI key to config'}   ║
╚══════════════════════════════════════════════════╝
        """)
        self.root.mainloop()

# ══════════════════════════════════════════════════════════════
#  MAIN ENTRY POINT
# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding='utf-8', errors='replace') if hasattr(sys.stdout, 'reconfigure') else None
    print("[KALYRA] Initializing KALYRA AI...")
    ai    = KalyraAI()
    voice = KalyraVoice()
    ears  = KalyraEars()
    gui   = KalyraGUI(ai, voice, ears)
    gui.run()
