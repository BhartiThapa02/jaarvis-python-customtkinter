import threading
import os
import sys
import time
import io
import platform
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Check for required dependencies
try:
    import speech_recognition as sr
except ImportError:
    print("Error: speech_recognition not installed. Run: pip install SpeechRecognition")
    sys.exit(1)

try:
    import pyttsx3
except ImportError:
    print("Error: pyttsx3 not installed. Run: pip install pyttsx3")
    sys.exit(1)

try:
    from google import genai
except ImportError:
    print("Error: google-genai not installed. Run: pip install google-genai")
    sys.exit(1)

try:
    import customtkinter as ctk
except ImportError:
    print("Error: customtkinter not installed. Run: pip install customtkinter")
    sys.exit(1)

try:
    from PIL import Image, ImageTk, ImageSequence
except ImportError:
    print("Error: Pillow not installed. Run: pip install Pillow")
    sys.exit(1)

# Media player dependencies
try:
    import yt_dlp
    ytdlp_available = True
except ImportError:
    print("⚠️  yt-dlp not installed. Music playback will be limited.")
    print("   Install with: pip install yt-dlp")
    ytdlp_available = False

try:
    import pygame
    pygame.mixer.init()
    pygame_available = True
except ImportError:
    print("⚠️  pygame not installed. Music playback will be limited.")
    print("   Install with: pip install pygame")
    pygame_available = False

try:
    import vlc
    vlc_available = True
except (ImportError, FileNotFoundError, OSError) as e:
    print(f"⚠️  python-vlc not available: {e}")
    print("   VLC player not installed or not found. Some audio formats may not work.")
    print("   Install VLC from https://www.videolan.org/vlc/")
    vlc_available = False

# Windows Media Player COM for webm/m4a support (Windows only, no installation needed)
windows_wmp_available = False
if platform.system() == 'Windows':
    try:
        import win32com.client
        windows_wmp_available = True
    except ImportError:
        pass

# Configuration - Load from .env file
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL = "gemini-2.0-flash"

# Initialize clients
if API_KEY:
    try:
        client = genai.Client(api_key=API_KEY)
        print("✓ Gemini API initialized successfully")
    except Exception as e:
        print(f"Error initializing Gemini client: {e}")
        client = None
else:
    client = None
    print("❌ Warning: GEMINI_API_KEY not found in .env file. Please create .env and add your API key.")
    print("   See .env.example for reference.")

# Initialize speech recognition
try:
    recognizer = sr.Recognizer()
    mic = sr.Microphone()
    print("✓ Microphone initialized successfully")
except Exception as e:
    print(f"Error initializing microphone: {e}")
    print("Make sure PyAudio is installed.")
    mic = None
    recognizer = None

# Initialize TTS engine
engine = None
try:
    engine = pyttsx3.init('sapi5')
    
    if engine:
        # Get available voices and use the first one
        try:
            voices = engine.getProperty('voices')
            if voices and len(voices) > 0:
                # Try to find a good voice (prefer English voices)
                for voice in voices:
                    if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                        engine.setProperty('voice', voice.id)
                        print(f"✓ Using voice: {voice.name}")
                        break
                else:
                    engine.setProperty('voice', voices[0].id)
                    print(f"✓ Using voice: {voices[0].name}")
        except Exception as e:
            print(f"⚠️  Could not set voice: {e}")
        
        # Set properties - ensure volume is maximum
        engine.setProperty('rate', 150)
        engine.setProperty('volume', 1.0)
        
        # Verify it's actually set
        actual_vol = engine.getProperty('volume')
        actual_rate = engine.getProperty('rate')
        print(f"✓ Text-to-speech initialized - Volume: {actual_vol}, Rate: {actual_rate}")
except Exception as e:
    print(f"❌ Error initializing TTS: {e}")
    import traceback
    traceback.print_exc()
    engine = None

# Global state
running = False
listening = False
is_speaking = False
status_label = None
music_status_label = None
gif_label = None
frames = []
animation_running = False
frame_index = 0
pause_btn = None

# Media player state
current_song = None
is_playing = False
music_thread = None
paused = False
vlc_player = None
wmp_player = None

def set_speaking_state(speaking):
    """Update speaking state to control GIF animation speed"""
    global is_speaking
    is_speaking = speaking

# TTS lock for thread safety
tts_lock = threading.Lock()
tts_queue = []
tts_processing = False

def _speak_in_thread(text_to_speak):
    """Run TTS - create fresh engine in thread with proper COM initialization"""
    global is_speaking, engine
    
    com_initialized = False
    tts_engine = None
    
    try:
        # Initialize COM for Windows (REQUIRED for SAPI5 in threads)
        try:
            import pythoncom
            pythoncom.CoInitialize()
            com_initialized = True
        except Exception as e:
            print(f"⚠️  COM initialization failed: {e}")
        
        set_speaking_state(True)
        if status_label:
            root.after(0, lambda: status_label.configure(text="Status: Speaking..."))
        
        print(f"   → Speaking: {text_to_speak[:50]}...")
        
        # Create a NEW engine instance in this thread (required for COM)
        try:
            tts_engine = pyttsx3.init('sapi5')
            
            # Set properties exactly like the working engine
            tts_engine.setProperty('rate', 150)
            tts_engine.setProperty('volume', 1.0)
            
            # Set voice to match the working engine
            try:
                voices = tts_engine.getProperty('voices')
                if voices and len(voices) > 0:
                    # Use the same voice selection logic
                    voice_set = False
                    for voice in voices:
                        if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                            tts_engine.setProperty('voice', voice.id)
                            voice_set = True
                            break
                    if not voice_set:
                        tts_engine.setProperty('voice', voices[0].id)
            except:
                pass
            
            # CRITICAL: Actually speak
            tts_engine.say(text_to_speak)
            tts_engine.runAndWait()  # This MUST complete for sound to play
            
            print("   ✓ Speech completed")
            
        except Exception as e:
            print(f"❌ TTS Error creating engine: {e}")
            import traceback
            traceback.print_exc()
            
            # Fallback: Try using global engine via main thread
            if engine:
                try:
                    print("   → Trying fallback with global engine...")
                    def speak_fallback():
                        try:
                            engine.say(text_to_speak)
                            engine.runAndWait()
                            print("   ✓ Speech completed (fallback)")
                        except Exception as e2:
                            print(f"❌ Fallback failed: {e2}")
                    root.after(0, speak_fallback)
                    time.sleep(len(text_to_speak) * 0.1 + 2)
                except Exception as e2:
                    print(f"❌ Fallback error: {e2}")
        
        set_speaking_state(False)
        if status_label:
            root.after(0, lambda: status_label.configure(text="Status: Ready - Listening..."))
        
    except Exception as e:
        print(f"❌ TTS Error: {e}")
        import traceback
        traceback.print_exc()
        set_speaking_state(False)
    finally:
        # Clean up
        if tts_engine:
            try:
                tts_engine.stop()
            except:
                pass
            try:
                del tts_engine
            except:
                pass
        if com_initialized:
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except:
                pass

def _process_tts_queue():
    """Process TTS queue - use global engine in main thread to ensure sound works"""
    global tts_processing, engine, is_speaking
    
    if not tts_queue:
        return
    
    if tts_processing:
        root.after(100, _process_tts_queue)
        return
    
    if not engine:
        print("❌ TTS engine not available")
        tts_queue.clear()
        return
    
    with tts_lock:
        if tts_processing or not tts_queue:
            return
        tts_processing = True
    
    # Get text to speak
    text_to_speak = tts_queue.pop(0)
    set_speaking_state(True)
    if status_label:
        status_label.configure(text="Status: Speaking...")
    
    print(f"🔊 Speaking: {text_to_speak[:50]}...")
    
    # Use a thread with a fresh engine - this is the only reliable way
    def speak_in_thread():
        global tts_processing, is_speaking
        com_initialized = False
        tts_engine = None
        
        try:
            # Initialize COM (REQUIRED for SAPI5 in threads)
            try:
                import pythoncom
                pythoncom.CoInitialize()
                com_initialized = True
            except:
                pass
            
            # Create a NEW engine in this thread
            try:
                tts_engine = pyttsx3.init('sapi5')
                
                # Set properties
                tts_engine.setProperty('rate', 150)
                tts_engine.setProperty('volume', 1.0)
                
                # Set voice
                try:
                    voices = tts_engine.getProperty('voices')
                    if voices and len(voices) > 0:
                        for voice in voices:
                            if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                                tts_engine.setProperty('voice', voice.id)
                                break
                        else:
                            tts_engine.setProperty('voice', voices[0].id)
                except:
                    pass
                
                # Verify and force volume
                vol = tts_engine.getProperty('volume')
                if vol < 1.0:
                    tts_engine.setProperty('volume', 1.0)
                    vol = 1.0
                
                print(f"   → Engine ready - Volume: {vol}, Rate: {tts_engine.getProperty('rate')}")
                print(f"   → Speaking: '{text_to_speak[:40]}...'")
                
                # CRITICAL: Actually speak - ensure it produces sound
                # Stop any previous speech first
                try:
                    tts_engine.stop()
                except:
                    pass
                
                # Speak the text
                tts_engine.say(text_to_speak)
                
                # runAndWait() blocks until speech completes - this should produce audible sound
                tts_engine.runAndWait()
                
                print("   ✓ Speech completed - check Windows Volume Mixer if no sound")
                
            except Exception as e:
                print(f"❌ TTS Error: {e}")
                import traceback
                traceback.print_exc()
            finally:
                if tts_engine:
                    try:
                        tts_engine.stop()
                        del tts_engine
                    except:
                        pass
            
            set_speaking_state(False)
            if status_label:
                root.after(0, lambda: status_label.configure(text="Status: Ready - Listening..."))
            
        except Exception as e:
            print(f"❌ Error in speak thread: {e}")
            import traceback
            traceback.print_exc()
            set_speaking_state(False)
        finally:
            if com_initialized:
                try:
                    import pythoncom
                    pythoncom.CoUninitialize()
                except:
                    pass
            tts_processing = False
            # Process next item if queue not empty
            if tts_queue:
                root.after(100, _process_tts_queue)
    
    # Start thread - use non-daemon so it completes
    thread = threading.Thread(target=speak_in_thread, daemon=False)
    thread.start()

def speak(text):
    """Convert text to speech - ensure it actually produces sound"""
    global is_speaking, tts_processing, engine
    
    if not text or not text.strip():
        return
    
    if not engine:
        print("❌ TTS engine not available")
        return
    
    print(f"🔊 Queued for speaking: {text[:50]}...")
    
    # Add to queue
    tts_queue.append(text)
    print(f"   → Queue length: {len(tts_queue)}")
    
    # Start processing if not already processing
    if not tts_processing:
        print("   → Starting TTS queue processing...")
        root.after(100, _process_tts_queue)
    else:
        print("   → TTS already processing, queued...")

def wait_for_tts_completion(timeout=10):
    """Wait until TTS queue is empty and no speech is in progress.

    Returns True if TTS finished within timeout, False otherwise.
    """
    start = time.time()
    while True:
        # If nothing in queue, not processing and not speaking, we're done
        if (not tts_queue) and (not tts_processing) and (not is_speaking):
            return True
        if time.time() - start > timeout:
            return False
        time.sleep(0.1)


def speak_and_wait(text, timeout=15):
    """Speak the given text synchronously (blocks until finished or timeout).

    Uses a fresh pyttsx3 engine in a worker thread and waits for completion.
    This is more reliable for cases where we must not start listening or playback
    until speech has finished.
    """
    print(f"🔊 speak_and_wait: starting for: {text[:60]}...")
    finished = threading.Event()

    def _worker():
        com_initialized = False
        tts_engine = None
        try:
            try:
                import pythoncom
                pythoncom.CoInitialize()
                com_initialized = True
            except Exception:
                pass

            print("   → speak_and_wait: worker initializing engine...")
            set_speaking_state(True)
            try:
                tts_engine = pyttsx3.init('sapi5')
                tts_engine.setProperty('rate', 150)
                tts_engine.setProperty('volume', 1.0)
                try:
                    voices = tts_engine.getProperty('voices')
                    if voices and len(voices) > 0:
                        for voice in voices:
                            if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                                tts_engine.setProperty('voice', voice.id)
                                break
                        else:
                            tts_engine.setProperty('voice', voices[0].id)
                except Exception:
                    pass

                # Speak and wait
                print("   → speak_and_wait: worker speaking...")
                tts_engine.say(text)
                tts_engine.runAndWait()
                print("   → speak_and_wait: worker finished speaking")
            except Exception as e:
                print(f"❌ speak_and_wait TTS error: {e}")
            finally:
                try:
                    if tts_engine:
                        tts_engine.stop()
                except:
                    pass

        finally:
            set_speaking_state(False)
            finished.set()
            if com_initialized:
                try:
                    import pythoncom
                    pythoncom.CoUninitialize()
                except:
                    pass

    thread = threading.Thread(target=_worker, daemon=False)
    thread.start()

    # Wait for worker to signal completion (speech finished)
    done = finished.wait(timeout)
    if done:
        print("   → speak_and_wait: completed successfully")
        return True

    print("⚠️  speak_and_wait: worker did not finish within timeout, trying main-thread fallback...")

    # Fallback: try using the global engine on the main thread via root.after
    if engine:
        fallback_done = threading.Event()

        def _main_speak():
            try:
                print("   → speak_and_wait: main-thread fallback speaking...")
                engine.say(text)
                engine.runAndWait()
                print("   → speak_and_wait: main-thread fallback finished")
            except Exception as e:
                print(f"❌ speak_and_wait main-thread fallback error: {e}")
            finally:
                fallback_done.set()

        try:
            root.after(0, _main_speak)
            waited_main = fallback_done.wait(max(5, timeout//2))
            if waited_main:
                print("   → speak_and_wait: main-thread fallback completed")
                return True
            else:
                print("⚠️  speak_and_wait: main-thread fallback timed out")
        except Exception as e:
            print(f"❌ speak_and_wait scheduling fallback failed: {e}")

    print("❌ speak_and_wait: all methods failed or timed out")
    return False


def speak_on_main_thread(text, timeout=12):
    """Force speaking on the main thread using the global `engine`.

    Returns True if speech completed within timeout, False otherwise.
    """
    if not engine:
        print("❌ speak_on_main_thread: no global TTS engine available")
        return False

    completed = threading.Event()

    def _speak():
        try:
            print(f"   → speak_on_main_thread: speaking: {text[:60]}...")
            engine.say(text)
            engine.runAndWait()
            print("   → speak_on_main_thread: finished")
        except Exception as e:
            print(f"❌ speak_on_main_thread error: {e}")
        finally:
            completed.set()

    try:
        root.after(0, _speak)
        ok = completed.wait(timeout)
        if not ok:
            print("⚠️  speak_on_main_thread timed out")
        return ok
    except Exception as e:
        print(f"❌ speak_on_main_thread scheduling failed: {e}")
        return False


def speak_via_wav_winsound(text, timeout=12):
    """Render TTS to WAV file and play via winsound (most reliable on Windows).

    Returns True if speech completed, False otherwise.
    """
    import winsound

    print(f"🔊 speak_via_wav_winsound: rendering to WAV: {text[:60]}...")

    wav_file = "jaarvis_tts_temp.wav"
    completed = threading.Event()

    def _render_and_play():
        tts_engine = None
        try:
            # Create a fresh TTS engine to render to file
            print("   → speak_via_wav_winsound: initializing engine for WAV render...")
            tts_engine = pyttsx3.init('sapi5')
            tts_engine.setProperty('rate', 150)
            tts_engine.setProperty('volume', 1.0)

            # Set voice
            try:
                voices = tts_engine.getProperty('voices')
                if voices and len(voices) > 0:
                    for voice in voices:
                        if 'english' in voice.name.lower() or 'en' in voice.id.lower():
                            tts_engine.setProperty('voice', voice.id)
                            break
                    else:
                        tts_engine.setProperty('voice', voices[0].id)
            except Exception:
                pass

            # Save to WAV file
            print(f"   → speak_via_wav_winsound: saving to {wav_file}...")
            tts_engine.save_to_file(text, wav_file)
            tts_engine.runAndWait()

            # Check if file was created
            if not os.path.exists(wav_file):
                print(f"❌ speak_via_wav_winsound: WAV file not created")
                completed.set()
                return

            print(f"   → speak_via_wav_winsound: playing WAV file...")
            set_speaking_state(True)

            # Play the WAV file using winsound
            try:
                winsound.PlaySound(wav_file, winsound.SND_FILENAME | winsound.SND_NODEFAULT)
                print("   → speak_via_wav_winsound: WAV playback finished")
            except Exception as e:
                print(f"❌ speak_via_wav_winsound: winsound playback failed: {e}")

            set_speaking_state(False)

            # Clean up WAV file
            try:
                if os.path.exists(wav_file):
                    os.remove(wav_file)
                    print(f"   → speak_via_wav_winsound: cleaned up {wav_file}")
            except Exception as e:
                print(f"⚠️  speak_via_wav_winsound: cleanup failed: {e}")

        except Exception as e:
            print(f"❌ speak_via_wav_winsound error: {e}")
            set_speaking_state(False)
        finally:
            if tts_engine:
                try:
                    tts_engine.stop()
                except:
                    pass
            completed.set()

    thread = threading.Thread(target=_render_and_play, daemon=False)
    thread.start()
    ok = completed.wait(timeout)
    if not ok:
        print("⚠️  speak_via_wav_winsound timed out")
    return ok

def search_youtube_song(query):
    """Search YouTube and get the first result"""
    if not ytdlp_available:
        return None
    
    try:
        # Clean query
        query = query.lower()
        words_to_remove = ["play", "song", "music", "youtube", "on youtube", "jarvis", "jaarvis"]
        for word in words_to_remove:
            query = query.replace(word, "").strip()
        
        query = " ".join(query.split())
        
        if not query:
            return None
        
        print(f"🔍 Searching YouTube for: {query}")
        
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': True,
            'default_search': 'ytsearch1',
        }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            search_query = f"ytsearch1:{query}"
            info = ydl.extract_info(search_query, download=False)
            
            if info and 'entries' in info and len(info['entries']) > 0:
                video_info = info['entries'][0]
                video_url = f"https://www.youtube.com/watch?v={video_info['id']}"
                video_title = video_info.get('title', 'Unknown')
                print(f"✓ Found: {video_title}")
                return {'url': video_url, 'title': video_title, 'id': video_info['id']}
        
        return None
    except Exception as e:
        print(f"❌ Error searching YouTube: {e}")
        return None

def play_audio_stream(video_info):
    """Play audio from YouTube using pygame (in-app, no external windows)"""
    global is_playing, current_song, paused
    
    if not pygame_available or not ytdlp_available:
        print("❌ Media libraries not available")
        return
    
    try:
        url = video_info['url']
        title = video_info['title']
        
        is_playing = True
        paused = False
        current_song = title
        
        # Update UI
        if status_label:
            root.after(0, lambda: update_status(f"Playing: {title[:30]}..."))
        if music_status_label:
            root.after(0, lambda: music_status_label.configure(text=f"Now Playing: {title}"))
        if pause_btn:
            root.after(0, lambda: pause_btn.configure(text="⏸"))
        
        # Speak song name BEFORE starting playback (WAV with main-thread fallback)
        print(f"🔊 Announcing song: {title}")
        spoke = speak_via_wav_winsound(f"Playing {title}", timeout=12)
        if not spoke:
            print("   → song WAV playback failed, trying main-thread fallback...")
            spoke = speak_on_main_thread(f"Playing {title}", timeout=12)
        if not spoke:
            print("   → main-thread announcement failed, trying speak_and_wait fallback...")
            speak_and_wait(f"Playing {title}", timeout=12)
        print("   → Announcement completed (or timed out), starting playback")
        
        # Download audio - prefer formats pygame can play
        print(f"📥 Downloading: {title}")
        
        # Configure yt-dlp to get best audio format
        # Try to get formats that pygame can play directly (mp3, ogg, wav)
        ydl_opts = {
            'format': 'bestaudio[ext=mp3]/bestaudio[ext=ogg]/bestaudio[ext=wav]/bestaudio',
            'outtmpl': 'temp_audio.%(ext)s',
            'quiet': True,
            'no_warnings': True,
            'postprocessors': [],
            'noplaylist': True,
        }
        
        # Download audio
        downloaded = False
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
                downloaded = True
        except Exception as e:
            print(f"❌ Download failed: {e}")
            speak("Sorry, I couldn't download the song.")
            is_playing = False
            current_song = None
            return
        
        # Find downloaded file - check all possible extensions
        audio_file = None
        possible_extensions = ['mp3', 'ogg', 'wav', 'm4a', 'webm', 'opus', 'mp4', 'flac', 'mkv']
        for ext in possible_extensions:
            filename = f'temp_audio.{ext}'
            if os.path.exists(filename):
                audio_file = filename
                print(f"✓ Found audio file: {audio_file}")
                break
        
        # Check if it's a pygame-compatible format
        pygame_compatible = audio_file and audio_file.endswith(('.mp3', '.ogg', '.wav'))
        
        if not audio_file:
            print("❌ Audio file not found")
            is_playing = False
            current_song = None
            speak("Sorry, I couldn't download the audio file.")
            return
        
        # Play audio - try multiple methods
        playback_success = False
        
        # Method 1: Try pygame for compatible formats (mp3, ogg, wav)
        if pygame_available and pygame_compatible:
            try:
                print(f"▶️  Playing with pygame: {title}")
                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.set_volume(0.8)
                pygame.mixer.music.play()
                
                # Update UI while playing - handle pause/resume
                while is_playing:
                    if not paused:
                        if not pygame.mixer.music.get_busy():
                            break
                    time.sleep(0.1)
                
                try:
                    pygame.mixer.music.stop()
                except:
                    pass
                playback_success = True
                print("✓ Playback successful (pygame)")
            except Exception as e:
                print(f"⚠️  pygame playback failed: {e}")
        
        # Method 2: Try vlc for webm/m4a/opus formats (supports all formats natively)
        if not playback_success and vlc_available and not pygame_compatible:
            try:
                print(f"▶️  Playing with vlc: {title}")
                global vlc_player
                
                # Create vlc instance and player
                vlc_instance = vlc.Instance('--intf', 'dummy', '--quiet')
                vlc_player = vlc_instance.media_player_new()
                
                # Create media from file
                media = vlc_instance.media_new(audio_file)
                vlc_player.set_media(media)
                vlc_player.audio_set_volume(80)  # 0-100
                vlc_player.play()
                
                # Wait for playback to start
                time.sleep(0.5)
                
                # Play until finished or stopped
                while is_playing:
                    state = vlc_player.get_state()
                    if state == vlc.State.Ended or state == vlc.State.Stopped:
                        break
                    if paused:
                        vlc_player.pause()
                    else:
                        if state == vlc.State.Paused:
                            vlc_player.play()
                    time.sleep(0.1)
                
                # Stop and cleanup
                try:
                    vlc_player.stop()
                    vlc_player.release()
                    vlc_player = None
                except:
                    pass
                
                playback_success = True
                print("✓ Playback successful (vlc)")
            except Exception as e:
                print(f"⚠️  vlc playback failed: {e}")
                try:
                    if vlc_player:
                        vlc_player.stop()
                        vlc_player.release()
                        vlc_player = None
                except:
                    pass
        
        # Method 3: Try Windows Media Player COM for webm/m4a (Windows only, no installation needed)
        if not playback_success and windows_wmp_available and not pygame_compatible:
            try:
                print(f"▶️  Playing with Windows Media Player: {title}")
                import win32com.client
                global wmp_player
                
                # Create Windows Media Player COM object
                wmp_player = win32com.client.Dispatch("WMPlayer.OCX")
                media = wmp_player.newMedia(audio_file)
                wmp_player.currentPlaylist.appendItem(media)
                wmp_player.controls.play()
                wmp_player.settings.volume = 80
                
                # Wait for playback to start
                time.sleep(0.5)
                
                # Play until finished or stopped
                while is_playing:
                    if paused:
                        wmp_player.controls.pause()
                    else:
                        if wmp_player.playState == 1:  # Stopped
                            break
                        elif wmp_player.playState == 2:  # Paused
                            if not paused:
                                wmp_player.controls.play()
                    time.sleep(0.1)
                
                # Stop and cleanup
                try:
                    wmp_player.controls.stop()
                    wmp_player.close()
                    wmp_player = None
                except:
                    pass
                
                playback_success = True
                print("✓ Playback successful (Windows Media Player)")
            except Exception as e:
                print(f"⚠️  Windows Media Player playback failed: {e}")
                import traceback
                traceback.print_exc()
                try:
                    if wmp_player:
                        wmp_player.controls.stop()
                        wmp_player.close()
                        wmp_player = None
                except:
                    pass
        
        # If all methods failed
        if not playback_success:
            print(f"❌ Cannot play format: {audio_file}")
            if not pygame_compatible:
                speak("Sorry, I couldn't play this audio format. The file format is not supported. Please try a different song.")
            else:
                speak("Sorry, I couldn't play this audio. Please try again.")
            is_playing = False
            current_song = None
            # Clean up
            try:
                if audio_file and os.path.exists(audio_file):
                    os.remove(audio_file)
            except:
                pass
            return
        
        # Clean up after successful playback
        try:
            if audio_file and os.path.exists(audio_file):
                os.remove(audio_file)
        except:
            pass
        
        is_playing = False
        paused = False
        current_song = None
        
        if status_label:
            root.after(0, lambda: update_status("Ready - Listening..."))
        if music_status_label:
            root.after(0, lambda: music_status_label.configure(text="No song playing"))
        
    except Exception as e:
        print(f"❌ Error playing audio: {e}")
        import traceback
        traceback.print_exc()
        is_playing = False
        current_song = None
        speak("Sorry, I encountered an error playing the song.")
        if status_label:
            root.after(0, lambda: update_status("Error"))
        if music_status_label:
            root.after(0, lambda: music_status_label.configure(text="Error"))

def play_youtube_song(query):
    """Play YouTube song in the app"""
    global music_thread, is_playing
    
    if not ytdlp_available:
        speak("Music playback is not available. Please install yt-dlp.")
        return False
    
    if not pygame_available and not vlc_available and not windows_wmp_available:
        speak("Music playback is not available. Please install pygame.")
        return False
    
    try:
        # Stop current playback
        if is_playing:
            stop_music()
            time.sleep(0.5)
        
        # Search for song
        video_info = search_youtube_song(query)
        if not video_info:
            speak("Sorry, I couldn't find that song.")
            return False
        
        # Play in background thread
        music_thread = threading.Thread(
            target=play_audio_stream,
            args=(video_info,),
            daemon=True
        )
        music_thread.start()
        
        return True
    except Exception as e:
        print(f"Error playing YouTube song: {e}")
        speak("Sorry, I encountered an error playing the song.")
        return False

def stop_music():
    """Stop current music playback"""
    global is_playing, current_song, paused, vlc_player, wmp_player
    is_playing = False
    paused = False
    current_song = None
    try:
        if pygame_available:
            pygame.mixer.music.stop()
    except:
        pass
    try:
        if vlc_player:
            vlc_player.stop()
            vlc_player.release()
            vlc_player = None
    except:
        pass
    try:
        if wmp_player:
            wmp_player.controls.stop()
            wmp_player.close()
            wmp_player = None
    except:
        pass
    if music_status_label:
        root.after(0, lambda: music_status_label.configure(text="No song playing"))
    if status_label:
        root.after(0, lambda: update_status("Music stopped"))
    print("⏹️  Music stopped")

def pause_music():
    """Pause/resume music"""
    global paused, is_playing, pause_btn, vlc_player, wmp_player
    if is_playing:
        if paused:
            try:
                if pygame_available:
                    try:
                        if pygame.mixer.music.get_busy():
                            pygame.mixer.music.unpause()
                    except:
                        pass
                elif vlc_player:
                    vlc_player.play()
                elif wmp_player:
                    wmp_player.controls.play()
                paused = False
                speak("Music resumed")
                if music_status_label:
                    root.after(0, lambda: music_status_label.configure(text=f"Now Playing: {current_song or 'Unknown'}"))
                if pause_btn:
                    root.after(0, lambda: pause_btn.configure(text="⏸"))
            except:
                pass
        else:
            try:
                if pygame_available:
                    pygame.mixer.music.pause()
                elif vlc_player:
                    vlc_player.pause()
                elif wmp_player:
                    wmp_player.controls.pause()
                paused = True
                speak("Music paused")
                if music_status_label:
                    root.after(0, lambda: music_status_label.configure(text=f"Paused: {current_song or 'Unknown'}"))
                if pause_btn:
                    root.after(0, lambda: pause_btn.configure(text="▶"))
            except:
                pass
    else:
        speak("No music is currently playing.")

def process_query(text):
    """Process user query and determine action"""
    text_lower = text.lower()
    
    # Check for music/song requests
    music_keywords = ["play", "song", "music", "youtube"]
    if any(keyword in text_lower for keyword in music_keywords):
        play_youtube_song(text)
        return True
    
    # Check for pause/stop commands
    if any(word in text_lower for word in ["pause", "pause music", "pause song"]):
        pause_music()
        return True
    
    if any(word in text_lower for word in ["stop music", "stop song", "stop the music"]):
        stop_music()
        speak("Music stopped")
        return True
    
    if any(word in text_lower for word in ["resume", "resume music", "resume song"]):
        pause_music()  # Toggle pause/resume
        return True
    
    return False

def get_ai_response(text):
    """Get response from Gemini AI"""
    if not client:
        return "Please configure your API key to use AI features."
    
    try:
        prompt = f"{text}. Please answer concisely in 20-30 words in a friendly, conversational manner."
        
        response = client.models.generate_content(
            model=MODEL,
            contents=prompt
        )
        answer = response.text.strip()
        return answer
    except Exception as e:
        print(f"Error getting AI response: {e}")
        return "I'm sorry, I encountered an error. Please try again."

def listen_loop():
    """Main listening loop running in background thread"""
    global running, listening
    
    if mic is None:
        print("Error: Microphone not available.")
        update_status("Microphone error")
        speak("Microphone not available. Please check installation.")
        running = False
        return
    
    # Initial greeting - ensure it's spoken
    time.sleep(1.0)  # Small delay to ensure UI is ready
    print("🎤 Jaarvis greeting...")
    greeting_text = "Hello! I'm Jaarvis. How can I help you today?"
    # Speak greeting via WAV file with main-thread fallback for maximum reliability
    spoke = speak_via_wav_winsound(greeting_text, timeout=8)
    if not spoke:
        print("   → greeting WAV playback failed, trying main-thread fallback...")
        speak_on_main_thread(greeting_text, timeout=8)
    update_status("Ready - Listening...")
    print("✓ Greeting completed, ready to listen")
    
    while running:
        try:
            # Avoid opening the microphone while TTS is speaking to prevent
            # the assistant from hearing its own voice. Wait a short time
            # for any ongoing speech to finish before capturing audio.
            wait_start = time.time()
            while is_speaking and running:
                time.sleep(0.05)
                # safety timeout in case speaking flag isn't cleared
                if time.time() - wait_start > 10:
                    break

            with mic as source:
                listening = True
                # Double-check before starting to listen that we're not speaking
                start_wait = time.time()
                while is_speaking and running:
                    time.sleep(0.05)
                    if time.time() - start_wait > 10:
                        break
                recognizer.adjust_for_ambient_noise(source, duration=0.3)
                print("\n🎤 Listening...")
                update_status("Listening...")
                
                try:
                    audio = recognizer.listen(source, timeout=3, phrase_time_limit=8)
                except sr.WaitTimeoutError:
                    continue
            
            try:
                text = recognizer.recognize_google(audio)
                print(f"You: {text}")
                update_status(f"Heard: {text[:35]}...")
                
                # Check for exit commands
                if any(word in text.lower() for word in ["exit", "stop listening", "quit", "goodbye"]):
                    print("Goodbye!")
                    speak("Goodbye! Have a great day!")
                    running = False
                    update_status("Stopped")
                    break
                
                # Process the query
                if not process_query(text):
                    # Get AI response for general queries
                    answer = get_ai_response(text)
                    print(f"Jaarvis: {answer}")
                    if answer:
                        # Speak the answer via WAV with main-thread fallback for reliability
                        print(f"🔊 Speaking answer: {answer[:50]}...")
                        spoke = speak_via_wav_winsound(answer, timeout=8)
                        if not spoke:
                            print("   → answer WAV playback failed, trying main-thread fallback...")
                            speak_on_main_thread(answer, timeout=8)
                
                # After processing, continue listening
                update_status("Ready - Listening...")
                time.sleep(0.5)
                
            except sr.UnknownValueError:
                print("🤔 Didn't catch that. Please try again.")
                update_status("Didn't catch that...")
                time.sleep(0.5)
                continue
            except sr.RequestError as e:
                print(f"❌ Error with speech recognition service: {e}")
                update_status("Speech recognition error")
                speak("I'm having trouble with speech recognition. Please check your internet connection.")
                time.sleep(1)
                continue
                
        except Exception as e:
            print(f"Error in listen loop: {e}")
            import traceback
            traceback.print_exc()
            update_status(f"Error: {str(e)[:30]}")
            time.sleep(1)
            continue
    
    listening = False
    update_status("Stopped")

def start():
    """Start listening"""
    global running
    if mic is None:
        update_status("Microphone not available")
        speak("Microphone not available. Please check installation.")
        return
    
    if not running:
        running = True
        update_status("Starting...")
        threading.Thread(target=listen_loop, daemon=True).start()

def stop():
    """Stop listening"""
    global running
    running = False
    stop_music()
    print("Stopped listening.")
    update_status("Stopped")
    speak("Stopped listening")

def update_status(message):
    """Update status label in GUI"""
    global status_label
    if status_label:
        try:
            status_label.configure(text=f"Status: {message}")
        except:
            pass

def load_gif():
    """Load GIF file if it exists"""
    global frames, animation_running
    possible_paths = ["jarvis.gif", "Jaarvis.gif", "j-a-r-v-i-s.gif"]
    gif_path = None
    for path in possible_paths:
        if os.path.exists(path):
            gif_path = path
            break
    
    if gif_path and os.path.exists(gif_path):
        try:
            gif = Image.open(gif_path)
            # Convert to CTkImage to fix HighDPI warning
            frames = [
                ctk.CTkImage(
                    light_image=frame.copy().convert("RGBA").resize((400, 240), Image.Resampling.LANCZOS),
                    dark_image=frame.copy().convert("RGBA").resize((400, 240), Image.Resampling.LANCZOS),
                    size=(400, 240)
                )
                for frame in ImageSequence.Iterator(gif)
            ]
            if frames:
                animation_running = True
                animate()
                return True
        except Exception as e:
            print(f"Error loading GIF: {e}")
    
    if gif_label:
        placeholder_text = "🎤\n\nJaarvis AI\nVoice Assistant"
        gif_label.configure(text=placeholder_text, font=ctk.CTkFont(size=16))
    return False

def animate():
    """Animate GIF frames - faster when speaking"""
    global frame_index, animation_running, is_speaking
    if animation_running and frames:
        try:
            if gif_label:
                gif_label.configure(image=frames[frame_index])
                frame_index = (frame_index + 1) % len(frames)
                delay = 50 if is_speaking else 100
                root.after(delay, animate)
        except:
            animation_running = False

# GUI Setup with Modern Layout
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

root = ctk.CTk()
root.title("Jaarvis AI Assistant")
root.geometry("600x650")
root.resizable(False, False)

# Center window
try:
    root.update_idletasks()
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    window_width = 600
    window_height = 650
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    root.geometry(f'{window_width}x{window_height}+{x}+{y}')
except:
    pass

# Main container with gradient-like background
main_frame = ctk.CTkFrame(root, fg_color=("#1a1a2e", "#16213e"))
main_frame.pack(fill="both", expand=True, padx=15, pady=15)

# Title with modern styling
title_label = ctk.CTkLabel(
    main_frame, 
    text="🤖 Jaarvis AI", 
    font=ctk.CTkFont(size=28, weight="bold"),
    text_color="#00d4ff"
)
title_label.pack(pady=(10, 12))

# GIF display area with modern frame
gif_container = ctk.CTkFrame(main_frame, fg_color="transparent")
gif_container.pack(pady=8)

gif_frame = ctk.CTkFrame(
    gif_container, 
    width=420, 
    height=250,
    corner_radius=15,
    border_width=2,
    border_color="#00d4ff",
    fg_color=("#0f3460", "#16213e")
)
gif_frame.pack()
gif_frame.pack_propagate(False)

gif_label = ctk.CTkLabel(
    gif_frame, 
    text="", 
    width=420, 
    height=250,
    fg_color="transparent"
)
gif_label.pack(expand=True, fill="both", padx=10, pady=10)

# Music player section with modern design
music_frame = ctk.CTkFrame(
    main_frame, 
    corner_radius=12,
    border_width=2,
    border_color="#00d4ff",
    fg_color=("#0f3460", "#16213e")
)
music_frame.pack(pady=10, fill="x", padx=15)

music_title = ctk.CTkLabel(
    music_frame,
    text="🎵 Music",
    font=ctk.CTkFont(size=14, weight="bold"),
    text_color="#00d4ff"
)
music_title.pack(pady=(10, 5))

music_status_label = ctk.CTkLabel(
    music_frame,
    text="No song playing",
    font=ctk.CTkFont(size=12),
    text_color="#81C784"
)
music_status_label.pack(pady=5)

# Music controls with small buttons
music_controls = ctk.CTkFrame(music_frame, fg_color="transparent")
music_controls.pack(pady=8)

pause_btn = ctk.CTkButton(
    music_controls,
    text="⏸",
    width=50,
    height=35,
    command=pause_music,
    fg_color="#FF9800",
    hover_color="#F57C00",
    corner_radius=8,
    font=ctk.CTkFont(size=12, weight="bold")
)
pause_btn.pack(side="left", padx=5)

stop_music_btn = ctk.CTkButton(
    music_controls,
    text="⏹",
    width=50,
    height=35,
    command=stop_music,
    fg_color="#d32f2f",
    hover_color="#b71c1c",
    corner_radius=8,
    font=ctk.CTkFont(size=12, weight="bold")
)
stop_music_btn.pack(side="left", padx=5)

# Status label with modern styling
status_label = ctk.CTkLabel(
    main_frame, 
    text="Status: Ready", 
    font=ctk.CTkFont(size=16, weight="bold"),
    text_color="#81C784",
    bg_color="transparent"
)
status_label.pack(pady=15)

# Button container
button_container = ctk.CTkFrame(main_frame, fg_color="transparent")
button_container.pack(pady=15)

# Start button with modern design
start_button = ctk.CTkButton(
    button_container, 
    text="▶  START", 
    font=ctk.CTkFont(size=20, weight="bold"),
    width=180, 
    height=60, 
    command=start,
    fg_color="#00d4ff",
    hover_color="#0099cc",
    corner_radius=20,
    border_width=2,
    border_color="#00a8e6"
)
start_button.pack(side="left", padx=15, pady=8)

# Stop button with modern design
stop_button = ctk.CTkButton(
    button_container, 
    text="⏹  STOP", 
    font=ctk.CTkFont(size=20, weight="bold"),
    width=180, 
    height=60, 
    command=stop,
    fg_color="#d32f2f",
    hover_color="#b71c1c",
    corner_radius=20,
    border_width=2,
    border_color="#c62828"
)
stop_button.pack(side="left", padx=15, pady=8)

# Instructions with modern styling
instructions = ctk.CTkLabel(
    main_frame,
    text="Click 'START' and speak.\nSay 'play [song]' for music.",
    font=ctk.CTkFont(size=12),
    text_color="#B0BEC5",
    justify="center"
)
instructions.pack(pady=(12, 10))

# Load GIF
load_gif()

# Handle window close
def on_closing():
    global running
    running = False
    stop_music()
    try:
        root.destroy()
    except:
        pass

root.protocol("WM_DELETE_WINDOW", on_closing)

# Start GUI
print("=" * 70)
print("Jaarvis AI Assistant Starting...")
print("=" * 70)
print(f"✓ Window created")
print(f"✓ Music player available: {ytdlp_available and pygame_available}")

if not API_KEY:
    print("⚠️  Warning: API_KEY is empty.")
else:
    print(f"✓ API Key configured")

print("\n" + "=" * 70)
print("Window should be visible now!")
print("=" * 70 + "\n")

root.update()
root.deiconify()
root.focus_force()

try:
    root.mainloop()
except KeyboardInterrupt:
    print("\nExiting...")
    running = False
except Exception as e:
    print(f"❌ Error in GUI: {e}")
    import traceback
    traceback.print_exc()
    input("Press Enter to exit...")
