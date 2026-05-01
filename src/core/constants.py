from dataclasses import dataclass
from typing import Dict, Tuple
from enum import Enum, auto


class ThemeType(Enum):
    LIGHT = auto()
    DARK = auto()


class TemplateType(Enum):
    DETAILED = "detailed"
    NARRATIVE = "narrative"


@dataclass(frozen=True)
class ColorConstants:
    WHITE = "#FFFFFF"
    BLACK = "#000000"
    
    PRIMARY_BLUE = "#3498DB"
    PRIMARY_DARK_BLUE = "#2980B9"
    SECONDARY_BLUE = "#87CEEB"
    DARK_BLUE = "#4169E1"
    NAVY_BLUE = "#483D8B"
    
    PRIMARY_GREEN = "#228B22"
    LIGHT_GREEN = "#90EE90"
    
    PRIMARY_RED = "#E74C3C"
    ORANGE_RED = "#FF4500"
    
    GOLD = "#FFD700"
    PINK = "#FF69B4"
    PURPLE = "#9932CC"
    CYAN = "#00CED1"
    BROWN = "#DEB887"
    
    GRAY_100 = "#F8F9FA"
    GRAY_200 = "#ECF0F1"
    GRAY_300 = "#BDC3C7"
    GRAY_400 = "#95A5A6"
    GRAY_500 = "#7F8C8D"
    GRAY_600 = "#808080"
    
    TEXT_DARK = "#2C3E50"
    TEXT_MEDIUM = "#34495E"
    TEXT_LIGHT = "#7F8C8D"
    
    SUCCESS = "#27AE60"
    WARNING = "#F39C12"
    ERROR = "#E74C3C"
    INFO = "#3498DB"


@dataclass(frozen=True)
class EmotionColors:
    HAPPY = ColorConstants.GOLD
    SAD = ColorConstants.DARK_BLUE
    ANGRY = ColorConstants.ORANGE_RED
    FEARFUL = ColorConstants.PURPLE
    SURPRISED = ColorConstants.CYAN
    DISGUSTED = ColorConstants.PRIMARY_GREEN
    NEUTRAL = ColorConstants.GRAY_600
    EXCITED = ColorConstants.PINK
    CALM = ColorConstants.SECONDARY_BLUE
    NOSTALGIC = ColorConstants.BROWN


@dataclass(frozen=True)
class WeatherColors:
    SUNNY = ColorConstants.GOLD
    CLOUDY = "#B0C4DE"
    RAINY = "#4682B4"
    SNOWY = ColorConstants.WHITE
    STORMY = ColorConstants.NAVY_BLUE
    FOGGY = ColorConstants.GRAY_300
    WINDY = ColorConstants.SECONDARY_BLUE
    UNKNOWN = ColorConstants.GRAY_600


@dataclass(frozen=True)
class WeatherEmojis:
    SUNNY = "☀️"
    CLOUDY = "☁️"
    RAINY = "🌧️"
    SNOWY = "❄️"
    STORMY = "⛈️"
    FOGGY = "🌫️"
    WINDY = "💨"
    UNKNOWN = "❓"


@dataclass(frozen=True)
class EmotionEmojis:
    HAPPY = "😊"
    SAD = "😢"
    ANGRY = "😠"
    FEARFUL = "😨"
    SURPRISED = "😲"
    DISGUSTED = "🤢"
    NEUTRAL = "😐"
    EXCITED = "🤩"
    CALM = "😌"
    NOSTALGIC = "🥺"


@dataclass(frozen=True)
class EmotionNamesCN:
    HAPPY = "快乐"
    SAD = "悲伤"
    ANGRY = "愤怒"
    FEARFUL = "恐惧"
    SURPRISED = "惊讶"
    DISGUSTED = "厌恶"
    NEUTRAL = "平静"
    EXCITED = "兴奋"
    CALM = "宁静"
    NOSTALGIC = "怀旧"


@dataclass(frozen=True)
class FontConstants:
    DEFAULT_FAMILY = "Microsoft YaHei UI"
    FALLBACK_FAMILY = "Arial"
    
    TITLE_SIZE = 18
    SUBTITLE_SIZE = 14
    HEADER_SIZE = 12
    NORMAL_SIZE = 10
    SMALL_SIZE = 8
    
    WEIGHT_NORMAL = "normal"
    WEIGHT_BOLD = "bold"


@dataclass(frozen=True)
class UIConstants:
    WINDOW_MIN_WIDTH = 1200
    WINDOW_MIN_HEIGHT = 700
    WINDOW_DEFAULT_WIDTH = 1400
    WINDOW_DEFAULT_HEIGHT = 900
    
    PADDING_SMALL = 5
    PADDING_MEDIUM = 10
    PADDING_LARGE = 15
    PADDING_XLARGE = 20
    
    MARGIN_SMALL = 5
    MARGIN_MEDIUM = 10
    MARGIN_LARGE = 15
    
    BORDER_WIDTH = 1
    BORDER_RADIUS = 5
    
    TIMELINE_POINT_SIZE_MIN = 10
    TIMELINE_POINT_SIZE_MAX = 30
    TIMELINE_MARKER_SIZE = 150
    TIMELINE_SPIRAL_BASE_RADIUS = 5
    TIMELINE_SPIRAL_RADIUS_INCREMENT = 0.5
    
    PHOTO_THUMBNAIL_SIZE = 100
    PHOTO_DISPLAY_LIMIT = 8
    
    MUSIC_DISPLAY_LIMIT = 5
    EVENT_DISPLAY_LIMIT = 5
    
    EMOTION_DISPLAY_THRESHOLD = 0.01
    EMOTION_BAR_LENGTH = 20
    KEYWORD_DISPLAY_LIMIT = 10
    
    DATE_FORMAT_DISPLAY = "%Y年%m月%d日"
    DATETIME_FORMAT_DISPLAY = "%Y-%m-%d %H:%M:%S"
    TIME_FORMAT_DISPLAY = "%H:%M"
    ISO_DATE_FORMAT = "%Y-%m-%d"
    
    CANVAS_MIN_WIDTH = 300
    CANVAS_MIN_HEIGHT = 200


@dataclass(frozen=True)
class NLPConstants:
    DEFAULT_LANGUAGE = "zh"
    SUPPORTED_LANGUAGES = ["zh", "en"]
    
    DEFAULT_KEYWORD_COUNT = 10
    KEYWORD_DIVERSITY = 0.7
    
    MIN_TOKEN_LENGTH = 2
    MIN_WORD_SCORE = 0.05
    
    EMOTION_MODEL_EN = "distilbert-base-uncased-finetuned-sst-2-english"
    EMOTION_MODEL_BERT = "bhadresh-savani/bert-base-uncased-emotion"


@dataclass(frozen=True)
class DatabaseConstants:
    DEFAULT_DB_NAME = "memory_archive.db"
    
    BATCH_SIZE = 100
    MAX_RETRY_COUNT = 3
    
    SQLITE_TIMEOUT = 30.0
    SQLITE_ISOLATION_LEVEL = None


@dataclass(frozen=True)
class MessageConstants:
    ERROR_DATABASE = "数据库操作失败"
    ERROR_FILE_NOT_FOUND = "文件不存在"
    ERROR_INVALID_DATE = "无效的日期格式"
    ERROR_NO_DATA = "未找到任何数据"
    ERROR_PERMISSION = "权限不足"
    
    INFO_SCAN_COMPLETE = "扫描完成"
    INFO_SUMMARY_GENERATED = "摘要生成成功"
    INFO_DATA_SAVED = "数据保存成功"
    
    WARN_NO_PHOTOS = "未发现照片"
    WARN_NO_MUSIC = "未发现音乐记录"
    WARN_NO_EVENTS = "未发现日历事件"
    WARN_EMPTY_SUMMARY = "该日期没有数据"


@dataclass(frozen=True)
class TemplateText:
    STORY_INTROS = [
        "在{}的这一天，",
        "回忆起{}那天，",
        "时间回到{}，",
        "{}是这样度过的：",
    ]
    
    PHOTO_TRANSITIONS = [
        "相机记录下了这些瞬间：",
        "镜头捕捉到了：",
        "照片里藏着这些回忆：",
    ]
    
    MUSIC_TRANSITIONS = [
        "耳边响起的是：",
        "当时播放的音乐是：",
        "旋律在记忆中回响：",
    ]
    
    EVENT_TRANSITIONS = [
        "日程安排得满满当当：",
        "这一天发生了这些事：",
        "忙碌中度过了：",
    ]
    
    WEATHER_DESCRIPTIONS = {
        "sunny": "阳光明媚",
        "cloudy": "多云转晴",
        "rainy": "细雨绵绵",
        "snowy": "雪花纷飞",
        "stormy": "风雨交加",
        "foggy": "雾气朦胧",
        "windy": "清风徐来",
        "unknown": "天气如常"
    }
    
    EMOTION_DESCRIPTIONS = {
        "happy": "心情愉悦",
        "sad": "略带伤感",
        "angry": "有些烦躁",
        "fearful": "忐忑不安",
        "surprised": "惊喜连连",
        "disgusted": "心生厌恶",
        "neutral": "心如止水",
        "excited": "兴奋不已",
        "calm": "平静安详",
        "nostalgic": "怀旧之情"
    }


COLORS = ColorConstants()
EMOTION_COLORS = EmotionColors()
WEATHER_COLORS = WeatherColors()
WEATHER_EMOJIS = WeatherEmojis()
EMOTION_EMOJIS = EmotionEmojis()
EMOTION_NAMES_CN = EmotionNamesCN()
FONTS = FontConstants()
UI = UIConstants()
NLP = NLPConstants()
DB = DatabaseConstants()
MESSAGES = MessageConstants()
TEMPLATES = TemplateText()


def get_emotion_color_map() -> Dict[str, str]:
    return {
        "happy": EMOTION_COLORS.HAPPY,
        "sad": EMOTION_COLORS.SAD,
        "angry": EMOTION_COLORS.ANGRY,
        "fearful": EMOTION_COLORS.FEARFUL,
        "surprised": EMOTION_COLORS.SURPRISED,
        "disgusted": EMOTION_COLORS.DISGUSTED,
        "neutral": EMOTION_COLORS.NEUTRAL,
        "excited": EMOTION_COLORS.EXCITED,
        "calm": EMOTION_COLORS.CALM,
        "nostalgic": EMOTION_COLORS.NOSTALGIC,
    }


def get_weather_color_map() -> Dict[str, str]:
    return {
        "sunny": WEATHER_COLORS.SUNNY,
        "cloudy": WEATHER_COLORS.CLOUDY,
        "rainy": WEATHER_COLORS.RAINY,
        "snowy": WEATHER_COLORS.SNOWY,
        "stormy": WEATHER_COLORS.STORMY,
        "foggy": WEATHER_COLORS.FOGGY,
        "windy": WEATHER_COLORS.WINDY,
        "unknown": WEATHER_COLORS.UNKNOWN,
    }


def get_weather_emoji_map() -> Dict[str, str]:
    return {
        "sunny": WEATHER_EMOJIS.SUNNY,
        "cloudy": WEATHER_EMOJIS.CLOUDY,
        "rainy": WEATHER_EMOJIS.RAINY,
        "snowy": WEATHER_EMOJIS.SNOWY,
        "stormy": WEATHER_EMOJIS.STORMY,
        "foggy": WEATHER_EMOJIS.FOGGY,
        "windy": WEATHER_EMOJIS.WINDY,
        "unknown": WEATHER_EMOJIS.UNKNOWN,
    }


def get_emotion_emoji_map() -> Dict[str, str]:
    return {
        "happy": EMOTION_EMOJIS.HAPPY,
        "sad": EMOTION_EMOJIS.SAD,
        "angry": EMOTION_EMOJIS.ANGRY,
        "fearful": EMOTION_EMOJIS.FEARFUL,
        "surprised": EMOTION_EMOJIS.SURPRISED,
        "disgusted": EMOTION_EMOJIS.DISGUSTED,
        "neutral": EMOTION_EMOJIS.NEUTRAL,
        "excited": EMOTION_EMOJIS.EXCITED,
        "calm": EMOTION_EMOJIS.CALM,
        "nostalgic": EMOTION_EMOJIS.NOSTALGIC,
    }


def get_emotion_name_cn_map() -> Dict[str, str]:
    return {
        "happy": EMOTION_NAMES_CN.HAPPY,
        "sad": EMOTION_NAMES_CN.SAD,
        "angry": EMOTION_NAMES_CN.ANGRY,
        "fearful": EMOTION_NAMES_CN.FEARFUL,
        "surprised": EMOTION_NAMES_CN.SURPRISED,
        "disgusted": EMOTION_NAMES_CN.DISGUSTED,
        "neutral": EMOTION_NAMES_CN.NEUTRAL,
        "excited": EMOTION_NAMES_CN.EXCITED,
        "calm": EMOTION_NAMES_CN.CALM,
        "nostalgic": EMOTION_NAMES_CN.NOSTALGIC,
    }
