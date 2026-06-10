import json
import urllib.request
import urllib.error
import os
import random

CONFIG_FILE = os.path.join(os.path.dirname(__file__), "config.json")

def get_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {}

def get_voicebox_url():
    return get_config().get("voicebox_url", "http://127.0.0.1:17493")

def print_connection_error():
    print("Voicebox API is not available.")
    print("Если вы хотите сгенерировать аудио, вам необходимо запустить Voicebox (версия 5.0.0 проверена и работает).")
    print(f"Текущий URL в конфиге: {get_voicebox_url()}")

def is_voicebox_available():
    url = get_voicebox_url()
    try:
        req = urllib.request.Request(f"{url}/health")
        with urllib.request.urlopen(req, timeout=2) as response:
            health = json.loads(response.read().decode())
            return health.get("status") == "healthy"
    except Exception:
        return False

def get_german_profile(text=None):
    url = get_voicebox_url()
    config = get_config()
    target_profile_name = config.get("profile_name")
    
    try:
        req = urllib.request.Request(f"{url}/profiles")
        with urllib.request.urlopen(req, timeout=2) as response:
            profiles = json.loads(response.read().decode())
            
            # Find all German profiles
            de_profiles = [p for p in profiles if p.get("language") == "de"]
            
            if target_profile_name == "random":
                if de_profiles:
                    if text:
                        text_lower = text.lower()
                        # Heuristic for female name introduction
                        female_names = ["anna", "maria", "julia", "sarah", "laura", "lena", "lisa", "marie", "sophie", "emma"]
                        is_female = any(
                            f"ich heiße {name}" in text_lower or 
                            f"ich bin {name}" in text_lower or 
                            f"mein name ist {name}" in text_lower 
                            for name in female_names
                        )
                        if is_female:
                            # Filter for known female voices
                            female_profiles = [p for p in de_profiles if "vivian" in p.get("name", "").lower() or "serena" in p.get("name", "").lower()]
                            if female_profiles:
                                return random.choice(female_profiles)
                    return random.choice(de_profiles)
            
            # If a specific profile is configured, try to find it first
            if target_profile_name and target_profile_name != "random":
                for p in profiles:
                    if p.get("name") == target_profile_name:
                        return p
                        
            # Fallback to the first German profile
            if de_profiles:
                return de_profiles[0]
    except Exception:
        pass
    return None

def get_wav_duration(file_path):
    try:
        import wave
        with wave.open(file_path, "rb") as w:
            frames = w.getnframes()
            rate = w.getframerate()
            return frames / float(rate)
    except Exception as e:
        print(f"Error reading WAV duration: {e}")
        return 999.0

def _generate_audio_file_single(text, output_path):
    profile = get_german_profile(text)
    if not profile:
        return False
        
    url = get_voicebox_url()
    config = get_config()
    engine = config.get("engine") or profile.get("default_engine", "qwen_custom_voice")
    
    try:
        payload = {
            "text": text,
            "profile_id": profile["id"],
            "language": "de",
            "engine": engine
        }
        
        model_size = config.get("model_size")
        if model_size:
            payload["model_size"] = model_size
            
        data = json.dumps(payload).encode("utf-8")
        
        req = urllib.request.Request(
            f"{url}/generate/stream", 
            data=data, 
            headers={"Content-Type": "application/json"}
        )
        
        with urllib.request.urlopen(req, timeout=120) as response:
            audio_data = response.read()
            os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
            with open(output_path, "wb") as f:
                f.write(audio_data)
        return True
    except Exception as e:
        print(f"Failed to generate audio: {e}")
        return False

def generate_audio_file(text, output_path):
    """Generate audio file for the given text. Skips if file already exists."""
    if os.path.exists(output_path):
        return True  # Already exists
    return _generate_audio_file_single(text, output_path)

