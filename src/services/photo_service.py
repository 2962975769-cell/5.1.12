from datetime import date, timedelta
from typing import List, Optional, Dict, Any, Set
from pathlib import Path

from src.services.base import BaseService, ServiceResult, IDataService
from src.utils import PhotoData, Location
from src.data_storage.database import MemoryArchiveDB
from src.data_capture.photo_extractor import PhotoExtractor
from src.core.exceptions import (
    DatabaseError, FileIOError, ImageReadError,
    ValidationError, DatabaseQueryError
)
from src.core.constants import MESSAGES


class PhotoService(BaseService, IDataService[PhotoData]):
    def __init__(self, db: MemoryArchiveDB, photo_dirs: List[Path] = None):
        super().__init__()
        self.db = db
        self._extractor = PhotoExtractor(photo_dirs or [])
        self._photo_dirs: List[Path] = photo_dirs or []
        self._processed_files: Set[str] = set()
    
    def add_photo_directory(self, directory: Path) -> ServiceResult[bool]:
        if not directory.exists():
            error = ValidationError(
                message=f"目录不存在: {directory}",
                field="directory",
                value=str(directory)
            )
            return ServiceResult.fail(error)
        
        if not directory.is_dir():
            error = ValidationError(
                message=f"路径不是目录: {directory}",
                field="directory",
                value=str(directory)
            )
            return ServiceResult.fail(error)
        
        self._photo_dirs.append(directory)
        self._extractor.add_photo_directory(directory)
        
        return ServiceResult.ok(True)
    
    def scan_photos(self, recursive: bool = True) -> ServiceResult[List[PhotoData]]:
        try:
            photos = self._extractor.extract_all_photos(recursive=recursive)
            return ServiceResult.ok(photos)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "扫描照片")
            )
    
    def scan_and_save(self, recursive: bool = True) -> ServiceResult[int]:
        scan_result = self.scan_photos(recursive=recursive)
        if not scan_result.success:
            return ServiceResult.fail(scan_result.error)
        
        photos = scan_result.unwrap()
        if not photos:
            return ServiceResult.ok(0)
        
        return self.save_all(photos)
    
    def get_by_id(self, item_id: str) -> ServiceResult[Optional[PhotoData]]:
        if not item_id or not item_id.strip():
            error = ValidationError(
                message="照片ID不能为空",
                field="photo_id",
                value=item_id
            )
            return ServiceResult.fail(error)
        
        try:
            photo = self.db.get_photo(item_id)
            return ServiceResult.ok(photo)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"SELECT * FROM photos WHERE id = '{item_id}'", inner_exception=e)
            )
    
    def get_by_date(self, target_date: date) -> ServiceResult[List[PhotoData]]:
        date_result = self._validate_date(target_date)
        if not date_result.success:
            return ServiceResult.fail(date_result.error)
        
        validated_date = date_result.unwrap()
        
        try:
            photos = self.db.get_photos_by_date(validated_date)
            return ServiceResult.ok(photos)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"获取日期 {validated_date} 的照片", inner_exception=e)
            )
    
    def get_by_date_range(self, start_date: date, end_date: date) -> ServiceResult[List[PhotoData]]:
        range_result = self._validate_date_range(start_date, end_date)
        if not range_result.success:
            return ServiceResult.fail(range_result.error)
        
        start, end = range_result.unwrap()
        
        try:
            all_photos: List[PhotoData] = []
            current = start
            while current <= end:
                photos = self.db.get_photos_by_date(current)
                all_photos.extend(photos)
                current += timedelta(days=1)
            
            return ServiceResult.ok(all_photos)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query=f"获取日期范围 {start} 到 {end} 的照片", inner_exception=e)
            )
    
    def get_all(self) -> ServiceResult[List[PhotoData]]:
        try:
            photos = self.db.get_all_photos()
            return ServiceResult.ok(photos)
        except Exception as e:
            return ServiceResult.fail(
                DatabaseQueryError(query="SELECT * FROM photos", inner_exception=e)
            )
    
    def save(self, item: PhotoData) -> ServiceResult[bool]:
        if not item:
            error = ValidationError(
                message="照片数据不能为空",
                field="photo",
                value=None
            )
            return ServiceResult.fail(error)
        
        try:
            success = self.db.save_photo(item)
            if success:
                return ServiceResult.ok(True)
            else:
                error = DatabaseError(
                    message="保存照片失败",
                    details={"photo_id": item.id, "filename": item.filename}
                )
                return ServiceResult.fail(error)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "保存照片")
            )
    
    def save_all(self, items: List[PhotoData]) -> ServiceResult[int]:
        if not items:
            return ServiceResult.ok(0)
        
        count = 0
        errors: List[str] = []
        
        for photo in items:
            result = self.save(photo)
            if result.success:
                count += 1
            else:
                errors.append(f"{photo.filename}: {result.user_message}")
        
        if errors and count == 0:
            error = DatabaseError(
                message=f"所有照片保存失败，共 {len(errors)} 个错误",
                details={"errors": errors[:5]}
            )
            return ServiceResult.fail(error)
        
        return ServiceResult.ok(count)
    
    def get_statistics(self) -> ServiceResult[Dict[str, Any]]:
        try:
            all_photos = self.db.get_all_photos()
            
            stats = {
                "total_count": len(all_photos),
                "cities": set(),
                "camera_models": set(),
                "date_range": None,
                "by_year": {},
                "by_month": {}
            }
            
            capture_dates = []
            
            for photo in all_photos:
                if photo.location and photo.location.city:
                    stats["cities"].add(photo.location.city)
                
                if photo.camera_model:
                    stats["camera_models"].add(photo.camera_model)
                
                if photo.capture_time:
                    capture_date = photo.capture_time.date()
                    capture_dates.append(capture_date)
                    
                    year = capture_date.year
                    month = capture_date.month
                    
                    stats["by_year"][year] = stats["by_year"].get(year, 0) + 1
                    stats["by_month"][(year, month)] = stats["by_month"].get((year, month), 0) + 1
            
            if capture_dates:
                stats["date_range"] = (min(capture_dates), max(capture_dates))
            
            stats["cities"] = list(stats["cities"])
            stats["camera_models"] = list(stats["camera_models"])
            
            return ServiceResult.ok(stats)
        except Exception as e:
            return ServiceResult.fail(
                self._error_handler._exception_to_archive_error(e, "获取照片统计")
            )
    
    def get_photo_location(self, photo: PhotoData) -> ServiceResult[Optional[Dict[str, Any]]]:
        if not photo.location:
            return ServiceResult.ok(None)
        
        location = photo.location
        result = {
            "latitude": location.latitude,
            "longitude": location.longitude,
            "address": location.address,
            "city": location.city,
            "country": location.country,
            "formatted": ""
        }
        
        parts = []
        if location.city:
            parts.append(location.city)
        if location.country:
            parts.append(location.country)
        if location.address:
            parts.append(location.address)
        
        result["formatted"] = ", ".join(parts) if parts else "未知位置"
        
        return ServiceResult.ok(result)
