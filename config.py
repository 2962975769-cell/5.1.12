import os
from pathlib import Path
from datetime import datetime

class Config:
    BASE_DIR = Path(__file__).resolve().parent
    
    DATA_DIR = BASE_DIR / "data"
    DB_PATH = DATA_DIR / "memory_archive.db"
    
    PHOTO_DIRS = [
        Path.home() / "Pictures",
        Path.home() / "Photos",
    ]
    
    MUSIC_APPS = {
        "spotify": {
            "enabled": True,
            "cache_path": Path.home() / "AppData" / "Local" / "Spotify" / "Storage",
        },
        "itunes": {
            "enabled": True,
            "library_path": Path.home() / "Music" / "iTunes" / "iTunes Music Library.xml",
        },
        "lastfm": {
            "enabled": False,
            "api_key": "",
            "username": "",
        }
    }
    
    CALENDAR_SOURCES = {
        "google_calendar": {
            "enabled": False,
            "credentials_path": DATA_DIR / "google_credentials.json",
        },
        "outlook": {
            "enabled": False,
        },
        "local_ics": {
            "enabled": True,
            "ics_dir": DATA_DIR / "calendars",
        }
    }
    
    NLP_CONFIG = {
        "language": "zh",
        "emotion_model": "distilbert-base-uncased-finetuned-sst-2-english",
        "keyword_extraction": {
            "top_n": 10,
            "diversity": 0.7,
        }
    }
    
    VISUALIZATION = {
        "timeline_mode": "3d",
        "theme": "dark",
        "show_weather": True,
        "show_music": True,
        "show_emotions": True,
    }
    
    DAILY_SUMMARY = {
        "max_photos": 5,
        "max_songs": 3,
        "max_events": 5,
        "template": "detailed",
    }
    
    @classmethod
    def ensure_directories(cls):
        cls.DATA_DIR.mkdir(parents=True, exist_ok=True)
        (cls.DATA_DIR / "calendars").mkdir(parents=True, exist_ok=True)
        (cls.DATA_DIR / "exports").mkdir(parents=True, exist_ok=True)
        (cls.DATA_DIR / "cache").mkdir(parents=True, exist_ok=True)

Config.ensure_directories()
