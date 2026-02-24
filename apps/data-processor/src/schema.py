"""
JSON Schema for behavioral signatures.
"""

BEHAVIORAL_SIGNATURE_SCHEMA = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "$id": "behavioral-signature-v1",
    "title": "Behavioral Signature",
    "description": "Privacy-preserving behavioral pattern extracted from Google Takeout data",
    "type": "object",
    "required": ["signature_id", "source_type", "timestamp_range", "features"],
    "properties": {
        "signature_id": {
            "type": "string",
            "format": "uuid",
            "description": "Unique identifier for this signature"
        },
        "source_type": {
            "type": "string",
            "enum": ["gmail", "chat", "youtube_watch", "youtube_comment", "search", "location"],
            "description": "Origin data source"
        },
        "timestamp_range": {
            "type": "object",
            "required": ["start", "end"],
            "properties": {
                "start": {"type": "string", "format": "date-time"},
                "end": {"type": "string", "format": "date-time"}
            }
        },
        "features": {
            "type": "object",
            "properties": {
                "temporal": {
                    "type": "object",
                    "description": "Time-based patterns",
                    "properties": {
                        "active_hours": {
                            "type": "array",
                            "items": {"type": "integer", "minimum": 0, "maximum": 23},
                            "description": "Hours of day with activity (0-23)"
                        },
                        "peak_hour": {"type": "integer", "minimum": 0, "maximum": 23},
                        "weekend_ratio": {"type": "number", "minimum": 0, "maximum": 1},
                        "session_count": {"type": "integer", "minimum": 0},
                        "avg_session_duration_sec": {"type": "number", "minimum": 0},
                        "burst_events": {
                            "type": "integer",
                            "minimum": 0,
                            "description": "High-frequency activity clusters"
                        }
                    }
                },
                "frequency": {
                    "type": "object",
                    "description": "Rate and volume metrics",
                    "properties": {
                        "events_per_day_avg": {"type": "number", "minimum": 0},
                        "events_per_day_stddev": {"type": "number", "minimum": 0},
                        "trend_direction": {
                            "type": "string",
                            "enum": ["increasing", "stable", "decreasing"]
                        },
                        "volatility_score": {"type": "number", "minimum": 0, "maximum": 1}
                    }
                },
                "interaction": {
                    "type": "object",
                    "description": "Social/engagement patterns",
                    "properties": {
                        "unique_contacts": {"type": "integer", "minimum": 0},
                        "reciprocity_ratio": {
                            "type": "number",
                            "minimum": 0,
                            "maximum": 1,
                            "description": "Response rate to incoming"
                        },
                        "initiation_ratio": {
                            "type": "number",
                            "minimum": 0,
                            "maximum": 1,
                            "description": "Fraction of interactions initiated by user"
                        },
                        "avg_response_latency_sec": {"type": "number", "minimum": 0},
                        "network_centrality": {"type": "number", "minimum": 0, "maximum": 1}
                    }
                },
                "content": {
                    "type": "object",
                    "description": "Content-related patterns (no actual content stored)",
                    "properties": {
                        "avg_length_chars": {"type": "number", "minimum": 0},
                        "media_ratio": {
                            "type": "number",
                            "minimum": 0,
                            "maximum": 1,
                            "description": "Fraction with attachments/media"
                        },
                        "topic_cluster_count": {"type": "integer", "minimum": 0},
                        "topic_entropy": {
                            "type": "number",
                            "minimum": 0,
                            "description": "Diversity of topics"
                        }
                    }
                },
                "spatial": {
                    "type": "object",
                    "description": "Location patterns (location source only)",
                    "properties": {
                        "unique_locations": {"type": "integer", "minimum": 0},
                        "home_confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "work_confidence": {"type": "number", "minimum": 0, "maximum": 1},
                        "avg_daily_radius_km": {"type": "number", "minimum": 0},
                        "routine_strength": {"type": "number", "minimum": 0, "maximum": 1},
                        "novel_location_rate": {
                            "type": "number",
                            "minimum": 0,
                            "description": "New locations per week"
                        }
                    }
                },
                "device": {
                    "type": "object",
                    "description": "Device usage patterns",
                    "properties": {
                        "device_types": {
                            "type": "array",
                            "items": {
                                "type": "string",
                                "enum": ["mobile", "desktop", "tablet", "unknown"]
                            }
                        },
                        "primary_device": {"type": "string"},
                        "multi_device_ratio": {"type": "number", "minimum": 0, "maximum": 1}
                    }
                }
            }
        },
        "confidence_scores": {
            "type": "object",
            "description": "Data quality and inference confidence",
            "properties": {
                "data_completeness": {"type": "number", "minimum": 0, "maximum": 1},
                "pattern_strength": {"type": "number", "minimum": 0, "maximum": 1},
                "sample_size": {"type": "integer", "minimum": 0}
            }
        },
        "metadata": {
            "type": "object",
            "properties": {
                "processing_version": {"type": "string"},
                "created_at": {"type": "string", "format": "date-time"},
                "expires_at": {"type": "string", "format": "date-time"}
            }
        }
    }
}
