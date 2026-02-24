"""
Behavioral signature builder.

Assembles features into validated behavioral signatures conforming to the JSON schema.
"""

import json
import uuid
from datetime import datetime, timedelta
from typing import Any, Optional

from .schema import BEHAVIORAL_SIGNATURE_SCHEMA
from .privacy import encrypt_data


class SignatureBuilder:
    """Builds and validates behavioral signatures."""
    
    def __init__(self, source_type: str):
        """
        Initialize signature builder.
        
        Args:
            source_type: One of 'gmail', 'chat', 'youtube_watch', 'youtube_comment', 'search', 'location'
        """
        self.source_type = source_type
        self.features = {}
        self.timestamp_start: Optional[datetime] = None
        self.timestamp_end: Optional[datetime] = None
        self.sample_size = 0
    
    def add_features(self, features: dict[str, Any]) -> 'SignatureBuilder':
        """Add extracted features to the signature."""
        self.features = features
        return self
    
    def set_timestamp_range(
        self,
        start: datetime,
        end: datetime
    ) -> 'SignatureBuilder':
        """Set the timestamp range for the signature."""
        self.timestamp_start = start
        self.timestamp_end = end
        return self
    
    def set_sample_size(self, size: int) -> 'SignatureBuilder':
        """Set the sample size for confidence scoring."""
        self.sample_size = size
        return self
    
    def build(self, retention_days: int = 90) -> dict[str, Any]:
        """
        Build the final behavioral signature.
        
        Args:
            retention_days: Data retention period (default 90 days)
        
        Returns:
            Behavioral signature dictionary
        """
        signature_id = str(uuid.uuid4())
        now = datetime.utcnow()
        
        # Build signature structure
        signature = {
            'signature_id': signature_id,
            'source_type': self.source_type,
            'timestamp_range': {
                'start': self.timestamp_start.isoformat() + 'Z' if self.timestamp_start else now.isoformat() + 'Z',
                'end': self.timestamp_end.isoformat() + 'Z' if self.timestamp_end else now.isoformat() + 'Z'
            },
            'features': self._build_features(),
            'confidence_scores': self._build_confidence_scores(),
            'metadata': {
                'processing_version': '1.0.0',
                'created_at': now.isoformat() + 'Z',
                'expires_at': (now + timedelta(days=retention_days)).isoformat() + 'Z'
            }
        }
        
        # Validate against schema
        self._validate_signature(signature)
        
        return signature
    
    def build_encrypted(self, retention_days: int = 90) -> bytes:
        """
        Build and encrypt the behavioral signature.
        
        Args:
            retention_days: Data retention period
        
        Returns:
            Encrypted signature bytes
        """
        signature = self.build(retention_days)
        signature_json = json.dumps(signature).encode('utf-8')
        return encrypt_data(signature_json)
    
    def _build_features(self) -> dict[str, Any]:
        """Build features object with proper null handling."""
        features = {}
        
        # Add each feature group if present
        for key in ['temporal', 'frequency', 'interaction', 'content', 'spatial', 'device']:
            if key in self.features and self.features[key] is not None:
                features[key] = self.features[key]
        
        return features
    
    def _build_confidence_scores(self) -> dict[str, Any]:
        """Calculate confidence scores based on data quality."""
        # Data completeness (based on feature presence)
        expected_features = 4  # temporal, frequency, plus 2 others
        present_features = sum(1 for v in self.features.values() if v is not None)
        data_completeness = min(1.0, present_features / expected_features)
        
        # Pattern strength (based on sample size)
        if self.sample_size >= 100:
            pattern_strength = 0.9
        elif self.sample_size >= 50:
            pattern_strength = 0.7
        elif self.sample_size >= 20:
            pattern_strength = 0.5
        elif self.sample_size >= 5:
            pattern_strength = 0.3
        else:
            pattern_strength = 0.1
        
        return {
            'data_completeness': round(data_completeness, 3),
            'pattern_strength': round(pattern_strength, 3),
            'sample_size': self.sample_size
        }
    
    def _validate_signature(self, signature: dict[str, Any]) -> None:
        """
        Validate signature against JSON schema.
        
        Raises:
            ValueError: If signature doesn't conform to schema
        """
        # Basic validation (full JSON Schema validation would use jsonschema library)
        required_fields = ['signature_id', 'source_type', 'timestamp_range', 'features']
        
        for field in required_fields:
            if field not in signature:
                raise ValueError(f"Missing required field: {field}")
        
        if signature['source_type'] not in ['gmail', 'chat', 'youtube_watch', 'youtube_comment', 'search', 'location']:
            raise ValueError(f"Invalid source_type: {signature['source_type']}")
        
        if 'start' not in signature['timestamp_range'] or 'end' not in signature['timestamp_range']:
            raise ValueError("timestamp_range must have start and end")
        
        # Additional validation could be added here
        # For production, use jsonschema.validate(signature, BEHAVIORAL_SIGNATURE_SCHEMA)
