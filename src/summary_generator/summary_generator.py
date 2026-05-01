from datetime import date, datetime, timedelta
from typing import List, Dict, Optional, Any
import random
from abc import ABC, abstractmethod

from src.utils import (
    DailySummary, PhotoData, MusicRecord, CalendarEvent,
    EmotionType, WeatherCondition, EmotionColorMapper
)
from src.nlp_analyzer.emotion_analyzer import EmotionAnalyzer
from src.nlp_analyzer.keyword_extractor import KeywordExtractor


class BaseTemplate(ABC):
    @abstractmethod
    def generate(self, summary: DailySummary) -> str:
        pass


class DetailedTemplate(BaseTemplate):
    def __init__(self, language: str = "zh"):
        self.language = language
    
    def generate(self, summary: DailySummary) -> str:
        parts = []
        
        date_str = summary.date.strftime("%Y年%m月%d日")
        parts.append(f"📅 {date_str} 的回忆\n")
        parts.append("=" * 40 + "\n")
        
        weather_info = self._format_weather(summary)
        if weather_info:
            parts.append(f"\n🌤️ 天气: {weather_info}\n")
        
        if summary.photos:
            photo_section = self._format_photos(summary.photos)
            parts.append(photo_section)
        
        if summary.music:
            music_section = self._format_music(summary.music)
            parts.append(music_section)
        
        if summary.events:
            event_section = self._format_events(summary.events)
            parts.append(event_section)
        
        if summary.emotions:
            emotion_section = self._format_emotions(summary.emotions)
            parts.append(emotion_section)
        
        if summary.keywords:
            keyword_section = self._format_keywords(summary.keywords)
            parts.append(keyword_section)
        
        return "".join(parts)
    
    def _format_weather(self, summary: DailySummary) -> str:
        if not summary.weather and summary.temperature is None:
            return ""
        
        weather_emoji = {
            WeatherCondition.SUNNY: '☀️ 晴天',
            WeatherCondition.CLOUDY: '☁️ 多云',
            WeatherCondition.RAINY: '🌧️ 雨天',
            WeatherCondition.SNOWY: '❄️ 雪天',
            WeatherCondition.STORMY: '⛈️ 暴风雨',
            WeatherCondition.FOGGY: '🌫️ 雾天',
            WeatherCondition.WINDY: '💨 大风',
            WeatherCondition.UNKNOWN: '❓ 未知'
        }
        
        parts = []
        if summary.weather:
            parts.append(weather_emoji.get(summary.weather, str(summary.weather.value)))
        
        if summary.temperature is not None:
            parts.append(f"{summary.temperature:.1f}°C")
        
        return " | ".join(parts)
    
    def _format_photos(self, photos: List[PhotoData]) -> str:
        if not photos:
            return ""
        
        lines = [f"\n📷 照片回忆 ({len(photos)}张):\n"]
        lines.append("-" * 30 + "\n")
        
        for i, photo in enumerate(photos[:5], 1):
            lines.append(f"  {i}. {photo.filename}\n")
            
            if photo.capture_time:
                lines.append(f"     拍摄时间: {photo.capture_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            
            if photo.location and photo.location.city:
                lines.append(f"     地点: {photo.location.city}\n")
            
            if photo.camera_model:
                lines.append(f"     相机: {photo.camera_model}\n")
            
            if photo.tags:
                lines.append(f"     标签: {', '.join(photo.tags)}\n")
            
            lines.append("\n")
        
        if len(photos) > 5:
            lines.append(f"  ... 还有 {len(photos) - 5} 张照片\n")
        
        return "".join(lines)
    
    def _format_music(self, music: List[MusicRecord]) -> str:
        if not music:
            return ""
        
        lines = [f"\n🎵 当时听的歌 ({len(music)}首):\n"]
        lines.append("-" * 30 + "\n")
        
        for i, record in enumerate(music[:5], 1):
            lines.append(f"  {i}. {record.title}\n")
            lines.append(f"     歌手: {record.artist}\n")
            
            if record.album:
                lines.append(f"     专辑: {record.album}\n")
            
            if record.play_time:
                lines.append(f"     播放时间: {record.play_time.strftime('%Y-%m-%d %H:%M')}\n")
            
            if record.platform:
                lines.append(f"     平台: {record.platform}\n")
            
            lines.append("\n")
        
        if len(music) > 5:
            lines.append(f"  ... 还有 {len(music) - 5} 首歌曲\n")
        
        return "".join(lines)
    
    def _format_events(self, events: List[CalendarEvent]) -> str:
        if not events:
            return ""
        
        lines = [f"\n📅 日程安排 ({len(events)}项):\n"]
        lines.append("-" * 30 + "\n")
        
        for i, event in enumerate(events[:5], 1):
            lines.append(f"  {i}. {event.title}\n")
            
            time_str = ""
            if event.start_time:
                time_str = event.start_time.strftime('%H:%M')
            if event.end_time:
                time_str += f" - {event.end_time.strftime('%H:%M')}"
            
            if time_str:
                lines.append(f"     时间: {time_str}\n")
            
            if event.location:
                lines.append(f"     地点: {event.location}\n")
            
            if event.description:
                desc = event.description[:100] + "..." if len(event.description) > 100 else event.description
                lines.append(f"     描述: {desc}\n")
            
            if event.attendees:
                lines.append(f"     参与者: {', '.join(event.attendees[:3])}\n")
            
            lines.append("\n")
        
        if len(events) > 5:
            lines.append(f"  ... 还有 {len(events) - 5} 项日程\n")
        
        return "".join(lines)
    
    def _format_emotions(self, emotions: Dict[EmotionType, float]) -> str:
        if not emotions:
            return ""
        
        lines = ["\n💭 情绪分析:\n"]
        lines.append("-" * 30 + "\n")
        
        emotion_names = {
            EmotionType.HAPPY: "快乐",
            EmotionType.SAD: "悲伤",
            EmotionType.ANGRY: "愤怒",
            EmotionType.FEARFUL: "恐惧",
            EmotionType.SURPRISED: "惊讶",
            EmotionType.DISGUSTED: "厌恶",
            EmotionType.NEUTRAL: "平静",
            EmotionType.EXCITED: "兴奋",
            EmotionType.CALM: "宁静",
            EmotionType.NOSTALGIC: "怀旧"
        }
        
        emotion_emoji = {
            EmotionType.HAPPY: "😊",
            EmotionType.SAD: "😢",
            EmotionType.ANGRY: "😠",
            EmotionType.FEARFUL: "😨",
            EmotionType.SURPRISED: "😲",
            EmotionType.DISGUSTED: "🤢",
            EmotionType.NEUTRAL: "😐",
            EmotionType.EXCITED: "🤩",
            EmotionType.CALM: "😌",
            EmotionType.NOSTALGIC: "🥺"
        }
        
        sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
        
        for emotion, score in sorted_emotions:
            if score > 0.01:
                emoji = emotion_emoji.get(emotion, "❓")
                name = emotion_names.get(emotion, emotion.value)
                bar_length = int(score * 20)
                bar = "█" * bar_length + "░" * (20 - bar_length)
                lines.append(f"  {emoji} {name:6s} |{bar}| {score*100:.1f}%\n")
        
        dominant = max(emotions.items(), key=lambda x: x[1])
        dominant_emoji = emotion_emoji.get(dominant[0], "❓")
        dominant_name = emotion_names.get(dominant[0], dominant[0].value)
        lines.append(f"\n  🌟 主导情绪: {dominant_emoji} {dominant_name} ({dominant[1]*100:.1f}%)\n")
        
        return "".join(lines)
    
    def _format_keywords(self, keywords: List[str]) -> str:
        if not keywords:
            return ""
        
        lines = ["\n🔑 关键词标签:\n"]
        lines.append("-" * 30 + "\n")
        
        tags = "  " + "  ".join(f"#{k}" for k in keywords[:10])
        lines.append(tags + "\n")
        
        if len(keywords) > 10:
            lines.append(f"  ... 还有 {len(keywords) - 10} 个关键词\n")
        
        return "".join(lines)


class NarrativeTemplate(BaseTemplate):
    def __init__(self, language: str = "zh"):
        self.language = language
        
        self.story_intros = [
            "在{}的这一天，",
            "回忆起{}那天，",
            "时间回到{}，",
            "{}是这样度过的：",
        ]
        
        self.photo_transitions = [
            "相机记录下了这些瞬间：",
            "镜头捕捉到了：",
            "照片里藏着这些回忆：",
        ]
        
        self.music_transitions = [
            "耳边响起的是：",
            "当时播放的音乐是：",
            "旋律在记忆中回响：",
        ]
        
        self.event_transitions = [
            "日程安排得满满当当：",
            "这一天发生了这些事：",
            "忙碌中度过了：",
        ]
        
        self.weather_descriptions = {
            WeatherCondition.SUNNY: "阳光明媚",
            WeatherCondition.CLOUDY: "多云转晴",
            WeatherCondition.RAINY: "细雨绵绵",
            WeatherCondition.SNOWY: "雪花纷飞",
            WeatherCondition.STORMY: "风雨交加",
            WeatherCondition.FOGGY: "雾气朦胧",
            WeatherCondition.WINDY: "清风徐来",
            WeatherCondition.UNKNOWN: "天气如常"
        }
        
        self.emotion_descriptions = {
            EmotionType.HAPPY: "心情愉悦",
            EmotionType.SAD: "略带伤感",
            EmotionType.ANGRY: "有些烦躁",
            EmotionType.FEARFUL: "忐忑不安",
            EmotionType.SURPRISED: "惊喜连连",
            EmotionType.DISGUSTED: "心生厌恶",
            EmotionType.NEUTRAL: "心如止水",
            EmotionType.EXCITED: "兴奋不已",
            EmotionType.CALM: "平静安详",
            EmotionType.NOSTALGIC: "怀旧之情"
        }
    
    def generate(self, summary: DailySummary) -> str:
        parts = []
        
        date_str = summary.date.strftime("%Y年%m月%d日")
        intro = random.choice(self.story_intros).format(date_str)
        parts.append(f"📖 {intro}\n\n")
        
        weather_desc = self._generate_weather_narrative(summary)
        if weather_desc:
            parts.append(f"{weather_desc}\n\n")
        
        if summary.photos:
            photo_narrative = self._generate_photo_narrative(summary.photos)
            parts.append(photo_narrative)
        
        if summary.music:
            music_narrative = self._generate_music_narrative(summary.music)
            parts.append(music_narrative)
        
        if summary.events:
            event_narrative = self._generate_event_narrative(summary.events)
            parts.append(event_narrative)
        
        if summary.emotions:
            emotion_narrative = self._generate_emotion_narrative(summary.emotions)
            parts.append(emotion_narrative)
        
        if summary.keywords:
            keyword_narrative = self._generate_keyword_narrative(summary.keywords)
            parts.append(keyword_narrative)
        
        return "".join(parts)
    
    def _generate_weather_narrative(self, summary: DailySummary) -> str:
        if not summary.weather and summary.temperature is None:
            return ""
        
        parts = []
        
        if summary.weather:
            weather_desc = self.weather_descriptions.get(
                summary.weather, 
                f"天气{summary.weather.value}"
            )
            parts.append(f"那一天{weather_desc}")
        
        if summary.temperature is not None:
            if summary.temperature > 30:
                temp_desc = "，炎热的夏季"
            elif summary.temperature > 20:
                temp_desc = "，温暖如春"
            elif summary.temperature > 10:
                temp_desc = "，凉爽宜人"
            elif summary.temperature > 0:
                temp_desc = "，微寒"
            else:
                temp_desc = "，寒冷刺骨"
            parts.append(temp_desc)
        
        if summary.temperature is not None:
            parts.append(f"（{summary.temperature:.1f}°C）")
        
        if parts:
            return "🌤️ " + "".join(parts) + "。"
        
        return ""
    
    def _generate_photo_narrative(self, photos: List[PhotoData]) -> str:
        if not photos:
            return ""
        
        lines = []
        lines.append(f"📷 {random.choice(self.photo_transitions)}\n")
        
        locations = set()
        cameras = set()
        
        for photo in photos[:3]:
            time_str = ""
            if photo.capture_time:
                time_str = photo.capture_time.strftime("%H:%M")
            
            location_str = ""
            if photo.location and photo.location.city:
                location_str = f"在{photo.location.city}"
                locations.add(photo.location.city)
            
            if photo.camera_model:
                cameras.add(photo.camera_model)
            
            if time_str or location_str:
                lines.append(f"  • {time_str} {location_str} 拍摄了《{photo.filename}》\n")
            else:
                lines.append(f"  • 《{photo.filename}》\n")
        
        if len(photos) > 3:
            lines.append(f"  ... 还有 {len(photos) - 3} 张珍贵的照片\n")
        
        if locations:
            lines.append(f"\n  📍 足迹遍布: {', '.join(locations)}\n")
        
        if cameras:
            lines.append(f"  📸 记录器材: {', '.join(cameras)}\n")
        
        lines.append("\n")
        return "".join(lines)
    
    def _generate_music_narrative(self, music: List[MusicRecord]) -> str:
        if not music:
            return ""
        
        lines = []
        lines.append(f"🎵 {random.choice(self.music_transitions)}\n")
        
        artists = set()
        platforms = set()
        
        for record in music[:3]:
            artist_str = f"由{record.artist}演唱" if record.artist else ""
            
            platform_str = ""
            if record.platform:
                platforms.add(record.platform)
            
            if record.artist:
                artists.add(record.artist)
            
            lines.append(f"  • 《{record.title}》{artist_str}\n")
        
        if len(music) > 3:
            lines.append(f"  ... 还有 {len(music) - 3} 首动听的旋律\n")
        
        if artists:
            lines.append(f"\n  🎤 钟爱歌手: {', '.join(list(artists)[:3])}\n")
        
        if platforms:
            lines.append(f"  🎧 聆听平台: {', '.join(platforms)}\n")
        
        lines.append("\n")
        return "".join(lines)
    
    def _generate_event_narrative(self, events: List[CalendarEvent]) -> str:
        if not events:
            return ""
        
        lines = []
        lines.append(f"📅 {random.choice(self.event_transitions)}\n")
        
        locations = set()
        attendees = set()
        
        for event in events[:3]:
            time_str = ""
            if event.start_time:
                time_str = event.start_time.strftime("%H:%M")
            if event.end_time:
                time_str += f" - {event.end_time.strftime('%H:%M')}"
            
            location_str = ""
            if event.location:
                location_str = f"@ {event.location}"
                locations.add(event.location)
            
            if event.attendees:
                for attendee in event.attendees[:2]:
                    attendees.add(attendee)
            
            if time_str:
                lines.append(f"  • [{time_str}] {event.title} {location_str}\n")
            else:
                lines.append(f"  • {event.title} {location_str}\n")
        
        if len(events) > 3:
            lines.append(f"  ... 还有 {len(events) - 3} 项安排\n")
        
        if attendees:
            lines.append(f"\n  👥 遇见的人: {', '.join(list(attendees)[:5])}\n")
        
        lines.append("\n")
        return "".join(lines)
    
    def _generate_emotion_narrative(self, emotions: Dict[EmotionType, float]) -> str:
        if not emotions:
            return ""
        
        sorted_emotions = sorted(emotions.items(), key=lambda x: x[1], reverse=True)
        
        dominant = sorted_emotions[0]
        dominant_desc = self.emotion_descriptions.get(
            dominant[0], 
            f"情绪{dominant[0].value}"
        )
        
        lines = []
        lines.append("💭 内心独白:\n")
        lines.append(f"  这一天{dominant_desc}，")
        
        if dominant[1] > 0.7:
            lines.append("情绪非常强烈。")
        elif dominant[1] > 0.4:
            lines.append("感受真切。")
        else:
            lines.append("心境平和。")
        
        if len(sorted_emotions) > 1 and sorted_emotions[1][1] > 0.2:
            secondary_desc = self.emotion_descriptions.get(
                sorted_emotions[1][0],
                f"也有{sorted_emotions[1][0].value}的情绪"
            )
            lines.append(f"\n  除此之外，{secondary_desc}。")
        
        lines.append("\n\n")
        return "".join(lines)
    
    def _generate_keyword_narrative(self, keywords: List[str]) -> str:
        if not keywords:
            return ""
        
        lines = []
        lines.append("🔑 这一天的关键词:\n")
        lines.append("  " + " • ".join(f"#{k}" for k in keywords[:8]))
        lines.append("\n\n")
        
        return "".join(lines)


class SummaryGenerator:
    def __init__(self, language: str = "zh", template_type: str = "detailed"):
        self.language = language
        self.template_type = template_type
        
        self.emotion_analyzer = EmotionAnalyzer(language=language)
        self.keyword_extractor = KeywordExtractor(language=language, top_n=10)
        
        self.templates = {
            "detailed": DetailedTemplate(language=language),
            "narrative": NarrativeTemplate(language=language),
        }
    
    def generate_summary(
        self,
        target_date: date,
        photos: List[PhotoData] = None,
        music: List[MusicRecord] = None,
        events: List[CalendarEvent] = None,
        weather: WeatherCondition = None,
        temperature: float = None
    ) -> DailySummary:
        photos = photos or []
        music = music or []
        events = events or []
        
        emotions = self._analyze_emotions(photos, music, events)
        keywords = self._extract_keywords(photos, music, events)
        
        summary = DailySummary(
            date=target_date,
            weather=weather,
            temperature=temperature,
            photos=photos,
            music=music,
            events=events,
            emotions=emotions,
            keywords=keywords
        )
        
        template = self.templates.get(self.template_type, self.templates["detailed"])
        summary.generated_text = template.generate(summary)
        
        return summary
    
    def _analyze_emotions(
        self,
        photos: List[PhotoData],
        music: List[MusicRecord],
        events: List[CalendarEvent]
    ) -> Dict[EmotionType, float]:
        texts_to_analyze = []
        
        for photo in photos:
            if photo.description:
                texts_to_analyze.append(photo.description)
            if photo.tags:
                texts_to_analyze.append(" ".join(photo.tags))
        
        for record in music:
            if record.mood_tags:
                texts_to_analyze.append(" ".join(record.mood_tags))
            if record.genre:
                texts_to_analyze.append(record.genre)
        
        for event in events:
            if event.title:
                texts_to_analyze.append(event.title)
            if event.description:
                texts_to_analyze.append(event.description)
        
        if not texts_to_analyze:
            return {EmotionType.NEUTRAL: 1.0}
        
        return self.emotion_analyzer.analyze_multiple_texts(texts_to_analyze)
    
    def _extract_keywords(
        self,
        photos: List[PhotoData],
        music: List[MusicRecord],
        events: List[CalendarEvent]
    ) -> List[str]:
        texts_to_analyze = []
        
        for photo in photos:
            if photo.description:
                texts_to_analyze.append(photo.description)
            if photo.filename:
                texts_to_analyze.append(photo.filename)
            if photo.tags:
                texts_to_analyze.append(" ".join(photo.tags))
            if photo.location and photo.location.city:
                texts_to_analyze.append(photo.location.city)
        
        for record in music:
            if record.title:
                texts_to_analyze.append(record.title)
            if record.artist:
                texts_to_analyze.append(record.artist)
            if record.album:
                texts_to_analyze.append(record.album)
            if record.genre:
                texts_to_analyze.append(record.genre)
        
        for event in events:
            if event.title:
                texts_to_analyze.append(event.title)
            if event.description:
                texts_to_analyze.append(event.description)
            if event.location:
                texts_to_analyze.append(event.location)
        
        if not texts_to_analyze:
            return []
        
        return self.keyword_extractor.extract_from_multiple_texts(texts_to_analyze)
    
    def set_template(self, template_type: str):
        if template_type in self.templates:
            self.template_type = template_type
    
    def add_custom_template(self, name: str, template: BaseTemplate):
        self.templates[name] = template
