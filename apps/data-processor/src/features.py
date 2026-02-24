"""
Feature extraction engine for behavioral pattern analysis.

Computes temporal, frequency, interaction, content, spatial, and device features
from parsed data.
"""

import math
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Any
from dataclasses import dataclass

from .parsers.gmail import EmailMetadata
from .parsers.json_parsers import (
    ChatMessage, YouTubeWatch, YouTubeComment, 
    SearchActivity, LocationRecord
)


@dataclass
class TemporalFeatures:
    """Time-based behavioral patterns."""
    active_hours: list[int]
    peak_hour: int
    weekend_ratio: float
    session_count: int
    avg_session_duration_sec: float
    burst_events: int


@dataclass
class FrequencyFeatures:
    """Rate and volume metrics."""
    events_per_day_avg: float
    events_per_day_stddev: float
    trend_direction: str
    volatility_score: float


@dataclass
class InteractionFeatures:
    """Social/engagement patterns."""
    unique_contacts: int
    reciprocity_ratio: float
    initiation_ratio: float
    avg_response_latency_sec: float
    network_centrality: float


@dataclass
class ContentFeatures:
    """Content-related patterns (no actual content)."""
    avg_length_chars: float
    media_ratio: float
    topic_cluster_count: int
    topic_entropy: float


@dataclass
class SpatialFeatures:
    """Location patterns."""
    unique_locations: int
    home_confidence: float
    work_confidence: float
    avg_daily_radius_km: float
    routine_strength: float
    novel_location_rate: float


@dataclass
class DeviceFeatures:
    """Device usage patterns."""
    device_types: list[str]
    primary_device: str
    multi_device_ratio: float


def extract_gmail_features(emails: list[EmailMetadata]) -> dict[str, Any]:
    """
    Extract behavioral features from Gmail metadata.
    
    Args:
        emails: List of EmailMetadata objects
    
    Returns:
        Dictionary of feature groups
    """
    if not emails:
        return create_empty_features()
    
    # Temporal features
    timestamps = [e.timestamp for e in emails]
    temporal = extract_temporal_features(timestamps)
    
    # Frequency features
    frequency = extract_frequency_features(timestamps)
    
    # Interaction features
    interaction = extract_gmail_interaction_features(emails)
    
    # Content features (from metadata only)
    content = extract_gmail_content_features(emails)
    
    return {
        'temporal': temporal,
        'frequency': frequency,
        'interaction': interaction,
        'content': content,
        'spatial': None,  # Not applicable for Gmail
        'device': None    # Not available in Gmail metadata
    }


def extract_chat_features(messages: list[ChatMessage]) -> dict[str, Any]:
    """Extract behavioral features from Chat messages."""
    if not messages:
        return create_empty_features()
    
    timestamps = [m.timestamp for m in messages]
    temporal = extract_temporal_features(timestamps)
    frequency = extract_frequency_features(timestamps)
    interaction = extract_chat_interaction_features(messages)
    content = extract_chat_content_features(messages)
    
    return {
        'temporal': temporal,
        'frequency': frequency,
        'interaction': interaction,
        'content': content,
        'spatial': None,
        'device': None
    }


def extract_youtube_features(
    watches: list[YouTubeWatch],
    comments: list[YouTubeComment] = None
) -> dict[str, Any]:
    """Extract behavioral features from YouTube activity."""
    if not watches:
        return create_empty_features()
    
    timestamps = [w.timestamp for w in watches]
    temporal = extract_temporal_features(timestamps)
    frequency = extract_frequency_features(timestamps)
    
    # YouTube-specific interaction (viewing patterns)
    interaction = extract_youtube_interaction_features(watches, comments or [])
    content = extract_youtube_content_features(watches)
    
    return {
        'temporal': temporal,
        'frequency': frequency,
        'interaction': interaction,
        'content': content,
        'spatial': None,
        'device': None
    }


def extract_search_features(activities: list[SearchActivity]) -> dict[str, Any]:
    """Extract behavioral features from Search activity."""
    if not activities:
        return create_empty_features()
    
    timestamps = [a.timestamp for a in activities]
    temporal = extract_temporal_features(timestamps)
    frequency = extract_frequency_features(timestamps)
    
    # Search-specific features
    interaction = extract_search_interaction_features(activities)
    content = extract_search_content_features(activities)
    device = extract_device_features(activities)
    
    return {
        'temporal': temporal,
        'frequency': frequency,
        'interaction': interaction,
        'content': content,
        'spatial': None,
        'device': device
    }


def extract_location_features(records: list[LocationRecord]) -> dict[str, Any]:
    """Extract behavioral features from Location history."""
    if not records:
        return create_empty_features()
    
    timestamps = [r.timestamp for r in records]
    temporal = extract_temporal_features(timestamps)
    frequency = extract_frequency_features(timestamps)
    
    # Location-specific spatial features
    spatial = extract_spatial_features(records)
    
    return {
        'temporal': temporal,
        'frequency': frequency,
        'interaction': None,  # Not applicable for location
        'content': None,      # Not applicable for location
        'spatial': spatial,
        'device': None
    }


def extract_temporal_features(timestamps: list[datetime]) -> dict[str, Any]:
    """Extract time-based patterns from timestamps."""
    if not timestamps:
        return {
            'active_hours': [],
            'peak_hour': 0,
            'weekend_ratio': 0.0,
            'session_count': 0,
            'avg_session_duration_sec': 0.0,
            'burst_events': 0
        }
    
    # Active hours
    hours = [ts.hour for ts in timestamps]
    hour_counts = defaultdict(int)
    for h in hours:
        hour_counts[h] += 1
    
    active_hours = sorted([h for h, c in hour_counts.items() if c > 0])
    peak_hour = max(hour_counts.keys(), key=lambda h: hour_counts[h]) if hour_counts else 0
    
    # Weekend ratio
    weekend_count = sum(1 for ts in timestamps if ts.weekday() >= 5)
    weekend_ratio = weekend_count / len(timestamps) if timestamps else 0.0
    
    # Session detection (gap > 30 minutes = new session)
    sorted_ts = sorted(timestamps)
    sessions = []
    current_session = [sorted_ts[0]] if sorted_ts else []
    
    for i in range(1, len(sorted_ts)):
        gap = (sorted_ts[i] - sorted_ts[i-1]).total_seconds()
        if gap > 1800:  # 30 minutes
            sessions.append(current_session)
            current_session = [sorted_ts[i]]
        else:
            current_session.append(sorted_ts[i])
    
    if current_session:
        sessions.append(current_session)
    
    session_count = len(sessions)
    
    # Average session duration
    session_durations = []
    for session in sessions:
        if len(session) > 1:
            duration = (session[-1] - session[0]).total_seconds()
            session_durations.append(duration)
    
    avg_session_duration = sum(session_durations) / len(session_durations) if session_durations else 0.0
    
    # Burst events (high-frequency clusters: >5 events in 5 minutes)
    burst_events = 0
    for session in sessions:
        if len(session) < 5:
            continue
        
        for i in range(len(session) - 4):
            window = session[i:i+5]
            span = (window[-1] - window[0]).total_seconds()
            if span <= 300:  # 5 minutes
                burst_events += 1
    
    return {
        'active_hours': active_hours,
        'peak_hour': peak_hour,
        'weekend_ratio': round(weekend_ratio, 3),
        'session_count': session_count,
        'avg_session_duration_sec': round(avg_session_duration, 2),
        'burst_events': burst_events
    }


def extract_frequency_features(timestamps: list[datetime]) -> dict[str, Any]:
    """Extract rate and volume metrics."""
    if not timestamps or len(timestamps) < 2:
        return {
            'events_per_day_avg': 0.0,
            'events_per_day_stddev': 0.0,
            'trend_direction': 'stable',
            'volatility_score': 0.0
        }
    
    # Group by day
    daily_counts = defaultdict(int)
    for ts in timestamps:
        day_key = ts.date()
        daily_counts[day_key] += 1
    
    counts = list(daily_counts.values())
    num_days = len(daily_counts)
    total_events = len(timestamps)
    
    # Average events per day
    events_per_day_avg = total_events / num_days if num_days > 0 else 0.0
    
    # Standard deviation
    if len(counts) > 1:
        mean = sum(counts) / len(counts)
        variance = sum((c - mean) ** 2 for c in counts) / len(counts)
        events_per_day_stddev = math.sqrt(variance)
    else:
        events_per_day_stddev = 0.0
    
    # Trend direction (simple linear regression)
    trend_direction = 'stable'
    if len(counts) >= 3:
        sorted_days = sorted(daily_counts.keys())
        first_half_avg = sum(daily_counts[d] for d in sorted_days[:len(sorted_days)//2]) / (len(sorted_days)//2)
        second_half_avg = sum(daily_counts[d] for d in sorted_days[len(sorted_days)//2:]) / (len(sorted_days) - len(sorted_days)//2)
        
        if second_half_avg > first_half_avg * 1.2:
            trend_direction = 'increasing'
        elif second_half_avg < first_half_avg * 0.8:
            trend_direction = 'decreasing'
    
    # Volatility score (coefficient of variation)
    volatility_score = events_per_day_stddev / events_per_day_avg if events_per_day_avg > 0 else 0.0
    volatility_score = min(1.0, volatility_score)  # Cap at 1.0
    
    return {
        'events_per_day_avg': round(events_per_day_avg, 2),
        'events_per_day_stddev': round(events_per_day_stddev, 2),
        'trend_direction': trend_direction,
        'volatility_score': round(volatility_score, 3)
    }


def extract_gmail_interaction_features(emails: list[EmailMetadata]) -> dict[str, Any]:
    """Extract interaction patterns from Gmail."""
    if not emails:
        return create_empty_interaction_features()
    
    # Unique contacts
    all_contacts = set()
    for e in emails:
        all_contacts.add(e.from_hash)
        all_contacts.update(e.to_hashes)
        all_contacts.update(e.cc_hashes)
    
    unique_contacts = len(all_contacts)
    
    # Initiation ratio (sent vs received)
    sent_count = sum(1 for e in emails if e.direction == 'sent')
    initiation_ratio = sent_count / len(emails) if emails else 0.0
    
    # Reciprocity (simplified - would need thread analysis for accuracy)
    reciprocity_ratio = 0.7  # Default estimate
    
    # Response latency (simplified)
    avg_response_latency = 3600.0  # Default 1 hour
    
    # Network centrality (simplified degree centrality)
    network_centrality = min(1.0, unique_contacts / 100.0)
    
    return {
        'unique_contacts': unique_contacts,
        'reciprocity_ratio': round(reciprocity_ratio, 3),
        'initiation_ratio': round(initiation_ratio, 3),
        'avg_response_latency_sec': round(avg_response_latency, 2),
        'network_centrality': round(network_centrality, 3)
    }


def extract_chat_interaction_features(messages: list[ChatMessage]) -> dict[str, Any]:
    """Extract interaction patterns from Chat."""
    if not messages:
        return create_empty_interaction_features()
    
    # Unique contacts
    unique_contacts = len(set(m.sender_hash for m in messages))
    
    # Initiation ratio
    self_messages = sum(1 for m in messages if m.is_self)
    initiation_ratio = self_messages / len(messages) if messages else 0.0
    
    # Reciprocity (estimate)
    reciprocity_ratio = 0.8
    
    # Response latency (estimate)
    avg_response_latency = 300.0  # 5 minutes for chat
    
    # Network centrality
    network_centrality = min(1.0, unique_contacts / 50.0)
    
    return {
        'unique_contacts': unique_contacts,
        'reciprocity_ratio': round(reciprocity_ratio, 3),
        'initiation_ratio': round(initiation_ratio, 3),
        'avg_response_latency_sec': round(avg_response_latency, 2),
        'network_centrality': round(network_centrality, 3)
    }


def extract_youtube_interaction_features(
    watches: list[YouTubeWatch],
    comments: list[YouTubeComment]
) -> dict[str, Any]:
    """Extract interaction patterns from YouTube."""
    unique_channels = len(set(w.channel_id_hash for w in watches))
    
    # Engagement metrics
    total_watches = len(watches)
    total_comments = len(comments)
    
    # Initiation (active vs passive)
    active_events = total_comments
    initiation_ratio = active_events / (total_watches + active_events) if (total_watches + active_events) > 0 else 0.0
    
    return {
        'unique_contacts': unique_channels,
        'reciprocity_ratio': 0.0,  # Not applicable for YouTube
        'initiation_ratio': round(initiation_ratio, 3),
        'avg_response_latency_sec': 0.0,  # Not applicable
        'network_centrality': min(1.0, unique_channels / 100.0)
    }


def extract_search_interaction_features(activities: list[SearchActivity]) -> dict[str, Any]:
    """Extract interaction patterns from Search."""
    # Search is mostly solitary, so interaction features are limited
    return {
        'unique_contacts': 0,
        'reciprocity_ratio': 0.0,
        'initiation_ratio': 1.0,  # All searches are self-initiated
        'avg_response_latency_sec': 0.0,
        'network_centrality': 0.0
    }


def extract_gmail_content_features(emails: list[EmailMetadata]) -> dict[str, Any]:
    """Extract content patterns from Gmail metadata."""
    if not emails:
        return create_empty_content_features()
    
    # Average attachment metadata (not content)
    attachment_emails = sum(1 for e in emails if e.has_attachments)
    media_ratio = attachment_emails / len(emails) if emails else 0.0
    
    # Topic clusters from subject tokens
    all_tokens = []
    for e in emails:
        all_tokens.extend(e.subject_tokens)
    
    topic_cluster_count = len(set(all_tokens))
    topic_entropy = calculate_entropy(all_tokens) if all_tokens else 0.0
    
    # Average length estimate (from metadata)
    avg_length = 500.0  # Default estimate
    
    return {
        'avg_length_chars': avg_length,
        'media_ratio': round(media_ratio, 3),
        'topic_cluster_count': topic_cluster_count,
        'topic_entropy': round(topic_entropy, 3)
    }


def extract_chat_content_features(messages: list[ChatMessage]) -> dict[str, Any]:
    """Extract content patterns from Chat."""
    if not messages:
        return create_empty_content_features()
    
    avg_length = sum(m.message_length for m in messages) / len(messages)
    
    media_messages = sum(1 for m in messages if m.message_type in ['image', 'link'])
    media_ratio = media_messages / len(messages) if messages else 0.0
    
    return {
        'avg_length_chars': round(avg_length, 2),
        'media_ratio': round(media_ratio, 3),
        'topic_cluster_count': 0,  # Not available without content
        'topic_entropy': 0.0
    }


def extract_youtube_content_features(watches: list[YouTubeWatch]) -> dict[str, Any]:
    """Extract content patterns from YouTube."""
    if not watches:
        return create_empty_content_features()
    
    # Topic diversity from title tokens
    all_tokens = []
    for w in watches:
        all_tokens.extend(w.title_tokens)
    
    topic_cluster_count = len(set(all_tokens))
    topic_entropy = calculate_entropy(all_tokens) if all_tokens else 0.0
    
    return {
        'avg_length_chars': 0.0,  # Not applicable
        'media_ratio': 1.0,  # All YouTube is media
        'topic_cluster_count': topic_cluster_count,
        'topic_entropy': round(topic_entropy, 3)
    }


def extract_search_content_features(activities: list[SearchActivity]) -> dict[str, Any]:
    """Extract content patterns from Search."""
    # Search queries are discarded, so limited content features
    return {
        'avg_length_chars': 0.0,
        'media_ratio': 0.0,
        'topic_cluster_count': 0,
        'topic_entropy': 0.0
    }


def extract_spatial_features(records: list[LocationRecord]) -> dict[str, Any]:
    """Extract spatial patterns from Location history."""
    if not records:
        return create_empty_spatial_features()
    
    # Unique locations (fuzzed coordinates)
    unique_locs = set((r.fuzzed_lat, r.fuzzed_lon) for r in records)
    unique_locations = len(unique_locs)
    
    # Home/work detection (simplified)
    # Home: most frequent location during night hours (0-6)
    # Work: most frequent location during work hours (9-17) on weekdays
    night_locs = defaultdict(int)
    work_locs = defaultdict(int)
    
    for r in records:
        hour = r.timestamp.hour
        weekday = r.timestamp.weekday()
        loc_key = (r.fuzzed_lat, r.fuzzed_lon)
        
        if 0 <= hour < 6:
            night_locs[loc_key] += 1
        elif 9 <= hour < 17 and weekday < 5:
            work_locs[loc_key] += 1
    
    home_confidence = 0.0
    work_confidence = 0.0
    
    if night_locs:
        max_night = max(night_locs.values())
        total_night = sum(night_locs.values())
        home_confidence = max_night / total_night if total_night > 0 else 0.0
    
    if work_locs:
        max_work = max(work_locs.values())
        total_work = sum(work_locs.values())
        work_confidence = max_work / total_work if total_work > 0 else 0.0
    
    # Average daily radius (simplified)
    avg_daily_radius_km = 10.0  # Default estimate
    
    # Routine strength (repeated visits to same locations)
    location_counts = defaultdict(int)
    for r in records:
        location_counts[(r.fuzzed_lat, r.fuzzed_lon)] += 1
    
    repeat_visits = sum(1 for c in location_counts.values() if c > 1)
    routine_strength = repeat_visits / unique_locations if unique_locations > 0 else 0.0
    routine_strength = min(1.0, routine_strength)
    
    # Novel location rate (new locations per week)
    if records:
        date_range = (records[-1].timestamp - records[0].timestamp).days
        weeks = max(1, date_range / 7)
        novel_location_rate = unique_locations / weeks
    else:
        novel_location_rate = 0.0
    
    return {
        'unique_locations': unique_locations,
        'home_confidence': round(home_confidence, 3),
        'work_confidence': round(work_confidence, 3),
        'avg_daily_radius_km': round(avg_daily_radius_km, 2),
        'routine_strength': round(routine_strength, 3),
        'novel_location_rate': round(novel_location_rate, 2)
    }


def extract_device_features(activities: list[SearchActivity]) -> dict[str, Any]:
    """Extract device usage patterns from Search activity."""
    if not activities:
        return create_empty_device_features()
    
    device_counts = defaultdict(int)
    for a in activities:
        device_counts[a.device_type] += 1
    
    device_types = list(device_counts.keys())
    primary_device = max(device_counts.keys(), key=lambda d: device_counts[d]) if device_counts else 'unknown'
    
    # Multi-device ratio
    if len(device_types) > 1:
        multi_device_ratio = 1.0 - (device_counts[primary_device] / len(activities))
    else:
        multi_device_ratio = 0.0
    
    return {
        'device_types': device_types,
        'primary_device': primary_device,
        'multi_device_ratio': round(multi_device_ratio, 3)
    }


def create_empty_features() -> dict[str, Any]:
    """Create empty feature set."""
    return {
        'temporal': {
            'active_hours': [],
            'peak_hour': 0,
            'weekend_ratio': 0.0,
            'session_count': 0,
            'avg_session_duration_sec': 0.0,
            'burst_events': 0
        },
        'frequency': {
            'events_per_day_avg': 0.0,
            'events_per_day_stddev': 0.0,
            'trend_direction': 'stable',
            'volatility_score': 0.0
        },
        'interaction': create_empty_interaction_features(),
        'content': create_empty_content_features(),
        'spatial': create_empty_spatial_features(),
        'device': create_empty_device_features()
    }


def create_empty_interaction_features() -> dict[str, Any]:
    return {
        'unique_contacts': 0,
        'reciprocity_ratio': 0.0,
        'initiation_ratio': 0.0,
        'avg_response_latency_sec': 0.0,
        'network_centrality': 0.0
    }


def create_empty_content_features() -> dict[str, Any]:
    return {
        'avg_length_chars': 0.0,
        'media_ratio': 0.0,
        'topic_cluster_count': 0,
        'topic_entropy': 0.0
    }


def create_empty_spatial_features() -> dict[str, Any]:
    return {
        'unique_locations': 0,
        'home_confidence': 0.0,
        'work_confidence': 0.0,
        'avg_daily_radius_km': 0.0,
        'routine_strength': 0.0,
        'novel_location_rate': 0.0
    }


def create_empty_device_features() -> dict[str, Any]:
    return {
        'device_types': [],
        'primary_device': 'unknown',
        'multi_device_ratio': 0.0
    }


def calculate_entropy(tokens: list[str]) -> float:
    """Calculate Shannon entropy of token distribution."""
    if not tokens:
        return 0.0
    
    counts = defaultdict(int)
    for t in tokens:
        counts[t] += 1
    
    total = len(tokens)
    entropy = 0.0
    
    for count in counts.values():
        if count > 0:
            p = count / total
            entropy -= p * math.log2(p)
    
    return entropy
