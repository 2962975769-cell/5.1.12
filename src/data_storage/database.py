import sqlite3
import json
from datetime import datetime, date
from pathlib import Path
from typing import List, Dict, Optional, Any, TypeVar, Type
from contextlib import contextmanager

from src.utils import (
    PhotoData, MusicRecord, CalendarEvent, DailySummary,
    Location, EmotionType, WeatherCondition, safe_dict_convert
)


T = TypeVar('T')


class MemoryArchiveDB:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    
    def _init_database(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS photos (
                    id TEXT PRIMARY KEY,
                    file_path TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    capture_time TEXT,
                    latitude REAL,
                    longitude REAL,
                    address TEXT,
                    city TEXT,
                    country TEXT,
                    camera_model TEXT,
                    exposure TEXT,
                    aperture TEXT,
                    iso INTEGER,
                    focal_length TEXT,
                    width INTEGER,
                    height INTEGER,
                    thumbnail_path TEXT,
                    tags TEXT,
                    description TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_photos_capture_time ON photos(capture_time)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_photos_file_path ON photos(file_path)
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS music_records (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    artist TEXT NOT NULL,
                    album TEXT,
                    play_time TEXT,
                    duration INTEGER,
                    genre TEXT,
                    cover_url TEXT,
                    platform TEXT,
                    mood_tags TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_music_play_time ON music_records(play_time)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_music_artist ON music_records(artist)
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS calendar_events (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    description TEXT,
                    location TEXT,
                    calendar_name TEXT,
                    attendees TEXT,
                    recurrence TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_calendar_start_time ON calendar_events(start_time)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_calendar_end_time ON calendar_events(end_time)
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS daily_summaries (
                    date TEXT PRIMARY KEY,
                    weather TEXT,
                    temperature REAL,
                    photo_ids TEXT,
                    music_ids TEXT,
                    event_ids TEXT,
                    emotions TEXT,
                    keywords TEXT,
                    generated_text TEXT,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_daily_date ON daily_summaries(date)
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS emotion_analyses (
                    id TEXT PRIMARY KEY,
                    source_type TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    analysis_date TEXT NOT NULL,
                    emotions TEXT NOT NULL,
                    dominant_emotion TEXT,
                    dominant_score REAL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_emotion_analysis_date ON emotion_analyses(analysis_date)
            ''')
            cursor.execute('''
                CREATE INDEX IF NOT EXISTS idx_emotion_source ON emotion_analyses(source_type, source_id)
            ''')
            
            conn.commit()
    
    def _datetime_to_str(self, dt: Optional[datetime]) -> Optional[str]:
        if dt is None:
            return None
        return dt.isoformat()
    
    def _str_to_datetime(self, s: Optional[str]) -> Optional[datetime]:
        if s is None:
            return None
        try:
            return datetime.fromisoformat(s)
        except ValueError:
            return None
    
    def _date_to_str(self, d: Optional[date]) -> Optional[str]:
        if d is None:
            return None
        return d.isoformat()
    
    def _str_to_date(self, s: Optional[str]) -> Optional[date]:
        if s is None:
            return None
        try:
            return date.fromisoformat(s)
        except ValueError:
            return None
    
    def _list_to_json(self, lst: Optional[List[Any]]) -> Optional[str]:
        if lst is None:
            return None
        try:
            return json.dumps(safe_dict_convert(lst), ensure_ascii=False)
        except Exception:
            return None
    
    def _json_to_list(self, s: Optional[str]) -> List[Any]:
        if s is None:
            return []
        try:
            return json.loads(s)
        except Exception:
            return []
    
    def _dict_to_json(self, d: Optional[Dict[Any, Any]]) -> Optional[str]:
        if d is None:
            return None
        try:
            return json.dumps(safe_dict_convert(d), ensure_ascii=False)
        except Exception:
            return None
    
    def _json_to_dict(self, s: Optional[str]) -> Dict[Any, Any]:
        if s is None:
            return {}
        try:
            return json.loads(s)
        except Exception:
            return {}
    
    def save_photo(self, photo: PhotoData) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO photos 
                    (id, file_path, filename, capture_time, 
                     latitude, longitude, address, city, country,
                     camera_model, exposure, aperture, iso, focal_length,
                     width, height, thumbnail_path, tags, description,
                     updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    photo.id,
                    photo.file_path,
                    photo.filename,
                    self._datetime_to_str(photo.capture_time),
                    photo.location.latitude if photo.location else None,
                    photo.location.longitude if photo.location else None,
                    photo.location.address if photo.location else None,
                    photo.location.city if photo.location else None,
                    photo.location.country if photo.location else None,
                    photo.camera_model,
                    photo.exposure,
                    photo.aperture,
                    photo.iso,
                    photo.focal_length,
                    photo.width,
                    photo.height,
                    photo.thumbnail_path,
                    self._list_to_json(photo.tags),
                    photo.description,
                    datetime.now().isoformat()
                ))
                
                return True
        except Exception as e:
            print(f"Error saving photo: {e}")
            return False
    
    def save_photos(self, photos: List[PhotoData]) -> int:
        count = 0
        for photo in photos:
            if self.save_photo(photo):
                count += 1
        return count
    
    def get_photo(self, photo_id: str) -> Optional[PhotoData]:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM photos WHERE id = ?', (photo_id,))
                row = cursor.fetchone()
                
                if row is None:
                    return None
                
                return self._row_to_photo(row)
        except Exception as e:
            print(f"Error getting photo: {e}")
            return None
    
    def get_photos_by_date(self, start_date: date, end_date: date = None) -> List[PhotoData]:
        if end_date is None:
            end_date = start_date
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                start_str = self._date_to_str(start_date) + " 00:00:00"
                end_str = self._date_to_str(end_date) + " 23:59:59"
                
                cursor.execute('''
                    SELECT * FROM photos 
                    WHERE capture_time BETWEEN ? AND ?
                    ORDER BY capture_time
                ''', (start_str, end_str))
                
                return [self._row_to_photo(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting photos by date: {e}")
            return []
    
    def get_all_photos(self) -> List[PhotoData]:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM photos ORDER BY capture_time')
                return [self._row_to_photo(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting all photos: {e}")
            return []
    
    def _row_to_photo(self, row: sqlite3.Row) -> PhotoData:
        location = None
        if row['latitude'] is not None or row['longitude'] is not None:
            location = Location(
                latitude=row['latitude'],
                longitude=row['longitude'],
                address=row['address'],
                city=row['city'],
                country=row['country']
            )
        
        return PhotoData(
            id=row['id'],
            file_path=row['file_path'],
            filename=row['filename'],
            capture_time=self._str_to_datetime(row['capture_time']),
            location=location,
            camera_model=row['camera_model'],
            exposure=row['exposure'],
            aperture=row['aperture'],
            iso=row['iso'],
            focal_length=row['focal_length'],
            width=row['width'],
            height=row['height'],
            thumbnail_path=row['thumbnail_path'],
            tags=self._json_to_list(row['tags']),
            description=row['description']
        )
    
    def save_music_record(self, record: MusicRecord) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO music_records 
                    (id, title, artist, album, play_time, duration, 
                     genre, cover_url, platform, mood_tags, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    record.id,
                    record.title,
                    record.artist,
                    record.album,
                    self._datetime_to_str(record.play_time),
                    record.duration,
                    record.genre,
                    record.cover_url,
                    record.platform,
                    self._list_to_json(record.mood_tags),
                    datetime.now().isoformat()
                ))
                
                return True
        except Exception as e:
            print(f"Error saving music record: {e}")
            return False
    
    def save_music_records(self, records: List[MusicRecord]) -> int:
        count = 0
        for record in records:
            if self.save_music_record(record):
                count += 1
        return count
    
    def get_music_records_by_date(self, start_date: date, end_date: date = None) -> List[MusicRecord]:
        if end_date is None:
            end_date = start_date
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                start_str = self._date_to_str(start_date) + " 00:00:00"
                end_str = self._date_to_str(end_date) + " 23:59:59"
                
                cursor.execute('''
                    SELECT * FROM music_records 
                    WHERE play_time BETWEEN ? AND ?
                    ORDER BY play_time
                ''', (start_str, end_str))
                
                return [self._row_to_music(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting music records by date: {e}")
            return []
    
    def _row_to_music(self, row: sqlite3.Row) -> MusicRecord:
        return MusicRecord(
            id=row['id'],
            title=row['title'],
            artist=row['artist'],
            album=row['album'],
            play_time=self._str_to_datetime(row['play_time']),
            duration=row['duration'],
            genre=row['genre'],
            cover_url=row['cover_url'],
            platform=row['platform'],
            mood_tags=self._json_to_list(row['mood_tags'])
        )
    
    def save_calendar_event(self, event: CalendarEvent) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO calendar_events 
                    (id, title, start_time, end_time, description, 
                     location, calendar_name, attendees, recurrence, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    event.id,
                    event.title,
                    self._datetime_to_str(event.start_time),
                    self._datetime_to_str(event.end_time),
                    event.description,
                    event.location,
                    event.calendar_name,
                    self._list_to_json(event.attendees),
                    event.recurrence,
                    datetime.now().isoformat()
                ))
                
                return True
        except Exception as e:
            print(f"Error saving calendar event: {e}")
            return False
    
    def save_calendar_events(self, events: List[CalendarEvent]) -> int:
        count = 0
        for event in events:
            if self.save_calendar_event(event):
                count += 1
        return count
    
    def get_events_by_date(self, start_date: date, end_date: date = None) -> List[CalendarEvent]:
        if end_date is None:
            end_date = start_date
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                start_str = self._date_to_str(start_date) + " 00:00:00"
                end_str = self._date_to_str(end_date) + " 23:59:59"
                
                cursor.execute('''
                    SELECT * FROM calendar_events 
                    WHERE start_time BETWEEN ? AND ?
                    ORDER BY start_time
                ''', (start_str, end_str))
                
                return [self._row_to_event(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting events by date: {e}")
            return []
    
    def _row_to_event(self, row: sqlite3.Row) -> CalendarEvent:
        return CalendarEvent(
            id=row['id'],
            title=row['title'],
            start_time=self._str_to_datetime(row['start_time']),
            end_time=self._str_to_datetime(row['end_time']),
            description=row['description'],
            location=row['location'],
            calendar_name=row['calendar_name'],
            attendees=self._json_to_list(row['attendees']),
            recurrence=row['recurrence']
        )
    
    def save_daily_summary(self, summary: DailySummary) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                photo_ids = [p.id for p in summary.photos] if summary.photos else []
                music_ids = [m.id for m in summary.music] if summary.music else []
                event_ids = [e.id for e in summary.events] if summary.events else []
                
                cursor.execute('''
                    INSERT OR REPLACE INTO daily_summaries 
                    (date, weather, temperature, photo_ids, music_ids, event_ids,
                     emotions, keywords, generated_text, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    self._date_to_str(summary.date),
                    summary.weather.value if summary.weather else None,
                    summary.temperature,
                    self._list_to_json(photo_ids),
                    self._list_to_json(music_ids),
                    self._list_to_json(event_ids),
                    self._dict_to_json(summary.emotions),
                    self._list_to_json(summary.keywords),
                    summary.generated_text,
                    datetime.now().isoformat()
                ))
                
                return True
        except Exception as e:
            print(f"Error saving daily summary: {e}")
            return False
    
    def get_daily_summary(self, d: date) -> Optional[DailySummary]:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM daily_summaries WHERE date = ?', (self._date_to_str(d),))
                row = cursor.fetchone()
                
                if row is None:
                    return None
                
                return self._row_to_daily_summary(row)
        except Exception as e:
            print(f"Error getting daily summary: {e}")
            return None
    
    def get_daily_summaries(self, start_date: date, end_date: date) -> List[DailySummary]:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM daily_summaries 
                    WHERE date BETWEEN ? AND ?
                    ORDER BY date
                ''', (self._date_to_str(start_date), self._date_to_str(end_date)))
                
                return [self._row_to_daily_summary(row) for row in cursor.fetchall()]
        except Exception as e:
            print(f"Error getting daily summaries: {e}")
            return []
    
    def _row_to_daily_summary(self, row: sqlite3.Row) -> DailySummary:
        weather = None
        if row['weather']:
            try:
                weather = WeatherCondition(row['weather'])
            except ValueError:
                pass
        
        emotions = {}
        emotions_dict = self._json_to_dict(row['emotions'])
        for key, value in emotions_dict.items():
            try:
                emotion = EmotionType(key)
                emotions[emotion] = float(value)
            except (ValueError, TypeError):
                pass
        
        return DailySummary(
            date=self._str_to_date(row['date']),
            weather=weather,
            temperature=row['temperature'],
            photos=[],
            music=[],
            events=[],
            emotions=emotions,
            keywords=self._json_to_list(row['keywords']),
            generated_text=row['generated_text']
        )
    
    def save_emotion_analysis(
        self,
        source_type: str,
        source_id: str,
        analysis_date: date,
        emotions: Dict[EmotionType, float],
        dominant_emotion: EmotionType = None,
        dominant_score: float = None
    ) -> bool:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                analysis_id = f"{source_type}_{source_id}_{self._date_to_str(analysis_date)}"
                
                cursor.execute('''
                    INSERT OR REPLACE INTO emotion_analyses 
                    (id, source_type, source_id, analysis_date, emotions, 
                     dominant_emotion, dominant_score)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    analysis_id,
                    source_type,
                    source_id,
                    self._date_to_str(analysis_date),
                    self._dict_to_json(emotions),
                    dominant_emotion.value if dominant_emotion else None,
                    dominant_score
                ))
                
                return True
        except Exception as e:
            print(f"Error saving emotion analysis: {e}")
            return False
    
    def get_date_range(self) -> tuple:
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT MIN(capture_time) as min_date, MAX(capture_time) as max_date 
                    FROM photos
                    WHERE capture_time IS NOT NULL
                ''')
                photo_row = cursor.fetchone()
                
                cursor.execute('''
                    SELECT MIN(play_time) as min_date, MAX(play_time) as max_date 
                    FROM music_records
                    WHERE play_time IS NOT NULL
                ''')
                music_row = cursor.fetchone()
                
                cursor.execute('''
                    SELECT MIN(start_time) as min_date, MAX(start_time) as max_date 
                    FROM calendar_events
                    WHERE start_time IS NOT NULL
                ''')
                event_row = cursor.fetchone()
                
                all_dates = []
                for row in [photo_row, music_row, event_row]:
                    if row and row['min_date']:
                        all_dates.append(self._str_to_datetime(row['min_date']))
                    if row and row['max_date']:
                        all_dates.append(self._str_to_datetime(row['max_date']))
                
                if not all_dates:
                    today = date.today()
                    return today, today
                
                min_date = min(d.date() for d in all_dates if d)
                max_date = max(d.date() for d in all_dates if d)
                
                return min_date, max_date
                
        except Exception as e:
            print(f"Error getting date range: {e}")
            today = date.today()
            return today, today
