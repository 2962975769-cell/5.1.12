from datetime import date, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path

from src.services.base import BaseService, ServiceResult, ISummaryService
from src.utils import (
    DailySummary, PhotoData, MusicRecord, CalendarEvent,
    WeatherCondition, EmotionType
)
from src.data_storage.database import MemoryArchiveDB
from src.summary_generator.summary_generator import SummaryGenerator
from src.core.exceptions import (
    DatabaseError, ValidationError, DatabaseQueryError,
    NLPAnalysisError, EmptyTextError
)
from src.core.constants import MESSAGES


class SummaryService(BaseService, ISummaryService):
    def __init__(
        self,
        db: MemoryArchiveDB,
        language: str = "zh",
        template_type: str = "detailed"
    ):
        super().__init__()
        self.db = db
        self._generator = SummaryGenerator(
            language=language,
            template_type=template_type
        )
        self._template_type = template_type
    
    def set_template(self, template_type: str):
        self._template_type = template_type
        self._generator.set_template(template_type)
    
    def generate_summary(
        self,
        target_date: date,
        template_type: str = None
    ) -> ServiceResult[DailySummary]:
        date_result = self._validate_date(target_date)
        if not date_result.success:
            return ServiceResult.fail(date_result.error)
        
        validated_date = date_result.unwrap()
        
        if template_type and template_type != self._template_type:
            self._generator.set_template(template_type)
        
        try:
            existing_summary = self.db.get_daily_summary(validated_date)
            if existing_summary:
                if not existing_summary.photos and not existing_summary.music and not existing_summary.events:
                    photos = self.db.get_photos_by_date(validated_date)
                    music = self.db.get_music_records_by_date(validated_date)
                    events = self.db.get_events_by_date(validated_date)
                    
                    existing_summary.photos = photos
                    existing_summary.music = music
                    existing_summary.events = events
                
                return ServiceResult.ok(existing_summary)
            
            photos = self.db.get_photos_by_date(validated_date)
            music = self.db.get_music_records_by_date(validated_date)
            events = self.db.get_events_by_date(validated_date)
            
            if not photos and not music and not events:
                summary = DailySummary(
                    date=validated_date,
                    photos=[],
                    music=[],
                    events=[],
                    generated_text=f"📅 {validated_date} 暂无记录"
                )
                return ServiceResult.ok(summary)
            
            summary = self._generator.generate_summary(
                target_date=validated_date,
                photos=photos,
                music=music,
                events=events
            )
            
            self.db.save_daily_summary(summary)
            
            return ServiceResult.ok(summary)
            
        except EmptyTextError as e:
            summary = DailySummary(
                date=validated_date,
                photos=[],
                music=[],
                events=[],
                generated_text=f"📅 {validated_date} 暂无可分析的内容"
            )
            return ServiceResult.ok(summary)
        except NLPAnalysisError as e:
            return ServiceResult.fail(e)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "生成摘要")
            )
    
    def generate_date_range_summaries(
        self,
        start_date: date,
        end_date: date
    ) -> ServiceResult[List[DailySummary]]:
        range_result = self._validate_date_range(start_date, end_date)
        if not range_result.success:
            return ServiceResult.fail(range_result.error)
        
        start, end = range_result.unwrap()
        
        summaries: List[DailySummary] = []
        errors: List[str] = []
        
        current = start
        while current <= end:
            result = self.generate_summary(current)
            if result.success and result.data:
                summaries.append(result.data)
            else:
                errors.append(f"{current}: {result.user_message}")
            
            current += timedelta(days=1)
        
        return ServiceResult.ok(summaries)
    
    def regenerate_summary(
        self,
        target_date: date,
        template_type: str = None
    ) -> ServiceResult[DailySummary]:
        if template_type:
            self.set_template(template_type)
        
        return self.generate_summary(target_date)
    
    def get_summary_display_data(
        self,
        summary: DailySummary
    ) -> ServiceResult[Dict[str, Any]]:
        if not summary:
            error = ValidationError(
                message="摘要数据为空",
                field="summary",
                value=None
            )
            return ServiceResult.fail(error)
        
        try:
            display_data = {
                "date": summary.date,
                "date_str": summary.date.strftime("%Y年%m月%d日"),
                "weather": self._format_weather(summary),
                "photos": self._format_photos_for_display(summary.photos),
                "music": self._format_music_for_display(summary.music),
                "events": self._format_events_for_display(summary.events),
                "emotions": self._format_emotions_for_display(summary.emotions),
                "keywords": summary.keywords,
                "generated_text": summary.generated_text,
                "has_data": bool(summary.photos or summary.music or summary.events)
            }
            
            return ServiceResult.ok(display_data)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "格式化摘要显示数据")
            )
    
    def _format_weather(self, summary: DailySummary) -> Dict[str, Any]:
        from src.core.constants import get_weather_emoji_map, WeatherEmojis
        
        emoji_map = get_weather_emoji_map()
        
        if not summary.weather and summary.temperature is None:
            return {
                "available": False,
                "display_text": "未知",
                "emoji": WeatherEmojis.UNKNOWN
            }
        
        weather_str = summary.weather.value if summary.weather else ""
        temp_str = f"{summary.temperature:.1f}°C" if summary.temperature is not None else ""
        
        parts = []
        if weather_str:
            parts.append(weather_str)
        if temp_str:
            parts.append(temp_str)
        
        emoji = emoji_map.get(summary.weather.value if summary.weather else "unknown", WeatherEmojis.UNKNOWN)
        
        return {
            "available": True,
            "condition": weather_str,
            "temperature": summary.temperature,
            "display_text": " | ".join(parts) if parts else "未知",
            "emoji": emoji
        }
    
    def _format_photos_for_display(self, photos: List[PhotoData]) -> List[Dict[str, Any]]:
        from src.core.constants import UI
        
        formatted = []
        for photo in photos[:UI.PHOTO_DISPLAY_LIMIT]:
            item = {
                "id": photo.id,
                "filename": photo.filename,
                "file_path": photo.file_path,
                "capture_time": photo.capture_time,
                "capture_time_str": photo.capture_time.strftime("%H:%M") if photo.capture_time else "",
                "location": self._format_photo_location(photo),
                "camera": photo.camera_model,
                "tags": photo.tags or [],
                "has_location": photo.location is not None and (photo.location.city or photo.location.address)
            }
            formatted.append(item)
        
        return formatted
    
    def _format_photo_location(self, photo: PhotoData) -> str:
        if not photo.location:
            return ""
        
        parts = []
        if photo.location.city:
            parts.append(photo.location.city)
        if photo.location.country:
            parts.append(photo.location.country)
        if photo.location.address:
            parts.append(photo.location.address)
        
        return ", ".join(parts) if parts else ""
    
    def _format_music_for_display(self, music: List[MusicRecord]) -> List[Dict[str, Any]]:
        from src.core.constants import UI
        
        formatted = []
        for record in music[:UI.MUSIC_DISPLAY_LIMIT]:
            item = {
                "id": record.id,
                "title": record.title,
                "artist": record.artist,
                "album": record.album or "",
                "play_time": record.play_time,
                "play_time_str": record.play_time.strftime("%H:%M") if record.play_time else "",
                "platform": record.platform or "unknown",
                "genre": record.genre or "",
                "display_text": f"{record.title} - {record.artist}"
            }
            formatted.append(item)
        
        return formatted
    
    def _format_events_for_display(self, events: List[CalendarEvent]) -> List[Dict[str, Any]]:
        from src.core.constants import UI
        
        formatted = []
        for event in events[:UI.EVENT_DISPLAY_LIMIT]:
            time_str = ""
            if event.start_time:
                time_str = event.start_time.strftime("%H:%M")
            if event.end_time:
                time_str += f" - {event.end_time.strftime('%H:%M')}"
            
            item = {
                "id": event.id,
                "title": event.title,
                "start_time": event.start_time,
                "end_time": event.end_time,
                "time_str": time_str,
                "location": event.location or "",
                "description": event.description or "",
                "attendees": event.attendees or [],
                "calendar_name": event.calendar_name or "",
                "has_location": bool(event.location),
                "has_attendees": bool(event.attendees)
            }
            formatted.append(item)
        
        return formatted
    
    def _format_emotions_for_display(self, emotions: Dict[EmotionType, float]) -> Dict[str, Any]:
        from src.core.constants import (
            get_emotion_emoji_map, get_emotion_name_cn_map, get_emotion_color_map,
            UI
        )
        
        if not emotions:
            return {
                "available": False,
                "dominant": None,
                "list": []
            }
        
        emoji_map = get_emotion_emoji_map()
        name_map = get_emotion_name_cn_map()
        color_map = get_emotion_color_map()
        
        sorted_emotions = sorted(
            emotions.items(),
            key=lambda x: x[1],
            reverse=True
        )
        
        emotion_list = []
        for emotion, score in sorted_emotions:
            if score > UI.EMOTION_DISPLAY_THRESHOLD:
                emotion_value = emotion.value
                emotion_list.append({
                    "type": emotion_value,
                    "score": score,
                    "score_percent": f"{score * 100:.1f}%",
                    "name": name_map.get(emotion_value, emotion_value),
                    "emoji": emoji_map.get(emotion_value, "❓"),
                    "color": color_map.get(emotion_value, "#808080")
                })
        
        dominant = None
        if emotion_list:
            dominant = emotion_list[0]
        
        return {
            "available": True,
            "dominant": dominant,
            "list": emotion_list,
            "count": len(emotion_list)
        }
    
    def get_data_capture_service(
        self,
        photo_dirs: List[Path] = None,
        music_config: Dict[str, Any] = None,
        calendar_config: Dict[str, Any] = None
    ) -> 'DataCaptureService':
        return DataCaptureService(
            self.db,
            photo_dirs=photo_dirs,
            music_config=music_config,
            calendar_config=calendar_config
        )


class DataCaptureService(BaseService):
    def __init__(
        self,
        db: MemoryArchiveDB,
        photo_dirs: List[Path] = None,
        music_config: Dict[str, Any] = None,
        calendar_config: Dict[str, Any] = None
    ):
        super().__init__()
        self.db = db
        
        from src.services.photo_service import PhotoService
        from src.services.music_service import MusicService
        from src.services.calendar_service import CalendarService
        
        self._photo_service = PhotoService(db, photo_dirs)
        self._music_service = MusicService(db, music_config)
        self._calendar_service = CalendarService(db, calendar_config)
    
    def scan_all(self) -> ServiceResult[Dict[str, int]]:
        results = {
            "photos": 0,
            "music": 0,
            "events": 0
        }
        
        photo_result = self._photo_service.scan_and_save()
        if photo_result.success:
            results["photos"] = photo_result.unwrap()
        
        music_result = self._music_service.scan_and_save()
        if music_result.success:
            results["music"] = music_result.unwrap()
        
        calendar_result = self._calendar_service.scan_and_save()
        if calendar_result.success:
            results["events"] = calendar_result.unwrap()
        
        return ServiceResult.ok(results)
    
    def scan_photos_only(self) -> ServiceResult[int]:
        return self._photo_service.scan_and_save()
    
    def scan_music_only(self) -> ServiceResult[int]:
        return self._music_service.scan_and_save()
    
    def scan_calendar_only(self) -> ServiceResult[int]:
        return self._calendar_service.scan_and_save()
    
    def add_photo_directory(self, directory: Path) -> ServiceResult[bool]:
        return self._photo_service.add_photo_directory(directory)
