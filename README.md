# 🤖 Jaarvis AI Voice Assistant

![Jaarvis Preview](jaarvis_preview.png)

A sophisticated, feature-rich AI voice assistant built with Python. Jaarvis combines cutting-edge speech recognition, AI-powered responses, and music streaming capabilities into a unified voice-controlled interface.

## ✨ Features

### Core Capabilities
- **🎤 Voice Recognition**: Real-time speech-to-text using Google Cloud Speech Recognition
- **🧠 AI Responses**: Context-aware conversational responses powered by Google Gemini 2.0 Flash
- **🔊 Text-to-Speech**: Multiple fallback TTS engines for maximum reliability:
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
- **Graceful Fallbacks**: Cascading TTS methods ensure audio output on any system
- **Self-Aware Listening**: Prevents microphone from capturing its own speech while speaking
- **Error Handling**: Comprehensive exception handling with user-friendly error messages

## 🚀 Quick Start

### Prerequisites
- **Python 3.8+**
- **Windows OS** (primary support; Linux/Mac require driver adjustments)
- **Internet Connection** (for AI responses and music search)
- **Microphone & Speakers**

### Installation

1. **Clone or Download the Repository**
   ```powershell
   cd c:\Users\Bharti\OneDrive\Desktop\Jaarvis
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
   - Open `Jaarvis.py` and locate line ~75:
     ```python
     API_KEY = "YOUR_API_KEY_HERE"
     ```
   - Replace with your actual API key

5. **Install System Dependencies (Windows)**
   - **VLC** (optional, for advanced audio format support):
     - Download from [videolan.org](https://www.videolan.org/vlc/)
     - Install to default location
   - **PyAudio** (may require Microsoft C++ Build Tools):
     ```powershell
     pip install pipwin
     pipwin install pyaudio
     ```

### Running the Application

```powershell
python Jaarvis.py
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
Add to `Jaarvis.py` as needed:

```python
API_KEY = "YOUR_GEMINI_API_KEY"  # Required for AI features
MODEL = "gemini-2.0-flash"        # AI model (default: latest Flash)
```

### Audio Settings
Modify in `Jaarvis.py` (lines ~150-160):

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
| `python-vlc` | Latest | Advanced format support |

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
   pip install pipwin
   pipwin install pyaudio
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
4. Check internet connection (Google Cloud API requires connectivity)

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
2. Ensure key is correctly placed in `Jaarvis.py` line ~75
3. Check for typos or extra spaces
4. Verify API has appropriate permissions

## 📁 File Structure

```
Jaarvis/
├── Jaarvis.py           # Main application
├── README.md            # This file
├── requirements.txt     # Python dependencies
├── jarvis.gif           # Optional: GIF animation for UI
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

- **API Key**: Store securely; never commit to version control
- **Speech Data**: Google Cloud processes speech per their [privacy policy](https://policies.google.com/privacy)
- **Local Processing**: Audio files are temporary and auto-deleted
- **No Cloud Storage**: Music and responses are not persisted

## 🤝 Contributing

To extend Jaarvis:

1. **Add New Commands**: Modify `process_query()` function
2. **Custom TTS**: Extend `speak_via_wav_winsound()` pattern
3. **Music Sources**: Add providers in `search_youtube_song()`
4. **GUI Enhancements**: Modify CustomTkinter layout in bottom section

## 📝 License

Open source. Modify and distribute freely with attribution.

## 🐛 Known Limitations

- **Windows-Centric**: Primary development for Windows; SAPI5 is Windows-specific
- **Internet Required**: AI features and music search need active connection
- **GUI Rendering**: CTk may require updated graphics drivers on older systems
- **Audio Formats**: Some formats need VLC; WebM/M4A have limited support without it

## 🚀 Performance Optimization

For better performance:
1. Use SSD for faster temporary file I/O
2. Reduce ambient noise calibration time if using quiet environment
3. Limit concurrent API calls (current design is single-query)
4. Increase timeout values if using slower internet

## 📞 Support & Feedback

For issues, suggestions, or contributions:
1. Check this README's Troubleshooting section
2. Review console output for diagnostic messages
3. Test individual components (TTS, speech recognition, etc.) separately
4. Ensure all dependencies are correctly installed

---

**Version**: 1.0    
**Status**: Production Ready ✅

