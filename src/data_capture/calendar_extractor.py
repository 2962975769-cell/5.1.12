import re
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import List, Dict, Optional, Any
from abc import ABC, abstractmethod

from src.utils import CalendarEvent, generate_id, parse_date


class BaseCalendarExtractor(ABC):
    @abstractmethod
    def extract_events(self, start_date: date = None, end_date: date = None) -> List[CalendarEvent]:
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        pass


class ICSExtractor(BaseCalendarExtractor):
    def __init__(self, ics_dir: Path = None):
        self.ics_dir = ics_dir or Path.home() / "calendars"
    
    def is_available(self) -> bool:
        return self.ics_dir.exists() and self.ics_dir.is_dir()
    
    def extract_events(self, start_date: date = None, end_date: date = None) -> List[CalendarEvent]:
        events = []
        if not self.is_available():
            return events
        
        for ics_file in self.ics_dir.glob("*.ics"):
            try:
                events.extend(self._parse_ics_file(ics_file, start_date, end_date))
            except Exception as e:
                print(f"Error parsing ICS file {ics_file}: {e}")
        
        return events
    
    def _parse_ics_file(self, file_path: Path, start_date: date = None, end_date: date = None) -> List[CalendarEvent]:
        events = []
        
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            calendar_name = self._extract_calendar_name(content)
            vevents = self._split_vevents(content)
            
            for vevent in vevents:
                event = self._parse_vevent(vevent, calendar_name)
                if event:
                    if self._event_in_range(event, start_date, end_date):
                        events.append(event)
                        
        except Exception as e:
            print(f"Error reading ICS file {file_path}: {e}")
        
        return events
    
    def _extract_calendar_name(self, content: str) -> Optional[str]:
        match = re.search(r'X-WR-CALNAME:(.*?)(?:\r?\n|$)', content, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None
    
    def _split_vevents(self, content: str) -> List[str]:
        vevents = []
        pattern = r'BEGIN:VEVENT(.*?)END:VEVENT'
        matches = re.findall(pattern, content, re.DOTALL)
        
        for match in matches:
            unfolded = self._unfold_lines(match)
            vevents.append(unfolded)
        
        return vevents
    
    def _unfold_lines(self, content: str) -> str:
        lines = content.split('\n')
        result = []
        current_line = ''
        
        for line in lines:
            line = line.rstrip('\r')
            if line.startswith((' ', '\t')) and current_line:
                current_line += line[1:]
            else:
                if current_line:
                    result.append(current_line)
                current_line = line
        
        if current_line:
            result.append(current_line)
        
        return '\n'.join(result)
    
    def _parse_vevent(self, vevent: str, calendar_name: Optional[str] = None) -> Optional[CalendarEvent]:
        try:
            data: Dict[str, Any] = {}
            lines = vevent.split('\n')
            
            for line in lines:
                if not line or ':' not in line:
                    continue
                
                if ';' in line.split(':')[0]:
                    key_part, value_part = line.split(':', 1)
                    key_parts = key_part.split(';')
                    key = key_parts[0].strip()
                    
                    params = {}
                    for param in key_parts[1:]:
                        if '=' in param:
                            p_key, p_value = param.split('=', 1)
                            params[p_key.strip()] = p_value.strip()
                    
                    data[key] = {'value': value_part.strip(), 'params': params}
                else:
                    key, value = line.split(':', 1)
                    data[key.strip()] = value.strip()
            
            uid = self._get_field(data, 'UID') or generate_id(datetime.now().isoformat())
            title = self._get_field(data, 'SUMMARY') or 'Untitled Event'
            
            dtstart = self._parse_datetime_field(data, 'DTSTART')
            dtend = self._parse_datetime_field(data, 'DTEND')
            
            if not dtstart:
                return None
            
            if not dtend:
                dtend = dtstart + timedelta(hours=1)
            
            description = self._get_field(data, 'DESCRIPTION')
            location = self._get_field(data, 'LOCATION')
            
            attendees = []
            attendee_values = data.get('ATTENDEE', [])
            if not isinstance(attendee_values, list):
                attendee_values = [attendee_values]
            
            for attendee in attendee_values:
                if isinstance(attendee, dict):
                    attendee_str = attendee.get('value', '')
                else:
                    attendee_str = str(attendee)
                
                cn_match = re.search(r'CN=([^;:]+)', attendee_str)
                if cn_match:
                    attendees.append(cn_match.group(1).strip())
                else:
                    mailto_match = re.search(r'mailto:([^;\s]+)', attendee_str, re.IGNORECASE)
                    if mailto_match:
                        attendees.append(mailto_match.group(1).strip())
            
            recurrence = self._get_field(data, 'RRULE')
            
            event_id = generate_id(uid, title, dtstart.isoformat() if dtstart else '')
            
            return CalendarEvent(
                id=event_id,
                title=title,
                start_time=dtstart,
                end_time=dtend,
                description=description,
                location=location,
                calendar_name=calendar_name,
                attendees=attendees,
                recurrence=recurrence
            )
            
        except Exception as e:
            print(f"Error parsing vevent: {e}")
            return None
    
    def _get_field(self, data: Dict, key: str) -> Optional[str]:
        value = data.get(key)
        if value is None:
            return None
        if isinstance(value, dict):
            return value.get('value')
        return str(value)
    
    def _parse_datetime_field(self, data: Dict, key: str) -> Optional[datetime]:
        field = data.get(key)
        if field is None:
            return None
        
        if isinstance(field, dict):
            value = field.get('value', '')
            params = field.get('params', {})
        else:
            value = str(field)
            params = {}
        
        if 'VALUE' in params and params['VALUE'] == 'DATE':
            try:
                dt = datetime.strptime(value, '%Y%m%d')
                return dt
            except ValueError:
                pass
        
        dt = parse_date(value, ['%Y%m%dT%H%M%S', '%Y%m%d'])
        if dt:
            return dt
        
        if 'TZID' in params:
            pass
        
        return None
    
    def _event_in_range(self, event: CalendarEvent, start_date: date = None, end_date: date = None) -> bool:
        if start_date is None and end_date is None:
            return True
        
        event_date = event.start_time.date() if event.start_time else date.today()
        
        if start_date and event_date < start_date:
            return False
        if end_date and event_date > end_date:
            return False
        
        return True


class GoogleCalendarExtractor(BaseCalendarExtractor):
    def __init__(self, credentials_path: Path = None):
        self.credentials_path = credentials_path
    
    def is_available(self) -> bool:
        if self.credentials_path is None:
            return False
        return self.credentials_path.exists()
    
    def extract_events(self, start_date: date = None, end_date: date = None) -> List[CalendarEvent]:
        events = []
        
        if not self.is_available():
            return events
        
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
            from googleapiclient.discovery import build
            
            SCOPES = ['https://www.googleapis.com/auth/calendar.readonly']
            
            creds = None
            token_path = self.credentials_path.parent / 'token.json'
            
            if token_path.exists():
                creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    flow = InstalledAppFlow.from_client_secrets_file(
                        str(self.credentials_path), SCOPES)
                    creds = flow.run_local_server(port=0)
                
                with open(token_path, 'w') as token:
                    token.write(creds.to_json())
            
            service = build('calendar', 'v3', credentials=creds)
            
            time_min = None
            time_max = None
            
            if start_date:
                time_min = datetime.combine(start_date, datetime.min.time()).isoformat() + 'Z'
            if end_date:
                time_max = datetime.combine(end_date, datetime.max.time()).isoformat() + 'Z'
            
            events_result = service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                maxResults=250,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            items = events_result.get('items', [])
            
            for item in items:
                try:
                    event_id = item.get('id', generate_id(datetime.now().isoformat()))
                    title = item.get('summary', 'Untitled Event')
                    
                    start = item.get('start', {})
                    end = item.get('end', {})
                    
                    start_time = self._parse_google_datetime(start)
                    end_time = self._parse_google_datetime(end)
                    
                    if not start_time:
                        continue
                    
                    if not end_time:
                        end_time = start_time + timedelta(hours=1)
                    
                    attendees = []
                    for attendee in item.get('attendees', []):
                        display_name = attendee.get('displayName')
                        email = attendee.get('email')
                        if display_name:
                            attendees.append(display_name)
                        elif email:
                            attendees.append(email)
                    
                    events.append(CalendarEvent(
                        id=generate_id(event_id, title, start_time.isoformat()),
                        title=title,
                        start_time=start_time,
                        end_time=end_time,
                        description=item.get('description'),
                        location=item.get('location'),
                        calendar_name='Google Calendar',
                        attendees=attendees,
                        recurrence=str(item.get('recurrence')) if item.get('recurrence') else None
                    ))
                except Exception as e:
                    print(f"Error processing Google Calendar event: {e}")
                    continue
                    
        except ImportError:
            print("Google Calendar API libraries not installed.")
        except Exception as e:
            print(f"Error fetching Google Calendar data: {e}")
        
        return events
    
    def _parse_google_datetime(self, dt_dict: Dict) -> Optional[datetime]:
        if 'dateTime' in dt_dict:
            return parse_date(dt_dict['dateTime'])
        elif 'date' in dt_dict:
            dt = parse_date(dt_dict['date'], ['%Y-%m-%d'])
            return dt
        return None


class CalendarExtractor:
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.extractors: List[BaseCalendarExtractor] = []
        self._init_extractors()
    
    def _init_extractors(self):
        ics_config = self.config.get('local_ics', {})
        if ics_config.get('enabled', True):
            ics_dir = ics_config.get('ics_dir')
            if ics_dir:
                self.extractors.append(ICSExtractor(Path(ics_dir)))
            else:
                self.extractors.append(ICSExtractor())
        
        google_config = self.config.get('google_calendar', {})
        if google_config.get('enabled', False):
            creds_path = google_config.get('credentials_path')
            if creds_path:
                self.extractors.append(GoogleCalendarExtractor(Path(creds_path)))
    
    def extract_all_events(self, start_date: date = None, end_date: date = None) -> List[CalendarEvent]:
        all_events = []
        seen_ids = set()
        
        for extractor in self.extractors:
            if extractor.is_available():
                try:
                    events = extractor.extract_events(start_date, end_date)
                    for event in events:
                        if event.id not in seen_ids:
                            seen_ids.add(event.id)
                            all_events.append(event)
                except Exception as e:
                    print(f"Error with extractor {type(extractor).__name__}: {e}")
        
        return all_events
    
    def add_extractor(self, extractor: BaseCalendarExtractor):
        self.extractors.append(extractor)
