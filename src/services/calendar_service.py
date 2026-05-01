from datetime import date, timedelta
from typing import List, Optional, Dict, Any

from src.services.base import BaseService, ServiceResult, IDataService
from src.utils import CalendarEvent
from src.data_storage.database import MemoryArchiveDB
from src.data_capture.calendar_extractor import CalendarExtractor
from src.core.exceptions import (
    DatabaseError, ValidationError, DatabaseQueryError
)
from src.core.constants import MESSAGES


class CalendarService(BaseService, IDataService[CalendarEvent]):
    def __init__(self, db: MemoryArchiveDB, config: Dict[str, Any] = None):
        super().__init__()
        self.db = db
        self._config = config or {}
        self._extractor = CalendarExtractor(self._config)
    
    def scan_events(self, start_date: date = None, end_date: date = None) -> ServiceResult[List[CalendarEvent]]:
        try:
            events = self._extractor.extract_all_events(start_date, end_date)
            return ServiceResult.ok(events)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "扫描日历事件")
            )
    
    def scan_and_save(self) -> ServiceResult[int]:
        scan_result = self.scan_events()
        if not scan_result.success:
            return ServiceResult.fail(scan_result.error)
        
        events = scan_result.unwrap()
        if not events:
            return ServiceResult.ok(0)
        
        return self.save_all(events)
    
    def get_by_id(self, item_id: str) -> ServiceResult[Optional[CalendarEvent]]:
        if not item_id or not item_id.strip():
            error = ValidationError(
                message="日历事件ID不能为空",
                field="event_id",
                value=item_id
            )
            return ServiceResult.fail(error)
        
        return ServiceResult.ok(None)
    
    def get_by_date(self, target_date: date) -> ServiceResult[List[CalendarEvent]]:
        date_result = self._validate_date(target_date)
        if not date_result.success:
            return ServiceResult.fail(date_result.error)
        
        validated_date = date_result.unwrap()
        
        try:
            events = self.db.get_events_by_date(validated_date)
            return ServiceResult.ok(events)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"获取日期 {validated_date} 的日历事件", inner_exception=e)
            )
    
    def get_by_date_range(self, start_date: date, end_date: date) -> ServiceResult[List[CalendarEvent]]:
        range_result = self._validate_date_range(start_date, end_date)
        if not range_result.success:
            return ServiceResult.fail(range_result.error)
        
        start, end = range_result.unwrap()
        
        try:
            events = self.db.get_events_by_date(start, end)
            return ServiceResult.ok(events)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"获取日期范围 {start} 到 {end} 的日历事件", inner_exception=e)
            )
    
    def get_all(self) -> ServiceResult[List[CalendarEvent]]:
        return ServiceResult.ok([])
    
    def save(self, item: CalendarEvent) -> ServiceResult[bool]:
        if not item:
            error = ValidationError(
                message="日历事件不能为空",
                field="event",
                value=None
            )
            return ServiceResult.fail(error)
        
        try:
            success = self.db.save_calendar_event(item)
            if success:
                return ServiceResult.ok(True)
            else:
                error = DatabaseError(
                    message="保存日历事件失败",
                    details={"event_id": item.id, "title": item.title}
                )
                return ServiceResult.fail(error)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "保存日历事件")
            )
    
    def save_all(self, items: List[CalendarEvent]) -> ServiceResult[int]:
        if not items:
            return ServiceResult.ok(0)
        
        count = 0
        
        for event in items:
            result = self.save(event)
            if result.success:
                count += 1
        
        return ServiceResult.ok(count)
    
    def get_upcoming_events(self, days: int = 7) -> ServiceResult[List[CalendarEvent]]:
        today = date.today()
        end_date = today + timedelta(days=days)
        
        return self.get_by_date_range(today, end_date)
    
    def get_statistics(self) -> ServiceResult[Dict[str, Any]]:
        try:
            stats = {
                "total_count": 0,
                "calendars": set(),
                "locations": set(),
                "attendees": set(),
                "by_year": {},
                "by_month": {}
            }
            
            return ServiceResult.ok(stats)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取日历统计")
            )
    
    def get_busy_dates(self, start_date: date, end_date: date) -> ServiceResult[List[date]]:
        range_result = self._validate_date_range(start_date, end_date)
        if not range_result.success:
            return ServiceResult.fail(range_result.error)
        
        start, end = range_result.unwrap()
        
        try:
            events = self.db.get_events_by_date(start, end)
            
            busy_dates = set()
            for event in events:
                if event.start_time:
                    busy_dates.add(event.start_time.date())
            
            return ServiceResult.ok(sorted(busy_dates))
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取繁忙日期")
            )
