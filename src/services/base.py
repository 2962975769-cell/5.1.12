from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List, TypeVar, Generic
from datetime import date, datetime
from dataclasses import dataclass
from enum import Enum

from src.core.exceptions import (
    MemoryArchiveBaseError, error_handler, safe_execute,
    ValidationError, DateFormatError, InvalidDateRangeError
)


T = TypeVar('T')


class ServiceResult(Generic[T]):
    def __init__(
        self,
        success: bool,
        data: Optional[T] = None,
        error: Optional[MemoryArchiveBaseError] = None,
        user_message: Optional[str] = None
    ):
        self.success = success
        self.data = data
        self.error = error
        self.user_message = user_message
    
    @classmethod
    def ok(cls, data: T) -> 'ServiceResult[T]':
        return cls(success=True, data=data)
    
    @classmethod
    def fail(
        cls,
        error: MemoryArchiveBaseError,
        user_message: Optional[str] = None
    ) -> 'ServiceResult[T]':
        return cls(
            success=False,
            error=error,
            user_message=user_message or error.get_user_friendly_message()
        )
    
    def unwrap(self) -> T:
        if not self.success or self.data is None:
            raise self.error or ValueError("Result contains no data")
        return self.data
    
    def unwrap_or(self, default: T) -> T:
        if self.success and self.data is not None:
            return self.data
        return default
    
    def on_success(self, func):
        if self.success:
            func(self.data)
        return self
    
    def on_failure(self, func):
        if not self.success:
            func(self.error, self.user_message)
        return self


class BaseService(ABC):
    def __init__(self):
        self._error_handler = error_handler
    
    def _validate_date(self, date_value, field_name: str = "date") -> ServiceResult[date]:
        if isinstance(date_value, date):
            return ServiceResult.ok(date_value)
        
        if isinstance(date_value, datetime):
            return ServiceResult.ok(date_value.date())
        
        if isinstance(date_value, str):
            try:
                parsed = date.fromisoformat(date_value)
                return ServiceResult.ok(parsed)
            except ValueError as e:
                error = DateFormatError(
                    date_str=date_value,
                    inner_exception=e
                )
                return ServiceResult.fail(error)
        
        error = ValidationError(
            message=f"无效的{field_name}类型: {type(date_value)}",
            field=field_name,
            value=date_value
        )
        return ServiceResult.fail(error)
    
    def _validate_date_range(
        self,
        start_date,
        end_date
    ) -> ServiceResult[tuple]:
        start_result = self._validate_date(start_date, "start_date")
        if not start_result.success:
            return ServiceResult.fail(start_result.error)
        
        end_result = self._validate_date(end_date, "end_date")
        if not end_result.success:
            return ServiceResult.fail(end_result.error)
        
        start = start_result.unwrap()
        end = end_result.unwrap()
        
        if start > end:
            error = InvalidDateRangeError(
                start_date=str(start),
                end_date=str(end)
            )
            return ServiceResult.fail(error)
        
        return ServiceResult.ok((start, end))
    
    def _safe_execute(self, func, *args, context: str = "操作", **kwargs):
        return safe_execute(func, *args, context=context, **kwargs)


class IDataService(Generic[T], ABC):
    @abstractmethod
    def get_by_id(self, item_id: str) -> ServiceResult[Optional[T]]:
        pass
    
    @abstractmethod
    def get_by_date(self, target_date: date) -> ServiceResult[List[T]]:
        pass
    
    @abstractmethod
    def get_all(self) -> ServiceResult[List[T]]:
        pass
    
    @abstractmethod
    def save(self, item: T) -> ServiceResult[bool]:
        pass
    
    @abstractmethod
    def save_all(self, items: List[T]) -> ServiceResult[int]:
        pass


class ITimelineService(ABC):
    @abstractmethod
    def get_date_range(self) -> ServiceResult[tuple]:
        pass
    
    @abstractmethod
    def get_timeline_data(
        self,
        start_date: date = None,
        end_date: date = None
    ) -> ServiceResult[Dict[str, Any]]:
        pass
    
    @abstractmethod
    def get_date_summary(self, target_date: date) -> ServiceResult[Dict[str, Any]]:
        pass


class ISummaryService(ABC):
    @abstractmethod
    def generate_summary(
        self,
        target_date: date,
        template_type: str = "detailed"
    ) -> ServiceResult[Any]:
        pass
    
    @abstractmethod
    def generate_date_range_summaries(
        self,
        start_date: date,
        end_date: date
    ) -> ServiceResult[List[Any]]:
        pass


class IDataCaptureService(ABC):
    @abstractmethod
    def scan(self) -> ServiceResult[Dict[str, int]]:
        pass
    
    @abstractmethod
    def scan_and_save(self) -> ServiceResult[Dict[str, int]]:
        pass
