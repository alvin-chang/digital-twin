"""
JSON parsers for Chat, YouTube, Search, and Location data.

All parsers extract metadata only and discard sensitive content.
"""

import json
from datetime import datetime
from typing import Iterator, Optional, Any
from dataclasses import dataclass
from pathlib import Path

try:
    from .privacy import hash_identifier, fuzz_coordinates, redact_message_content, redact_search_query
except ImportError:
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from privacy import hash_identifier, fuzz_coordinates, redact_message_content, redact_search_query


@dataclass
class ChatMessage:
    """Metadata from a chat message (content discarded)."""
    message_id: str
    conversation_id: str
    timestamp: datetime
    message_type: str  # 'text', 'image', 'link', 'reaction'
    sender_hash: str
    is_self: bool
    message_length: int


@dataclass
class YouTubeWatch:
    """Metadata from a YouTube watch event (title discarded)."""
    video_id_hash: str
    timestamp: datetime
    video_duration_sec: Optional[int]
    channel_id_hash: str
    title_tokens: list[str]


@dataclass
class YouTubeComment:
    """Metadata from a YouTube comment (text discarded)."""
    comment_id_hash: str
    timestamp: datetime
    video_id_hash: str
    comment_length: int
    like_count: Optional[int]
    reply_count: Optional[int]


@dataclass
class SearchActivity:
    """Metadata from a search activity (query discarded)."""
    activity_id_hash: str
    timestamp: datetime
    category: str  # Inferred from URL
    search_type: str  # 'web', 'images', 'maps', 'shopping'
    device_type: str
    has_click_through: bool


@dataclass
class LocationRecord:
    """Metadata from a location record (coordinates fuzzed)."""
    record_id_hash: str
    timestamp: datetime
    fuzzed_lat: float
    fuzzed_lon: float
    accuracy_meters: float
    activity_type: Optional[str]
    place_id_hash: Optional[str]


def parse_chat_json(filepath: str) -> Iterator[ChatMessage]:
    """
    Parse Google Chat JSON export.
    
    Args:
        filepath: Path to Chat JSON file
    
    Yields:
        ChatMessage objects (content discarded)
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle different Chat export formats
    events = data.get('events', []) if isinstance(data, dict) else data
    
    for event in events:
        try:
            msg = extract_chat_message(event)
            if msg:
                yield msg
        except Exception as e:
            print(f"Error parsing chat message: {e}")
            continue


def extract_chat_message(event: dict) -> Optional[ChatMessage]:
    """Extract metadata from a chat event."""
    try:
        # Get message ID
        message_id = event.get('message_id', str(id(event)))
        message_id_hash = hash_identifier(message_id)
        
        # Get conversation ID
        conversation_id = event.get('conversation_id', 'unknown')
        conversation_id_hash = hash_identifier(conversation_id)
        
        # Get timestamp
        timestamp_str = event.get('timestamp', event.get('create_time', ''))
        timestamp = parse_timestamp(timestamp_str) or datetime.utcnow()
        
        # Determine message type
        message_type = event.get('type', 'text')
        if 'attachment' in event or 'image' in event:
            message_type = 'image'
        elif 'link' in event or 'url' in event:
            message_type = 'link'
        elif 'reaction' in event:
            message_type = 'reaction'
        
        # Get sender info (anonymized)
        sender = event.get('sender', event.get('user', {}))
        if isinstance(sender, dict):
            sender_id = sender.get('id', sender.get('name', 'unknown'))
            is_self = sender.get('is_self', False)
        else:
            sender_id = str(sender)
            is_self = False
        
        sender_hash = hash_identifier(str(sender_id))
        
        # Get message length (content is discarded)
        content = event.get('content', event.get('text', ''))
        redact_message_content(content)  # Explicitly discard
        message_length = len(content) if content else 0
        
        return ChatMessage(
            message_id=message_id_hash,
            conversation_id=conversation_id_hash,
            timestamp=timestamp,
            message_type=message_type,
            sender_hash=sender_hash,
            is_self=is_self,
            message_length=message_length
        )
    except Exception as e:
        print(f"Error extracting chat message: {e}")
        return None


def parse_youtube_watch_history(filepath: str) -> Iterator[YouTubeWatch]:
    """
    Parse YouTube watch history JSON.
    
    Args:
        filepath: Path to watch-history.json
    
    Yields:
        YouTubeWatch objects (titles discarded)
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    items = data if isinstance(data, list) else data.get('items', [])
    
    for item in items:
        try:
            watch = extract_youtube_watch(item)
            if watch:
                yield watch
        except Exception as e:
            print(f"Error parsing YouTube watch: {e}")
            continue


def extract_youtube_watch(item: dict) -> Optional[YouTubeWatch]:
    """Extract metadata from a YouTube watch event."""
    try:
        # Get video URL and extract ID
        url = item.get('titleUrl', item.get('url', ''))
        video_id = extract_video_id_from_url(url)
        video_id_hash = hash_identifier(video_id) if video_id else 'unknown'
        
        # Get timestamp
        timestamp_str = item.get('time', item.get('timestamp', ''))
        timestamp = parse_timestamp(timestamp_str) or datetime.utcnow()
        
        # Get duration (if available)
        duration_str = item.get('duration', '')
        video_duration_sec = parse_duration(duration_str)
        
        # Get channel info
        channel = item.get('channel', '')
        channel_id_hash = hash_identifier(channel) if channel else 'unknown'
        
        # Tokenize title (discard full text)
        title = item.get('title', '')
        title_tokens = title.lower().split()[:10] if title else []
        
        return YouTubeWatch(
            video_id_hash=video_id_hash,
            timestamp=timestamp,
            video_duration_sec=video_duration_sec,
            channel_id_hash=channel_id_hash,
            title_tokens=title_tokens
        )
    except Exception as e:
        print(f"Error extracting YouTube watch: {e}")
        return None


def parse_youtube_comments(filepath: str) -> Iterator[YouTubeComment]:
    """
    Parse YouTube comments history JSON.
    
    Args:
        filepath: Path to comments-history.json
    
    Yields:
        YouTubeComment objects (comment text discarded)
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    items = data if isinstance(data, list) else data.get('items', [])
    
    for item in items:
        try:
            comment = extract_youtube_comment(item)
            if comment:
                yield comment
        except Exception as e:
            print(f"Error parsing YouTube comment: {e}")
            continue


def extract_youtube_comment(item: dict) -> Optional[YouTubeComment]:
    """Extract metadata from a YouTube comment."""
    try:
        # Get comment ID
        comment_id = item.get('comment_id', str(id(item)))
        comment_id_hash = hash_identifier(comment_id)
        
        # Get timestamp
        timestamp_str = item.get('time', item.get('timestamp', ''))
        timestamp = parse_timestamp(timestamp_str) or datetime.utcnow()
        
        # Get video ID
        url = item.get('titleUrl', item.get('url', ''))
        video_id = extract_video_id_from_url(url)
        video_id_hash = hash_identifier(video_id) if video_id else 'unknown'
        
        # Get comment length (content discarded)
        content = item.get('content', item.get('comment', ''))
        redact_message_content(content)  # Explicitly discard
        comment_length = len(content) if content else 0
        
        # Get interaction counts
        like_count = item.get('like_count', item.get('likes'))
        reply_count = item.get('reply_count', item.get('replies'))
        
        return YouTubeComment(
            comment_id_hash=comment_id_hash,
            timestamp=timestamp,
            video_id_hash=video_id_hash,
            comment_length=comment_length,
            like_count=like_count,
            reply_count=reply_count
        )
    except Exception as e:
        print(f"Error extracting YouTube comment: {e}")
        return None


def parse_search_history(filepath: str) -> Iterator[SearchActivity]:
    """
    Parse Google Search history JSON (My Activity format).
    
    Args:
        filepath: Path to search activity JSON
    
    Yields:
        SearchActivity objects (queries discarded)
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    items = data if isinstance(data, list) else data.get('items', [])
    
    for item in items:
        try:
            activity = extract_search_activity(item)
            if activity:
                yield activity
        except Exception as e:
            print(f"Error parsing search activity: {e}")
            continue


def extract_search_activity(item: dict) -> Optional[SearchActivity]:
    """Extract metadata from a search activity."""
    try:
        # Get activity ID
        activity_id = item.get('id', str(id(item)))
        activity_id_hash = hash_identifier(activity_id)
        
        # Get timestamp
        timestamp_str = item.get('time', item.get('timestamp', ''))
        timestamp = parse_timestamp(timestamp_str) or datetime.utcnow()
        
        # Get URL and infer category/search type
        url = item.get('url', item.get('titleUrl', ''))
        category, search_type = infer_search_category(url)
        
        # Get device type from user agent if available
        user_agent = item.get('user_agent', '')
        device_type = infer_device_type(user_agent)
        
        # Check for click-through
        has_click_through = item.get('clicked', False) or bool(item.get('clicks'))
        
        # Discard query text
        query = item.get('query', item.get('title', ''))
        redact_search_query(query)  # Explicitly discard
        
        return SearchActivity(
            activity_id_hash=activity_id_hash,
            timestamp=timestamp,
            category=category,
            search_type=search_type,
            device_type=device_type,
            has_click_through=has_click_through
        )
    except Exception as e:
        print(f"Error extracting search activity: {e}")
        return None


def parse_location_history(filepath: str) -> Iterator[LocationRecord]:
    """
    Parse Google Location History JSON (Semantic History Export).
    
    Args:
        filepath: Path to location records JSON
    
    Yields:
        LocationRecord objects (coordinates fuzzed)
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle different Location History formats
    if isinstance(data, dict):
        locations = data.get('locations', data.get('timelineObjects', []))
    else:
        locations = data
    
    for loc in locations:
        try:
            record = extract_location_record(loc)
            if record:
                yield record
        except Exception as e:
            print(f"Error parsing location record: {e}")
            continue


def extract_location_record(loc: dict) -> Optional[LocationRecord]:
    """Extract metadata from a location record."""
    try:
        # Get record ID
        record_id = loc.get('locationId', loc.get('id', str(id(loc))))
        record_id_hash = hash_identifier(str(record_id))
        
        # Get timestamp
        timestamp_str = loc.get('timestamp', loc.get('timestampMs', ''))
        if isinstance(timestamp_str, (int, float)):
            # Milliseconds since epoch
            timestamp = datetime.utcfromtimestamp(timestamp_str / 1000)
        else:
            timestamp = parse_timestamp(timestamp_str) or datetime.utcnow()
        
        # Get coordinates and FUZZ them
        latitude = loc.get('latitudeE7', loc.get('lat', 0)) / 1e7 if 'latitudeE7' in loc else loc.get('lat', 0)
        longitude = loc.get('longitudeE7', loc.get('lng', 0)) / 1e7 if 'longitudeE7' in loc else loc.get('lng', 0)
        
        fuzzed_lat, fuzzed_lon = fuzz_coordinates(latitude, longitude, grid_size_m=100)
        
        # Get accuracy
        accuracy = loc.get('accuracy', loc.get('horizontalAccuracy', 0))
        
        # Get activity type
        activity = loc.get('activity', [])
        activity_type = None
        if activity and isinstance(activity, list) and len(activity) > 0:
            activity_type = activity[0].get('type', 'unknown')
        
        # Get place ID (hashed)
        place_id = loc.get('placeId')
        place_id_hash = hash_identifier(place_id) if place_id else None
        
        return LocationRecord(
            record_id_hash=record_id_hash,
            timestamp=timestamp,
            fuzzed_lat=fuzzed_lat,
            fuzzed_lon=fuzzed_lon,
            accuracy_meters=accuracy,
            activity_type=activity_type,
            place_id_hash=place_id_hash
        )
    except Exception as e:
        print(f"Error extracting location record: {e}")
        return None


# Helper functions

def parse_timestamp(timestamp_str: str) -> Optional[datetime]:
    """Parse various timestamp formats."""
    if not timestamp_str:
        return None
    
    # Handle numeric timestamps (milliseconds)
    if isinstance(timestamp_str, (int, float)):
        try:
            return datetime.utcfromtimestamp(timestamp_str / 1000)
        except:
            return None
    
    try:
        # ISO format
        if 'T' in timestamp_str:
            # Remove 'Z' and replace with +00:00 for parsing
            ts = timestamp_str.replace('Z', '+00:00')
            return datetime.fromisoformat(ts)
    except:
        pass
    
    try:
        # Common formats
        for fmt in [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%dT%H:%M:%SZ',
            '%b %d, %Y, %I:%M:%S %p',
            '%d/%m/%Y %H:%M:%S',
        ]:
            try:
                return datetime.strptime(timestamp_str, fmt)
            except ValueError:
                continue
    except:
        pass
    
    return None


def extract_video_id_from_url(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL."""
    if not url:
        return None
    
    # Handle various YouTube URL formats
    if 'youtu.be/' in url:
        return url.split('youtu.be/')[-1].split('?')[0].split('/')[0]
    elif 'v=' in url:
        return url.split('v=')[-1].split('&')[0]
    
    return None


def parse_duration(duration_str: str) -> Optional[int]:
    """Parse duration string to seconds."""
    if not duration_str:
        return None
    
    try:
        # Handle formats like "PT5M30S" or "5:30"
        if ':' in duration_str:
            parts = duration_str.split(':')
            if len(parts) == 2:
                return int(parts[0]) * 60 + int(parts[1])
            elif len(parts) == 3:
                return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    except:
        pass
    
    return None


def infer_search_category(url: str) -> tuple[str, str]:
    """Infer search category and type from URL."""
    if not url:
        return 'unknown', 'web'
    
    url_lower = url.lower()
    
    if 'tbm=isch' in url_lower or 'google.com/images' in url_lower:
        return 'images', 'images'
    elif 'tbm=vid' in url_lower or 'youtube.com' in url_lower:
        return 'video', 'video'
    elif 'tbm=shop' in url_lower or 'google.com/shopping' in url_lower:
        return 'shopping', 'shopping'
    elif 'maps.google' in url_lower or 'google.com/maps' in url_lower:
        return 'maps', 'maps'
    elif 'news.google' in url_lower:
        return 'news', 'news'
    else:
        return 'web', 'web'


def infer_device_type(user_agent: str) -> str:
    """Infer device type from user agent."""
    if not user_agent:
        return 'unknown'
    
    ua_lower = user_agent.lower()
    
    if 'mobile' in ua_lower or 'android' in ua_lower or 'iphone' in ua_lower:
        return 'mobile'
    elif 'tablet' in ua_lower or 'ipad' in ua_lower:
        return 'tablet'
    elif 'windows' in ua_lower or 'macintosh' in ua_lower or 'linux' in ua_lower:
        return 'desktop'
    else:
        return 'unknown'
