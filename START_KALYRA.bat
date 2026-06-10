@echo off
echo.
echo  ╔═══════════════════════════════════════════╗
echo  ║   KALYRA AI - Installing dependencies... ║
echo  ╚═══════════════════════════════════════════╝
echo.

pip install pillow pyttsx3 SpeechRecognition pyaudio openai pyautogui

echo.
echo  ✅ All dependencies installed!
echo  🚀 Starting KALYRA AI...
echo.
python kalyra.py
pause
