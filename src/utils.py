import hashlib
import re
from datetime import datetime, date
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
import json

class EmotionType(Enum):
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    FEARFUL = "fearful"
    SURPRISED = "surprised"
    DISGUSTED = "disgusted"
    NEUTRAL = "neutral"
    EXCITED = "excited"
    CALM = "calm"
    NOSTALGIC = "nostalgic"

class WeatherCondition(Enum):
    SUNNY = "sunny"
    CLOUDY = "cloudy"
    RAINY = "rainy"
    SNOWY = "snowy"
    STORMY = "stormy"
    FOGGY = "foggy"
    WINDY = "windy"
    UNKNOWN = "unknown"

@dataclass
class Location:
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None

@dataclass
class PhotoData:
    id: str
    file_path: str
    filename: str
    capture_time: Optional[datetime] = None
    location: Optional[Location] = None
    camera_model: Optional[str] = None
    exposure: Optional[str] = None
    aperture: Optional[str] = None
    iso: Optional[int] = None
    focal_length: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    thumbnail_path: Optional[str] = None
    tags: List[str] = None
    description: Optional[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []

@dataclass
class MusicRecord:
    id: str
    title: str
    artist: str
    album: Optional[str] = None
    play_time: Optional[datetime] = None
    duration: Optional[int] = None
    genre: Optional[str] = None
    cover_url: Optional[str] = None
    platform: str = "unknown"
    mood_tags: List[str] = None
    
    def __post_init__(self):
        if self.mood_tags is None:
            self.mood_tags = []

@dataclass
class CalendarEvent:
    id: str
    title: str
    start_time: datetime
    end_time: datetime
    description: Optional[str] = None
    location: Optional[str] = None
    calendar_name: Optional[str] = None
    attendees: List[str] = None
    recurrence: Optional[str] = None
    
    def __post_init__(self):
        if self.attendees is None:
            self.attendees = []

@dataclass
class DailySummary:
    date: date
    weather: Optional[WeatherCondition] = None
    temperature: Optional[float] = None
    photos: List[PhotoData] = None
    music: List[MusicRecord] = None
    events: List[CalendarEvent] = None
    emotions: Dict[EmotionType, float] = None
    keywords: List[str] = None
    generated_text: Optional[str] = None
    
    def __post_init__(self):
        if self.photos is None:
            self.photos = []
        if self.music is None:
            self.music = []
        if self.events is None:
            self.events = []
        if self.emotions is None:
            self.emotions = {}
        if self.keywords is None:
            self.keywords = []

def generate_id(*args: Any) -> str:
    content = "|".join(str(arg) for arg in args)
    return hashlib.sha256(content.encode()).hexdigest()[:16]

def parse_date(date_str: str, formats: List[str] = None) -> Optional[datetime]:
    if formats is None:
        formats = [
            "%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y",
            "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
            "%Y%m%d", "%Y%m%dT%H%M%S"
        ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str.strip(), fmt)
        except (ValueError, TypeError):
            continue
    return None

def safe_dict_convert(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: safe_dict_convert(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [safe_dict_convert(item) for item in obj]
    elif isinstance(obj, Enum):
        return obj.value
    elif isinstance(obj, (datetime, date)):
        return obj.isoformat()
    elif hasattr(obj, "__dataclass_fields__"):
        return safe_dict_convert(asdict(obj))
    else:
        return obj

def extract_emojis(text: str) -> List[str]:
    emoji_pattern = re.compile(
        "["
        u"\U0001F600-\U0001F64F"
        u"\U0001F300-\U0001F5FF"
        u"\U0001F680-\U0001F6FF"
        u"\U0001F1E0-\U0001F1FF"
        u"\U00002500-\U00002BEF"
        u"\U00002702-\U000027B0"
        u"\U000024C2-\U0001F251"
        u"\U0001f926-\U0001f937"
        u"\U00010000-\U0010ffff"
        u"\u2640-\u2642"
        u"\u2600-\u2B55"
        u"\u200d"
        u"\u23cf"
        u"\u23e9"
        u"\u231a"
        u"\ufe0f"
        u"\u3030"
        "]+",
        flags=re.UNICODE
    )
    return emoji_pattern.findall(text)

def sanitize_filename(filename: str) -> str:
    invalid_chars = r'[<>:"/\\|?*]'
    sanitized = re.sub(invalid_chars, "_", filename)
    return sanitized.strip()
