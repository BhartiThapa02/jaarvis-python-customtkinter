# 🤖 Jaarvis AI Voice Assistant

![Jaarvis Preview](jaarvis_preview.png)

A voice assistant for Windows built with Python. It listens, answers questions with Google Gemini and plays songs.

> This is a learning project. It is not meant for business use.

## ✨ Features

### Core Capabilities
- **🎤 Voice Recognition**: Real-time speech-to-text using Google Speech Recognition
- **🧠 AI Responses**: Short spoken answers from Google Gemini
- **🔊 Text-to-Speech**: Multiple fallback ways to speak:
  - WAV file rendering + `winsound` playback (most reliable on Windows)
  - Main-thread pyttsx3 SAPI5 engine
  - Queued TTS with worker threads
- **🎵 Music Streaming**: Play songs directly from YouTube with full player controls
- **🎨 Modern GUI**: CustomTkinter-based dark theme interface with animated GIF support
- **⏸️ Playback Controls**: Pause, resume, and stop music on command
- **🎯 Voice Commands**: Natural language command processing for music and system operations

### Advanced Features
- **Multi-format Audio Support**: Compatible with MP3, OGG, WAV, WebM, M4A, and more via VLC
- **Ambient Noise Adaptation**: Automatic microphone calibration for varying environments
- **Threaded Operations**: Non-blocking music playback and speech synthesis
- **Graceful Fallbacks**: Tries another way to speak when one fails
- **Self-Aware Listening**: Prevents microphone from capturing its own speech while speaking
- **Error Handling**: Shows a message when something goes wrong

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+**
- **Windows OS** (the voice uses Windows SAPI5)
- **Internet Connection** (for AI responses and music search)
- **Microphone & Speakers**

### Installation

1. **Clone the Repository**
   ```powershell
   git clone https://github.com/BhartiThapa02/jaarvis-python-customtkinter.git
   cd jaarvis-python-customtkinter
   ```

2. **Create a Virtual Environment (Recommended)**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. **Install Dependencies**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure API Key**
   - Obtain a Google Gemini API key from [Google AI Studio](https://aistudio.google.com/)
   - Copy `.env.example` to `.env` and write your key after `GEMINI_API_KEY=`

5. **Install System Dependencies (Windows)**
   - **VLC** (optional, for advanced audio format support):
     - Download from [videolan.org](https://www.videolan.org/vlc/)
     - Install to default location
   - **PyAudio** is installed with `requirements.txt`

### Running the Application

```powershell
python jaarvis.py
```

The GUI will launch with the Jaarvis AI interface. Click the **▶ START** button to begin listening.

## 📖 Usage Guide

### Voice Commands

#### General Queries
Simply speak naturally:
- "What is the capital of France?"
- "How do I make a pizza?"
- "Tell me a joke"

Jaarvis responds with concise, helpful answers spoken aloud.

#### Music Commands
Use natural language to control music:
- "Play Bohemian Rhapsody"
- "Play music by Enrique Iglesias"
- "Play hero song"

#### Music Controls
- "Pause" - Pause current playback
- "Resume" - Resume playing
- "Stop music" - Stop playback

#### Exit Commands
- "Exit", "Quit", "Goodbye", or "Stop listening" - Gracefully shut down

### Interface

| Element | Function |
|---------|----------|
| **▶ START** | Begin voice listening |
| **⏹ STOP** | Stop listening and exit |
| **⏸** (Music) | Pause/Resume playback |
| **⏹** (Music) | Stop playback |
| **Status** | Real-time status updates |
| **Now Playing** | Current song title display |

## ⚙️ Configuration

### Environment Variables
Set these in `.env`:

```
GEMINI_API_KEY=your_key
GEMINI_MODEL=gemini-3.5-flash-lite   # optional
```

### Audio Settings
Modify in `jaarvis.py`:

```python
engine.setProperty('rate', 150)      # Speech rate (words/min)
engine.setProperty('volume', 1.0)    # Volume (0.0 - 1.0)
```

### Microphone Sensitivity
Adjust in `listen_loop()`:

```python
recognizer.adjust_for_ambient_noise(source, duration=0.3)  # Increase duration for noisier environments
```

## 📋 Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| `SpeechRecognition` | Latest | Voice-to-text |
| `pyttsx3` | Latest | Text-to-speech |
| `google-genai` | Latest | Gemini AI API |
| `customtkinter` | Latest | Modern GUI |
| `Pillow` | Latest | Image/GIF support |
| `yt-dlp` | Latest | YouTube audio download |
| `pygame` | Latest | Audio playback |
| `python-vlc` | Optional | More audio formats |

Install all at once:
```powershell
pip install -r requirements.txt
```

## 🔧 Troubleshooting

### No Audio Output

**Problem**: Jaarvis speaks but you can't hear anything.

**Solutions**:
1. Check Windows Volume Mixer:
   - Right-click volume → Open Volume mixer
   - Ensure Python app volume is not muted
   - Verify output device is set to your speakers

2. Test TTS Separately:
   ```python
   import pyttsx3
   engine = pyttsx3.init('sapi5')
   engine.say("Hello world")
   engine.runAndWait()
   ```

3. Check Console Logs:
   - Look for `🔊 speak_via_wav_winsound` messages
   - If WAV playback fails, main-thread fallback will be used
   - If both fail, check pyttsx3 errors in console

### Microphone Not Detected

**Problem**: "Microphone not available" error on startup.

**Solutions**:
1. Verify microphone is connected and enabled in Windows Settings
2. Install PyAudio:
   ```powershell
   pip install pyaudio
   ```
3. Test microphone:
   ```python
   import speech_recognition as sr
   rec = sr.Recognizer()
   with sr.Microphone() as source:
       print("Listening...")
       audio = rec.listen(source, timeout=5)
   ```

### Poor Speech Recognition

**Problem**: Frequent "Didn't catch that" responses.

**Solutions**:
1. Increase ambient noise duration:
   - Edit `listen_loop()` → `adjust_for_ambient_noise(source, duration=0.5)`
2. Speak clearly and at normal volume
3. Reduce background noise
4. Check internet connection (speech recognition needs it)

### Music Won't Play

**Problem**: Music search succeeds but playback fails.

**Solutions**:
1. Install VLC:
   ```
   https://www.videolan.org/vlc/
   ```
2. Verify pygame:
   ```powershell
   pip install pygame
   ```
3. Check console for format errors:
   - If `.webm` fails with pygame, VLC will handle it
   - If VLC unavailable, install it or use a different music source

### API Key Issues

**Problem**: "Please configure your API key" message.

**Solutions**:
1. Obtain key from [Google AI Studio](https://aistudio.google.com/)
2. Check that `GEMINI_API_KEY` is set in `.env`
3. Check for typos or extra spaces
4. Verify API has appropriate permissions

## 📁 File Structure

```
jaarvis-python-customtkinter/
├── jaarvis.py           # Main application
├── .env.example         # Copy to .env and add your API key
├── README.md            # This file
├── requirements.txt     # Python dependencies
├── Jaarvis.gif          # Animation shown in the window
└── temp_audio.*         # Auto-generated: temporary audio files (cleaned up)
```

## 🏗️ Architecture

### Threading Model
- **Main Thread**: GUI rendering and event handling via CustomTkinter
- **Listening Thread**: Continuous microphone input and command processing
- **Music Thread**: Non-blocking background music playback
- **TTS Threads**: Parallel speech synthesis with fallback mechanisms

### Audio Pipeline
```
User Speech → Google API → Gemini AI → Response Text → TTS Engines → Audio Output
                                           ↓
                                    YouTube Search ↓
                                    Video Download → pygame/VLC → Speaker
```

### TTS Fallback Cascade
```
speak_via_wav_winsound() 
    ↓ (if fails)
speak_on_main_thread() (SAPI5)
    ↓ (if fails for song)
speak_and_wait() (queued worker)
```

## 🛡️ Security & Privacy

- **API Key**: Kept in `.env`, which is never uploaded to GitHub
- **Speech Data**: Google processes speech per their [privacy policy](https://policies.google.com/privacy)
- **Local Processing**: Audio files are temporary and auto-deleted
- **No Cloud Storage**: Music and responses are not persisted

## 🤝 Contributing

To extend Jaarvis:

1. **Add New Commands**: Modify `process_query()` function
2. **Custom TTS**: Extend `speak_via_wav_winsound()` pattern
3. **Music Sources**: Add providers in `search_youtube_song()`
4. **GUI Enhancements**: Modify CustomTkinter layout in bottom section

## 📝 Use

This project is for learning. Please follow YouTube's terms when you use the music feature.

## 🐛 Known Limitations

- **Windows-Centric**: Primary development for Windows; SAPI5 is Windows-specific
- **Internet Required**: AI features and music search need active connection
- **GUI Rendering**: CTk may require updated graphics drivers on older systems
- **Audio Formats**: Some formats need VLC; WebM/M4A have limited support without it

## 👩‍💻 Author

Bharti Thapa · [@BhartiThapa02](https://github.com/BhartiThapa02)
