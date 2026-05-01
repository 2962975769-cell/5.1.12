import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Set
import fractions

try:
    from PIL import Image
    from PIL.ExifTags import TAGS, GPSTAGS
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

from src.utils import PhotoData, Location, generate_id


class PhotoExtractor:
    SUPPORTED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.heic', '.raw', '.nef', '.cr2', '.dng'}
    
    def __init__(self, photo_dirs: List[Path] = None):
        self.photo_dirs = photo_dirs or []
        self._processed_files: Set[str] = set()
    
    def scan_photos(self, recursive: bool = True) -> List[Path]:
        photo_files = []
        for photo_dir in self.photo_dirs:
            if not photo_dir.exists():
                continue
            
            if recursive:
                for root, dirs, files in os.walk(photo_dir):
                    for filename in files:
                        if Path(filename).suffix.lower() in self.SUPPORTED_EXTENSIONS:
                            photo_files.append(Path(root) / filename)
            else:
                for item in photo_dir.iterdir():
                    if item.suffix.lower() in self.SUPPORTED_EXTENSIONS:
                        photo_files.append(item)
        
        return photo_files
    
    def extract_exif_data(self, image_path: Path) -> Optional[PhotoData]:
        if not HAS_PIL:
            return self._extract_basic_info(image_path)
        
        try:
            with Image.open(image_path) as img:
                exif_data = img._getexif() if hasattr(img, '_getexif') else None
                
                if exif_data is None:
                    return self._extract_basic_info(image_path)
                
                decoded_exif = {}
                gps_data = {}
                
                for tag_id, value in exif_data.items():
                    tag_name = TAGS.get(tag_id, tag_id)
                    
                    if tag_name == 'GPSInfo':
                        for gps_tag_id, gps_value in value.items():
                            gps_tag_name = GPSTAGS.get(gps_tag_id, gps_tag_id)
                            gps_data[gps_tag_name] = gps_value
                    else:
                        decoded_exif[tag_name] = value
                
                photo_data = self._extract_basic_info(image_path)
                
                capture_time = self._parse_capture_time(decoded_exif)
                if capture_time:
                    photo_data.capture_time = capture_time
                
                location = self._parse_gps_data(gps_data)
                if location:
                    photo_data.location = location
                
                photo_data.camera_model = decoded_exif.get('Model')
                photo_data.exposure = self._format_exposure(decoded_exif.get('ExposureTime'))
                photo_data.aperture = self._format_aperture(decoded_exif.get('FNumber'))
                photo_data.iso = decoded_exif.get('ISOSpeedRatings')
                photo_data.focal_length = self._format_focal_length(decoded_exif.get('FocalLength'))
                photo_data.width, photo_data.height = img.size
                
                return photo_data
                
        except (IOError, OSError, AttributeError) as e:
            print(f"Error reading EXIF from {image_path}: {e}")
            return self._extract_basic_info(image_path)
    
    def _extract_basic_info(self, image_path: Path) -> PhotoData:
        stat = image_path.stat()
        mod_time = datetime.fromtimestamp(stat.st_mtime)
        create_time = self._get_creation_time(image_path, stat)
        
        filename = image_path.name
        capture_time = self._infer_date_from_filename(filename) or create_time or mod_time
        
        photo_id = generate_id(str(image_path), mod_time)
        
        width, height = None, None
        if HAS_PIL:
            try:
                with Image.open(image_path) as img:
                    width, height = img.size
            except:
                pass
        
        return PhotoData(
            id=photo_id,
            file_path=str(image_path),
            filename=filename,
            capture_time=capture_time,
            width=width,
            height=height,
        )
    
    def _get_creation_time(self, path: Path, stat: os.stat_result) -> Optional[datetime]:
        try:
            return datetime.fromtimestamp(stat.st_birthtime)
        except AttributeError:
            try:
                return datetime.fromtimestamp(os.path.getctime(path))
            except:
                return None
    
    def _infer_date_from_filename(self, filename: str) -> Optional[datetime]:
        patterns = [
            r'(\d{4})[-_.]?(\d{2})[-_.]?(\d{2})',
            r'(\d{4})(\d{2})(\d{2})',
            r'IMG_(\d{4})(\d{2})(\d{2})',
            r'DSC_(\d{4})(\d{2})(\d{2})',
            r'PXL_(\d{4})(\d{2})(\d{2})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, filename)
            if match:
                try:
                    year, month, day = int(match.group(1)), int(match.group(2)), int(match.group(3))
                    if 1970 <= year <= datetime.now().year and 1 <= month <= 12 and 1 <= day <= 31:
                        return datetime(year, month, day)
                except (ValueError, IndexError):
                    continue
        return None
    
    def _parse_capture_time(self, exif_data: dict) -> Optional[datetime]:
        datetime_tags = [
            'DateTimeOriginal',
            'DateTimeDigitized',
            'DateTime',
            'CreateDate',
            'ModifyDate',
        ]
        
        for tag in datetime_tags:
            if tag in exif_data:
                date_str = exif_data[tag]
                if isinstance(date_str, bytes):
                    date_str = date_str.decode('utf-8', errors='ignore')
                
                try:
                    return datetime.strptime(date_str, '%Y:%m:%d %H:%M:%S')
                except ValueError:
                    try:
                        return datetime.strptime(date_str[:19], '%Y:%m:%d %H:%M:%S')
                    except ValueError:
                        continue
        return None
    
    def _parse_gps_data(self, gps_data: dict) -> Optional[Location]:
        if not gps_data:
            return None
        
        try:
            lat = self._convert_gps_coords(
                gps_data.get('GPSLatitude'),
                gps_data.get('GPSLatitudeRef', 'N')
            )
            lon = self._convert_gps_coords(
                gps_data.get('GPSLongitude'),
                gps_data.get('GPSLongitudeRef', 'E')
            )
            
            if lat is not None and lon is not None:
                return Location(latitude=lat, longitude=lon)
        except Exception as e:
            print(f"Error parsing GPS data: {e}")
        
        return None
    
    def _convert_gps_coords(self, coords, ref: str) -> Optional[float]:
        if coords is None:
            return None
        
        try:
            if isinstance(coords, (tuple, list)):
                degrees = float(coords[0])
                minutes = float(coords[1])
                seconds = float(coords[2])
            elif isinstance(coords, fractions.Fraction):
                degrees = float(coords)
                minutes = 0.0
                seconds = 0.0
            else:
                return None
            
            decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
            
            if ref in ['S', 'W']:
                decimal = -decimal
            
            return decimal
        except (TypeError, ValueError):
            return None
    
    def _format_exposure(self, exposure) -> Optional[str]:
        if exposure is None:
            return None
        if isinstance(exposure, fractions.Fraction):
            if exposure.numerator == 1:
                return f"1/{exposure.denominator}s"
            return f"{float(exposure):.4f}s"
        return str(exposure)
    
    def _format_aperture(self, fnumber) -> Optional[str]:
        if fnumber is None:
            return None
        try:
            if isinstance(fnumber, fractions.Fraction):
                val = float(fnumber)
            else:
                val = float(fnumber)
            return f"f/{val:.1f}"
        except (TypeError, ValueError):
            return str(fnumber)
    
    def _format_focal_length(self, focal_length) -> Optional[str]:
        if focal_length is None:
            return None
        try:
            if isinstance(focal_length, fractions.Fraction):
                val = float(focal_length)
            else:
                val = float(focal_length)
            return f"{val:.0f}mm"
        except (TypeError, ValueError):
            return str(focal_length)
    
    def extract_all_photos(self, recursive: bool = True) -> List[PhotoData]:
        all_photos = []
        photo_files = self.scan_photos(recursive=recursive)
        
        for photo_path in photo_files:
            if str(photo_path) in self._processed_files:
                continue
            
            photo_data = self.extract_exif_data(photo_path)
            if photo_data:
                all_photos.append(photo_data)
                self._processed_files.add(str(photo_path))
        
        return all_photos
    
    def add_photo_directory(self, directory: Path):
        if directory.exists() and directory.is_dir():
            self.photo_dirs.append(directory)
