import os
import json
import plistlib
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any
from abc import ABC, abstractmethod

from src.utils import MusicRecord, generate_id, parse_date


class BaseMusicExtractor(ABC):
    @abstractmethod
    def extract_records(self) -> List[MusicRecord]:
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        pass


class SpotifyExtractor(BaseMusicExtractor):
    def __init__(self, cache_path: Path = None):
        self.cache_path = cache_path or Path.home() / "AppData" / "Local" / "Spotify" / "Storage"
    
    def is_available(self) -> bool:
        return self.cache_path.exists() and self.cache_path.is_dir()
    
    def extract_records(self) -> List[MusicRecord]:
        records = []
        if not self.is_available():
            return records
        
        for cache_file in self.cache_path.glob("**/*"):
            if cache_file.is_file():
                try:
                    records.extend(self._parse_cache_file(cache_file))
                except Exception as e:
                    print(f"Error parsing Spotify cache file {cache_file}: {e}")
        
        return records
    
    def _parse_cache_file(self, file_path: Path) -> List[MusicRecord]:
        records = []
        
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
                
                if b'"track"' in content and b'"artist"' in content:
                    try:
                        json_str = self._extract_json_from_binary(content)
                        if json_str:
                            data = json.loads(json_str)
                            record = self._create_record_from_json(data)
                            if record:
                                records.append(record)
                    except json.JSONDecodeError:
                        pass
        except Exception:
            pass
        
        return records
    
    def _extract_json_from_binary(self, content: bytes) -> Optional[str]:
        try:
            decoded = content.decode('utf-8', errors='ignore')
            
            brace_count = 0
            start_idx = -1
            
            for i, char in enumerate(decoded):
                if char == '{':
                    if brace_count == 0:
                        start_idx = i
                    brace_count += 1
                elif char == '}':
                    brace_count -= 1
                    if brace_count == 0 and start_idx != -1:
                        return decoded[start_idx:i+1]
        except Exception:
            pass
        
        return None
    
    def _create_record_from_json(self, data: Dict) -> Optional[MusicRecord]:
        try:
            track_name = data.get('track') or data.get('name') or data.get('title')
            artist = data.get('artist') or data.get('artists', [{}])[0].get('name', '')
            
            if not track_name:
                return None
            
            record_id = generate_id(track_name, artist, datetime.now().isoformat())
            
            play_time = None
            if 'played_at' in data:
                play_time = parse_date(data['played_at'])
            elif 'timestamp' in data:
                try:
                    ts = data['timestamp']
                    if isinstance(ts, (int, float)):
                        play_time = datetime.fromtimestamp(ts)
                    else:
                        play_time = parse_date(str(ts))
                except:
                    pass
            
            return MusicRecord(
                id=record_id,
                title=str(track_name),
                artist=str(artist),
                album=data.get('album'),
                play_time=play_time,
                duration=data.get('duration_ms'),
                genre=data.get('genre'),
                platform="spotify"
            )
        except Exception:
            return None


class ITunesExtractor(BaseMusicExtractor):
    def __init__(self, library_path: Path = None):
        self.library_path = library_path or Path.home() / "Music" / "iTunes" / "iTunes Music Library.xml"
    
    def is_available(self) -> bool:
        return self.library_path.exists()
    
    def extract_records(self) -> List[MusicRecord]:
        records = []
        if not self.is_available():
            return records
        
        try:
            with open(self.library_path, 'rb') as f:
                try:
                    library = plistlib.load(f)
                except Exception:
                    library = self._parse_xml_manually()
            
            if library:
                records = self._extract_from_library(library)
        except Exception as e:
            print(f"Error parsing iTunes library: {e}")
        
        return records
    
    def _parse_xml_manually(self) -> Dict:
        try:
            tree = ET.parse(self.library_path)
            root = tree.getroot()
            
            library = {}
            
            def parse_dict(element) -> Dict:
                result = {}
                children = list(element)
                for i in range(0, len(children), 2):
                    if i + 1 < len(children):
                        key = children[i].text
                        value_elem = children[i + 1]
                        
                        if value_elem.tag == 'dict':
                            result[key] = parse_dict(value_elem)
                        elif value_elem.tag == 'array':
                            result[key] = [
                                parse_dict(item) if item.tag == 'dict' 
                                else (item.text if item.text is not None else '')
                                for item in value_elem
                            ]
                        elif value_elem.tag == 'true':
                            result[key] = True
                        elif value_elem.tag == 'false':
                            result[key] = False
                        elif value_elem.tag == 'integer':
                            try:
                                result[key] = int(value_elem.text)
                            except (TypeError, ValueError):
                                result[key] = value_elem.text
                        else:
                            result[key] = value_elem.text if value_elem.text is not None else ''
                return result
            
            for dict_elem in root.findall('.//dict'):
                parsed = parse_dict(dict_elem)
                if 'Tracks' in parsed:
                    library = parsed
                    break
            
            return library
        except Exception as e:
            print(f"Error parsing iTunes XML manually: {e}")
            return {}
    
    def _extract_from_library(self, library: Dict) -> List[MusicRecord]:
        records = []
        tracks = library.get('Tracks', {})
        
        for track_id, track_data in tracks.items():
            try:
                if not isinstance(track_data, dict):
                    continue
                
                name = track_data.get('Name', '')
                artist = track_data.get('Artist', '')
                
                if not name:
                    continue
                
                record_id = generate_id(name, artist, track_id)
                
                play_count = track_data.get('Play Count', 0)
                play_date = None
                
                if 'Play Date UTC' in track_data:
                    play_date_utc = track_data['Play Date UTC']
                    if isinstance(play_date_utc, datetime):
                        play_date = play_date_utc
                    else:
                        try:
                            itunes_epoch = datetime(2001, 1, 1)
                            play_date = itunes_epoch + timedelta(seconds=float(play_date_utc))
                        except:
                            pass
                
                elif 'Date Modified' in track_data:
                    date_modified = track_data['Date Modified']
                    if isinstance(date_modified, datetime):
                        play_date = date_modified
                
                records.append(MusicRecord(
                    id=record_id,
                    title=name,
                    artist=artist,
                    album=track_data.get('Album'),
                    play_time=play_date,
                    duration=track_data.get('Total Time'),
                    genre=track_data.get('Genre'),
                    platform="itunes"
                ))
            except Exception as e:
                print(f"Error processing track {track_id}: {e}")
                continue
        
        return records


class LastFMExtractor(BaseMusicExtractor):
    def __init__(self, api_key: str = None, username: str = None):
        self.api_key = api_key
        self.username = username
    
    def is_available(self) -> bool:
        return bool(self.api_key and self.username)
    
    def extract_records(self) -> List[MusicRecord]:
        records = []
        
        if not self.is_available():
            return records
        
        try:
            import requests
            
            url = "http://ws.audioscrobbler.com/2.0/"
            params = {
                'method': 'user.getrecenttracks',
                'user': self.username,
                'api_key': self.api_key,
                'format': 'json',
                'limit': 200,
            }
            
            response = requests.get(url, params=params)
            data = response.json()
            
            recent_tracks = data.get('recenttracks', {}).get('track', [])
            
            for track in recent_tracks:
                try:
                    name = track.get('name', '')
                    artist = track.get('artist', {}).get('#text', '') if isinstance(track.get('artist'), dict) else track.get('artist', '')
                    
                    if not name:
                        continue
                    
                    record_id = generate_id(name, artist, datetime.now().isoformat())
                    
                    play_time = None
                    date_info = track.get('date', {})
                    if isinstance(date_info, dict) and '#text' in date_info:
                        play_time = parse_date(date_info['#text'], ['%d %b %Y, %H:%M'])
                    
                    records.append(MusicRecord(
                        id=record_id,
                        title=name,
                        artist=artist,
                        album=track.get('album', {}).get('#text') if isinstance(track.get('album'), dict) else track.get('album'),
                        play_time=play_time,
                        platform="lastfm"
                    ))
                except Exception as e:
                    print(f"Error processing Last.fm track: {e}")
                    continue
                    
        except ImportError:
            print("requests library not installed. Last.fm extraction requires requests.")
        except Exception as e:
            print(f"Error fetching Last.fm data: {e}")
        
        return records


class MusicExtractor:
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.extractors: List[BaseMusicExtractor] = []
        self._init_extractors()
    
    def _init_extractors(self):
        spotify_config = self.config.get('spotify', {})
        if spotify_config.get('enabled', True):
            cache_path = spotify_config.get('cache_path')
            if cache_path:
                self.extractors.append(SpotifyExtractor(Path(cache_path)))
            else:
                self.extractors.append(SpotifyExtractor())
        
        itunes_config = self.config.get('itunes', {})
        if itunes_config.get('enabled', True):
            library_path = itunes_config.get('library_path')
            if library_path:
                self.extractors.append(ITunesExtractor(Path(library_path)))
            else:
                self.extractors.append(ITunesExtractor())
        
        lastfm_config = self.config.get('lastfm', {})
        if lastfm_config.get('enabled', False):
            api_key = lastfm_config.get('api_key', '')
            username = lastfm_config.get('username', '')
            if api_key and username:
                self.extractors.append(LastFMExtractor(api_key, username))
    
    def extract_all_records(self) -> List[MusicRecord]:
        all_records = []
        seen_ids = set()
        
        for extractor in self.extractors:
            if extractor.is_available():
                try:
                    records = extractor.extract_records()
                    for record in records:
                        if record.id not in seen_ids:
                            seen_ids.add(record.id)
                            all_records.append(record)
                except Exception as e:
                    print(f"Error with extractor {type(extractor).__name__}: {e}")
        
        return all_records
    
    def add_extractor(self, extractor: BaseMusicExtractor):
        self.extractors.append(extractor)
