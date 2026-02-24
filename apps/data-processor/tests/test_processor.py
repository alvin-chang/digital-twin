"""
Tests for the Google Takeout Data Processor.
"""

import json
import os
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_takeout_zip():
    """Create a mock Google Takeout ZIP file for testing."""
    temp_dir = tempfile.mkdtemp()
    takeout_dir = Path(temp_dir) / "Takeout"
    
    # Create directory structure
    mail_dir = takeout_dir / "Mail"
    mail_dir.mkdir(parents=True)
    
    chat_dir = takeout_dir / "Chat"
    chat_dir.mkdir(parents=True)
    
    youtube_dir = takeout_dir / "YouTube and YouTube Music"
    youtube_dir.mkdir(parents=True)
    
    search_dir = takeout_dir / "My Activity" / "Search"
    search_dir.mkdir(parents=True)
    
    location_dir = takeout_dir / "Location History"
    location_dir.mkdir(parents=True)
    
    # Create mock MBOX file
    mbox_content = b"""From test@example.com Mon Jan 1 12:00:00 2025
Date: Mon, 1 Jan 2025 12:00:00 +0000
From: test@example.com
To: recipient@example.com
Subject: Test Email Subject
Message-ID: <test123@example.com>

This is the email body (should be discarded).
"""
    (mail_dir / "test.mbox").write_bytes(mbox_content)
    
    # Create mock Chat JSON
    chat_data = {
        "events": [
            {
                "message_id": "msg123",
                "conversation_id": "conv456",
                "timestamp": "2025-01-01T13:00:00Z",
                "type": "text",
                "sender": {"id": "user789", "is_self": True},
                "content": "Test message content (should be discarded)"
            }
        ]
    }
    (chat_dir / "chat.json").write_text(json.dumps(chat_data))
    
    # Create mock YouTube watch history
    youtube_data = [
        {
            "title": "Test Video",
            "titleUrl": "https://www.youtube.com/watch?v=abc123",
            "time": "2025-01-01T14:00:00Z",
            "duration": "5:30",
            "channel": "Test Channel"
        }
    ]
    (youtube_dir / "watch-history.json").write_text(json.dumps(youtube_data))
    
    # Create mock Search history
    search_data = [
        {
            "id": "search123",
            "time": "2025-01-01T15:00:00Z",
            "url": "https://www.google.com/search?q=test",
            "title": "Test Search",
            "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
    ]
    (search_dir / "search.json").write_text(json.dumps(search_data))
    
    # Create mock Location history
    location_data = {
        "locations": [
            {
                "timestampMs": "1735732800000",
                "latitudeE7": 515074000,
                "longitudeE7": -980000,
                "accuracy": 10
            }
        ]
    }
    (location_dir / "Records.json").write_text(json.dumps(location_data))
    
    # Create ZIP file
    zip_path = Path(temp_dir) / "takeout.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(takeout_dir):
            for file in files:
                file_path = Path(root) / file
                arcname = file_path.relative_to(temp_dir)
                zipf.write(file_path, arcname)
    
    yield zip_path
    
    # Cleanup
    import shutil
    shutil.rmtree(temp_dir)


class TestHealthEndpoints:
    """Test health and root endpoints."""
    
    def test_root(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Google Takeout Data Processor"
        assert "version" in data
    
    def test_health(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"


class TestProcessing:
    """Test data processing endpoints."""
    
    def test_process_invalid_file(self, client):
        """Test processing with invalid file type."""
        response = client.post(
            "/process",
            files={"file": ("test.txt", b"not a zip", "text/plain")}
        )
        assert response.status_code == 400
        assert "ZIP" in response.json()["detail"]
    
    def test_process_takeout(self, client, mock_takeout_zip):
        """Test processing a valid Takeout archive."""
        with open(mock_takeout_zip, 'rb') as f:
            response = client.post(
                "/process",
                files={"file": ("takeout.zip", f, "application/zip")}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] == "pending"
        
        job_id = data["job_id"]
        
        # Check status (may still be processing)
        status_response = client.get(f"/status/{job_id}")
        assert status_response.status_code == 200
        status_data = status_response.json()
        assert status_data["job_id"] == job_id
        assert status_data["status"] in ["pending", "processing", "completed"]
    
    def test_status_not_found(self, client):
        """Test status check for non-existent job."""
        response = client.get("/status/nonexistent-job-id")
        assert response.status_code == 404


class TestPrivacy:
    """Test privacy redaction."""
    
    def test_email_body_discarded(self):
        """Test that email bodies are not stored."""
        from src.parsers.gmail import parse_mbox_file
        
        temp_dir = tempfile.mkdtemp()
        mbox_path = Path(temp_dir) / "test.mbox"
        
        mbox_content = b"""From test@example.com Mon Jan 1 12:00:00 2025
Date: Mon, 1 Jan 2025 12:00:00 +0000
From: test@example.com
To: recipient@example.com
Subject: Test Subject
Message-ID: <test123@example.com>

This is a sensitive email body that should be discarded.
Secret information: password123
"""
        mbox_path.write_bytes(mbox_content)
        
        emails = list(parse_mbox_file(str(mbox_path)))
        
        # Verify metadata is extracted
        assert len(emails) > 0
        email = emails[0]
        
        # Verify body is NOT in the extracted data
        assert not hasattr(email, 'body')
        assert 'password123' not in str(email)
        assert 'sensitive' not in str(email).lower()
        
        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)
    
    def test_identifiers_hashed(self):
        """Test that identifiers are hashed."""
        from src.privacy import hash_identifier
        
        email1 = hash_identifier("test@example.com")
        email2 = hash_identifier("test@example.com")
        email3 = hash_identifier("other@example.com")
        
        # Same input produces same hash
        assert email1 == email2
        
        # Different input produces different hash
        assert email1 != email3
        
        # Hash is not reversible (doesn't contain original)
        assert "test@example.com" not in email1
    
    def test_coordinates_fuzzed(self):
        """Test that coordinates are fuzzed."""
        from src.privacy import fuzz_coordinates
        
        # Same coordinates should produce same fuzzed result
        lat, lon = 51.5074, -0.1278  # London
        fuzzed1 = fuzz_coordinates(lat, lon, grid_size_m=100)
        fuzzed2 = fuzz_coordinates(lat, lon, grid_size_m=100)
        
        assert fuzzed1 == fuzzed2
        
        # Nearby coordinates should snap to same grid
        fuzzed3 = fuzz_coordinates(lat + 0.0005, lon + 0.0005, grid_size_m=100)
        
        # Should be close but not necessarily identical
        lat_diff = abs(fuzzed1[0] - fuzzed3[0])
        lon_diff = abs(fuzzed1[1] - fuzzed3[1])
        
        # Difference should be within grid size
        assert lat_diff < 0.002  # ~200m
        assert lon_diff < 0.002


class TestFeatureExtraction:
    """Test feature extraction."""
    
    def test_temporal_features(self):
        """Test temporal feature extraction."""
        from src.features import extract_temporal_features
        from datetime import datetime
        
        timestamps = [
            datetime(2025, 1, 1, 10, 0),
            datetime(2025, 1, 1, 10, 30),
            datetime(2025, 1, 1, 11, 0),
            datetime(2025, 1, 2, 10, 0),
            datetime(2025, 1, 4, 15, 0),  # Weekend
        ]
        
        features = extract_temporal_features(timestamps)
        
        assert 'active_hours' in features
        assert 'peak_hour' in features
        assert 'weekend_ratio' in features
        assert features['peak_hour'] in [10, 11, 15]
        assert features['weekend_ratio'] > 0
    
    def test_frequency_features(self):
        """Test frequency feature extraction."""
        from src.features import extract_frequency_features
        from datetime import datetime
        
        timestamps = [
            datetime(2025, 1, 1, 10, 0),
            datetime(2025, 1, 2, 10, 0),
            datetime(2025, 1, 3, 10, 0),
        ]
        
        features = extract_frequency_features(timestamps)
        
        assert 'events_per_day_avg' in features
        assert features['events_per_day_avg'] == 1.0
        assert 'trend_direction' in features


class TestSignatureBuilder:
    """Test signature building."""
    
    def test_build_signature(self):
        """Test building a behavioral signature."""
        from src.signature_builder import SignatureBuilder
        from datetime import datetime
        
        builder = SignatureBuilder('gmail')
        builder.set_timestamp_range(
            datetime(2025, 1, 1),
            datetime(2025, 12, 31)
        )
        builder.set_sample_size(100)
        builder.add_features({
            'temporal': {
                'active_hours': [9, 10, 11, 14, 15, 16],
                'peak_hour': 10,
                'weekend_ratio': 0.1,
                'session_count': 50,
                'avg_session_duration_sec': 300.0,
                'burst_events': 5
            },
            'frequency': {
                'events_per_day_avg': 2.5,
                'events_per_day_stddev': 1.2,
                'trend_direction': 'stable',
                'volatility_score': 0.3
            }
        })
        
        signature = builder.build()
        
        assert 'signature_id' in signature
        assert signature['source_type'] == 'gmail'
        assert 'timestamp_range' in signature
        assert 'features' in signature
        assert 'confidence_scores' in signature
        assert 'metadata' in signature
    
    def test_build_encrypted_signature(self):
        """Test building encrypted signature."""
        from src.signature_builder import SignatureBuilder
        from datetime import datetime
        
        builder = SignatureBuilder('search')
        builder.set_timestamp_range(
            datetime(2025, 1, 1),
            datetime(2025, 1, 31)
        )
        builder.set_sample_size(50)
        builder.add_features({
            'temporal': {'active_hours': [10], 'peak_hour': 10, 'weekend_ratio': 0.2, 'session_count': 10, 'avg_session_duration_sec': 100.0, 'burst_events': 1},
            'frequency': {'events_per_day_avg': 1.0, 'events_per_day_stddev': 0.5, 'trend_direction': 'stable', 'volatility_score': 0.2}
        })
        
        encrypted = builder.build_encrypted()
        
        assert isinstance(encrypted, bytes)
        assert len(encrypted) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
