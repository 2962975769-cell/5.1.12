from datetime import date, timedelta
from typing import List, Optional, Dict, Any
from pathlib import Path

from src.services.base import BaseService, ServiceResult, IDataService
from src.utils import MusicRecord
from src.data_storage.database import MemoryArchiveDB
from src.data_capture.music_extractor import MusicExtractor
from src.core.exceptions import (
    DatabaseError, ValidationError, DatabaseQueryError,
    MissingDependencyError
)
from src.core.constants import MESSAGES


class MusicService(BaseService, IDataService[MusicRecord]):
    def __init__(self, db: MemoryArchiveDB, config: Dict[str, Any] = None):
        super().__init__()
        self.db = db
        self._config = config or {}
        self._extractor = MusicExtractor(self._config)
    
    def scan_music(self) -> ServiceResult[List[MusicRecord]]:
        try:
            records = self._extractor.extract_all_records()
            return ServiceResult.ok(records)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "扫描音乐记录")
            )
    
    def scan_and_save(self) -> ServiceResult[int]:
        scan_result = self.scan_music()
        if not scan_result.success:
            return ServiceResult.fail(scan_result.error)
        
        records = scan_result.unwrap()
        if not records:
            return ServiceResult.ok(0)
        
        return self.save_all(records)
    
    def get_by_id(self, item_id: str) -> ServiceResult[Optional[MusicRecord]]:
        if not item_id or not item_id.strip():
            error = ValidationError(
                message="音乐记录ID不能为空",
                field="music_id",
                value=item_id
            )
            return ServiceResult.fail(error)
        
        return ServiceResult.ok(None)
    
    def get_by_date(self, target_date: date) -> ServiceResult[List[MusicRecord]]:
        date_result = self._validate_date(target_date)
        if not date_result.success:
            return ServiceResult.fail(date_result.error)
        
        validated_date = date_result.unwrap()
        
        try:
            records = self.db.get_music_records_by_date(validated_date)
            return ServiceResult.ok(records)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"获取日期 {validated_date} 的音乐记录", inner_exception=e)
            )
    
    def get_by_date_range(self, start_date: date, end_date: date) -> ServiceResult[List[MusicRecord]]:
        range_result = self._validate_date_range(start_date, end_date)
        if not range_result.success:
            return ServiceResult.fail(range_result.error)
        
        start, end = range_result.unwrap()
        
        try:
            all_records: List[MusicRecord] = []
            current = start
            while current <= end:
                records = self.db.get_music_records_by_date(current)
                all_records.extend(records)
                current += timedelta(days=1)
            
            return ServiceResult.ok(all_records)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"获取日期范围 {start} 到 {end} 的音乐记录", inner_exception=e)
            )
    
    def get_all(self) -> ServiceResult[List[MusicRecord]]:
        return ServiceResult.ok([])
    
    def save(self, item: MusicRecord) -> ServiceResult[bool]:
        if not item:
            error = ValidationError(
                message="音乐记录不能为空",
                field="music_record",
                value=None
            )
            return ServiceResult.fail(error)
        
        try:
            success = self.db.save_music_record(item)
            if success:
                return ServiceResult.ok(True)
            else:
                error = DatabaseError(
                    message="保存音乐记录失败",
                    details={"music_id": item.id, "title": item.title}
                )
                return ServiceResult.fail(error)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "保存音乐记录")
            )
    
    def save_all(self, items: List[MusicRecord]) -> ServiceResult[int]:
        if not items:
            return ServiceResult.ok(0)
        
        count = 0
        
        for record in items:
            result = self.save(record)
            if result.success:
                count += 1
        
        return ServiceResult.ok(count)
    
    def get_statistics(self) -> ServiceResult[Dict[str, Any]]:
        try:
            stats = {
                "total_count": 0,
                "unique_artists": set(),
                "platforms": set(),
                "by_year": {},
                "by_platform": {}
            }
            
            all_records = self._get_all_records_approx()
            stats["total_count"] = len(all_records)
            
            play_dates = []
            
            for record in all_records:
                if record.artist:
                    stats["unique_artists"].add(record.artist)
                
                if record.platform:
                    stats["platforms"].add(record.platform)
                    stats["by_platform"][record.platform] = stats["by_platform"].get(record.platform, 0) + 1
                
                if record.play_time:
                    play_date = record.play_time.date()
                    play_dates.append(play_date)
                    
                    year = play_date.year
                    stats["by_year"][year] = stats["by_year"].get(year, 0) + 1
            
            stats["unique_artists"] = list(stats["unique_artists"])
            stats["platforms"] = list(stats["platforms"])
            stats["unique_artist_count"] = len(stats["unique_artists"])
            
            if play_dates:
                stats["date_range"] = (min(play_dates), max(play_dates))
            else:
                stats["date_range"] = None
            
            return ServiceResult.ok(stats)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取音乐统计")
            )
    
    def _get_all_records_approx(self) -> List[MusicRecord]:
        return []
    
    def get_top_artists(self, limit: int = 10) -> ServiceResult[List[Dict[str, Any]]]:
        try:
            all_records = self._get_all_records_approx()
            
            artist_counts: Dict[str, int] = {}
            for record in all_records:
                if record.artist:
                    artist_counts[record.artist] = artist_counts.get(record.artist, 0) + 1
            
            sorted_artists = sorted(
                artist_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:limit]
            
            result = [
                {"artist": artist, "play_count": count}
                for artist, count in sorted_artists
            ]
            
            return ServiceResult.ok(result)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取热门歌手")
            )
