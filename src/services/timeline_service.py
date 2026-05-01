from datetime import date, datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
import math

from src.services.base import BaseService, ServiceResult, ITimelineService
from src.utils import EmotionType, WeatherCondition, DailySummary
from src.data_storage.database import MemoryArchiveDB
from src.core.exceptions import DatabaseQueryError, ValidationError
from src.core.constants import (
    UI, get_emotion_color_map, get_weather_color_map
)


class TimelineService(BaseService, ITimelineService):
    def __init__(self, db: MemoryArchiveDB):
        super().__init__()
        self.db = db
        self._emotion_color_map = get_emotion_color_map()
        self._weather_color_map = get_weather_color_map()
    
    def get_date_range(self) -> ServiceResult[Tuple[date, date]]:
        try:
            min_date, max_date = self.db.get_date_range()
            
            if min_date == max_date and min_date == date.today():
                min_date = min_date - timedelta(days=365)
                max_date = max_date + timedelta(days=365)
            
            return ServiceResult.ok((min_date, max_date))
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取日期范围")
            )
    
    def get_timeline_data(
        self,
        start_date: date = None,
        end_date: date = None
    ) -> ServiceResult[Dict[str, Any]]:
        try:
            if start_date is None or end_date is None:
                range_result = self.get_date_range()
                if not range_result.success:
                    return ServiceResult.fail(range_result.error)
                
                db_min, db_max = range_result.unwrap()
                if start_date is None:
                    start_date = db_min
                if end_date is None:
                    end_date = db_max
            
            range_result = self._validate_date_range(start_date, end_date)
            if not range_result.success:
                return ServiceResult.fail(range_result.error)
            
            start, end = range_result.unwrap()
            
            timeline_data = self._calculate_spiral_timeline(start, end)
            
            return ServiceResult.ok(timeline_data)
            
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取时间轴数据")
            )
    
    def _calculate_spiral_timeline(
        self,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        total_days = (end_date - start_date).days
        if total_days < 1:
            total_days = 1
        
        num_points = min(total_days, 365)
        
        points = []
        min_year = start_date.year
        max_year = end_date.year
        
        for i in range(num_points):
            day_offset = int(total_days * i / num_points)
            current_date = start_date + timedelta(days=day_offset)
            
            angle = self._calculate_angle(current_date, start_date)
            radius = self._calculate_radius(current_date, start_date)
            
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            z = (current_date - start_date).days
            
            point_data = self._get_point_data(current_date)
            
            point = {
                "date": current_date,
                "date_str": current_date.isoformat(),
                "angle": angle,
                "radius": radius,
                "x": x,
                "y": y,
                "z": z,
                "color": point_data["color"],
                "size": point_data["size"],
                "has_data": point_data["has_data"],
                "summary": point_data["summary"]
            }
            points.append(point)
        
        labels = self._generate_timeline_labels(start_date, end_date, min_year, max_year)
        
        return {
            "points": points,
            "labels": labels,
            "start_date": start_date,
            "end_date": end_date,
            "total_days": total_days,
            "min_year": min_year,
            "max_year": max_year,
            "base_radius": UI.TIMELINE_SPIRAL_BASE_RADIUS,
            "radius_increment": UI.TIMELINE_SPIRAL_RADIUS_INCREMENT
        }
    
    def _calculate_angle(self, current_date: date, start_date: date) -> float:
        years_passed = current_date.year - start_date.year
        months_passed = (current_date.month - 1) + (current_date.day - 1) / 30
        
        angle = years_passed * 2 * math.pi
        angle += months_passed * (2 * math.pi / 12)
        
        return angle
    
    def _calculate_radius(self, current_date: date, start_date: date) -> float:
        years_passed = current_date.year - start_date.year
        return UI.TIMELINE_SPIRAL_BASE_RADIUS + years_passed * UI.TIMELINE_SPIRAL_RADIUS_INCREMENT
    
    def _get_point_data(self, current_date: date) -> Dict[str, Any]:
        summary = self.db.get_daily_summary(current_date)
        
        if summary:
            color = self._calculate_emotion_color(summary.emotions)
            has_data = bool(summary.photos or summary.music or summary.events)
            size = UI.TIMELINE_POINT_SIZE_MAX if has_data else UI.TIMELINE_POINT_SIZE_MIN
            
            return {
                "color": color,
                "size": size,
                "has_data": has_data,
                "summary": {
                    "weather": summary.weather.value if summary.weather else None,
                    "temperature": summary.temperature,
                    "photo_count": len(summary.photos) if summary.photos else 0,
                    "music_count": len(summary.music) if summary.music else 0,
                    "event_count": len(summary.events) if summary.events else 0,
                    "keywords": summary.keywords,
                    "dominant_emotion": self._get_dominant_emotion(summary.emotions)
                }
            }
        
        photos = self.db.get_photos_by_date(current_date)
        music = self.db.get_music_records_by_date(current_date)
        events = self.db.get_events_by_date(current_date)
        
        has_data = bool(photos or music or events)
        color = self._emotion_color_map.get("neutral", "#808080")
        size = UI.TIMELINE_POINT_SIZE_MAX if has_data else UI.TIMELINE_POINT_SIZE_MIN
        
        return {
            "color": color,
            "size": size,
            "has_data": has_data,
            "summary": {
                "weather": None,
                "temperature": None,
                "photo_count": len(photos),
                "music_count": len(music),
                "event_count": len(events),
                "keywords": [],
                "dominant_emotion": None
            }
        }
    
    def _calculate_emotion_color(self, emotions: Dict[EmotionType, float]) -> str:
        if not emotions:
            return self._emotion_color_map.get("neutral", "#808080")
        
        total_weight = sum(emotions.values())
        if total_weight == 0:
            return self._emotion_color_map.get("neutral", "#808080")
        
        r, g, b = 0, 0, 0
        
        for emotion, weight in emotions.items():
            emotion_value = emotion.value
            hex_color = self._emotion_color_map.get(
                emotion_value,
                self._emotion_color_map.get("neutral", "#808080")
            )
            hex_color = hex_color.lstrip('#')
            
            try:
                color_r = int(hex_color[0:2], 16)
                color_g = int(hex_color[2:4], 16)
                color_b = int(hex_color[4:6], 16)
                
                normalized_weight = weight / total_weight
                r += color_r * normalized_weight
                g += color_g * normalized_weight
                b += color_b * normalized_weight
            except (ValueError, IndexError):
                continue
        
        return f'#{int(r):02x}{int(g):02x}{int(b):02x}'
    
    def _get_dominant_emotion(self, emotions: Dict[EmotionType, float]) -> Optional[str]:
        if not emotions:
            return None
        
        dominant = max(emotions.items(), key=lambda x: x[1])
        return dominant[0].value
    
    def _generate_timeline_labels(
        self,
        start_date: date,
        end_date: date,
        min_year: int,
        max_year: int
    ) -> List[Dict[str, Any]]:
        labels = []
        
        for year in range(min_year, max_year + 1):
            for month in [1, 7]:
                try:
                    label_date = date(year, month, 1)
                    if start_date <= label_date <= end_date:
                        angle = self._calculate_angle(label_date, start_date)
                        radius = self._calculate_radius(label_date, start_date)
                        
                        label_radius = radius * 1.2
                        x = label_radius * math.cos(angle)
                        y = label_radius * math.sin(angle)
                        z = (label_date - start_date).days
                        
                        labels.append({
                            "date": label_date,
                            "text": label_date.strftime("%Y-%m"),
                            "x": x,
                            "y": y,
                            "z": z,
                            "angle": angle,
                            "radius": label_radius
                        })
                except ValueError:
                    continue
        
        return labels
    
    def get_date_summary(self, target_date: date) -> ServiceResult[Dict[str, Any]]:
        date_result = self._validate_date(target_date)
        if not date_result.success:
            return ServiceResult.fail(date_result.error)
        
        validated_date = date_result.unwrap()
        
        try:
            photos = self.db.get_photos_by_date(validated_date)
            music = self.db.get_music_records_by_date(validated_date)
            events = self.db.get_events_by_date(validated_date)
            summary = self.db.get_daily_summary(validated_date)
            
            from src.services.summary_service import SummaryService
            summary_service = SummaryService(self.db)
            
            display_result = summary_service.get_summary_display_data(
                summary or DailySummary(
                    date=validated_date,
                    photos=photos,
                    music=music,
                    events=events
                )
            )
            
            if not display_result.success:
                return ServiceResult.fail(display_result.error)
            
            display_data = display_result.unwrap()
            display_data["photos_raw"] = photos
            display_data["music_raw"] = music
            display_data["events_raw"] = events
            display_data["summary_raw"] = summary
            
            return ServiceResult.ok(display_data)
            
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, f"获取日期 {validated_date} 的摘要")
            )
    
    def get_marker_position(
        self,
        target_date: date,
        start_date: date,
        end_date: date
    ) -> ServiceResult[Dict[str, Any]]:
        range_result = self._validate_date_range(start_date, end_date)
        if not range_result.success:
            return ServiceResult.fail(range_result.error)
        
        start, end = range_result.unwrap()
        
        date_result = self._validate_date(target_date)
        if not date_result.success:
            return ServiceResult.fail(date_result.error)
        
        validated_date = date_result.unwrap()
        
        try:
            angle = self._calculate_angle(validated_date, start)
            radius = self._calculate_radius(validated_date, start)
            
            x = radius * math.cos(angle)
            y = radius * math.sin(angle)
            z = (validated_date - start).days
            
            point_data = self._get_point_data(validated_date)
            
            return ServiceResult.ok({
                "date": validated_date,
                "x": x,
                "y": y,
                "z": z,
                "angle": angle,
                "radius": radius,
                "color": point_data["color"],
                "marker_size": UI.TIMELINE_MARKER_SIZE,
                "has_data": point_data["has_data"]
            })
            
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取标记位置")
            )
    
    def find_closest_date(
        self,
        click_x: float,
        click_y: float,
        timeline_data: Dict[str, Any]
    ) -> ServiceResult[Optional[date]]:
        points = timeline_data.get("points", [])
        if not points:
            return ServiceResult.ok(None)
        
        try:
            min_dist = float('inf')
            closest_date = None
            threshold = 2.0
            
            for point in points:
                dist = math.sqrt(
                    (point["x"] - click_x) ** 2 +
                    (point["y"] - click_y) ** 2
                )
                
                if dist < min_dist:
                    min_dist = dist
                    closest_date = point["date"]
            
            if min_dist < threshold and closest_date:
                return ServiceResult.ok(closest_date)
            
            return ServiceResult.ok(None)
            
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "查找最近日期")
            )
    
    def get_statistics(self) -> ServiceResult[Dict[str, Any]]:
        try:
            range_result = self.get_date_range()
            if not range_result.success:
                return ServiceResult.fail(range_result.error)
            
            min_date, max_date = range_result.unwrap()
            
            stats = {
                "date_range": {
                    "start": min_date,
                    "end": max_date,
                    "start_str": min_date.isoformat(),
                    "end_str": max_date.isoformat(),
                    "total_days": (max_date - min_date).days + 1
                },
                "coverage": {
                    "with_data": 0,
                    "total": (max_date - min_date).days + 1
                }
            }
            
            return ServiceResult.ok(stats)
            
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取时间轴统计")
            )
