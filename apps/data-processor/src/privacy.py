"""
Privacy utilities for redacting PII and encrypting data.
"""

import hashlib
import hmac
import os
import secrets
from base64 import b64encode, b64decode
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


# Salt for hashing (should be loaded from secure config in production)
HASH_SALT = os.environ.get("HASH_SALT", "default-salt-change-in-production")

# Encryption key (should be loaded from secure config in production)
ENCRYPTION_KEY = os.environ.get("ENCRYPTION_KEY", None)


def get_or_create_encryption_key() -> bytes:
    """Get encryption key from environment or generate a new one."""
    global ENCRYPTION_KEY
    if ENCRYPTION_KEY:
        return b64decode(ENCRYPTION_KEY)
    
    # Generate new 32-byte key for AES-256
    key = secrets.token_bytes(32)
    ENCRYPTION_KEY = b64encode(key).decode()
    return key


def hash_identifier(identifier: str, salt: Optional[str] = None) -> str:
    """
    Hash an identifier using SHA-256 with salt.
    
    Args:
        identifier: The string to hash (email, ID, etc.)
        salt: Optional salt (uses default if not provided)
    
    Returns:
        Hex-encoded SHA-256 hash
    """
    salt = salt or HASH_SALT
    salted = f"{salt}{identifier}{salt}"
    return hashlib.sha256(salted.encode()).hexdigest()


def fuzz_coordinates(lat: float, lon: float, grid_size_m: int = 100) -> tuple[float, float]:
    """
    Fuzz GPS coordinates to a grid to preserve privacy.
    
    Args:
        lat: Latitude
        lon: Longitude
        grid_size_m: Grid size in meters (default 100m)
    
    Returns:
        Tuple of (fuzzed_lat, fuzzed_lon)
    """
    # Approximately 111,320 meters per degree latitude
    # Longitude varies by latitude, but this is close enough for fuzzing
    lat_grid = grid_size_m / 111320.0
    lon_grid = grid_size_m / (111320.0 * abs(hash(lat) % 100 + 1) / 100)  # Approximate
    
    # Snap to grid
    fuzzed_lat = round(lat / lat_grid) * lat_grid
    fuzzed_lon = round(lon / lon_grid) * lon_grid
    
    return fuzzed_lat, fuzzed_lon


def encrypt_data(data: bytes, key: Optional[bytes] = None) -> bytes:
    """
    Encrypt data using AES-256-GCM.
    
    Args:
        data: Bytes to encrypt
        key: Encryption key (uses default if not provided)
    
    Returns:
        Encrypted bytes (nonce + ciphertext + tag)
    """
    if key is None:
        key = get_or_create_encryption_key()
    
    aesgcm = AESGCM(key)
    nonce = secrets.token_bytes(12)  # 96-bit nonce for GCM
    ciphertext = aesgcm.encrypt(nonce, data, None)
    
    # Prepend nonce to ciphertext for storage
    return nonce + ciphertext


def decrypt_data(encrypted_data: bytes, key: Optional[bytes] = None) -> bytes:
    """
    Decrypt data using AES-256-GCM.
    
    Args:
        encrypted_data: Encrypted bytes (nonce + ciphertext + tag)
        key: Encryption key (uses default if not provided)
    
    Returns:
        Decrypted bytes
    """
    if key is None:
        key = get_or_create_encryption_key()
    
    aesgcm = AESGCM(key)
    nonce = encrypted_data[:12]
    ciphertext = encrypted_data[12:]
    
    return aesgcm.decrypt(nonce, ciphertext, None)


def secure_wipe(data: bytearray) -> None:
    """
    Securely wipe sensitive data from memory.
    
    Args:
        data: Bytearray to wipe
    """
    if isinstance(data, bytearray):
        for i in range(len(data)):
            data[i] = 0


def redact_email_body(body: str) -> None:
    """
    Redact email body - returns None to indicate it should be discarded.
    
    Email bodies are never stored, so this function exists to make
    the redaction explicit in the code.
    """
    return None


def redact_message_content(content: str) -> None:
    """
    Redact message content - returns None to indicate it should be discarded.
    
    Message content is never stored, so this function exists to make
    the redaction explicit in the code.
    """
    return None


def redact_search_query(query: str) -> None:
    """
    Redact search query - returns None to indicate it should be discarded.
    
    Search queries are never stored, so this function exists to make
    the redaction explicit in the code.
    """
    return None


def tokenize_subject(subject: str, max_tokens: int = 10) -> list[str]:
    """
    Extract tokens from subject line without storing full text.
    
    Args:
        subject: Email subject line
        max_tokens: Maximum number of tokens to extract
    
    Returns:
        List of lowercase tokens
    """
    # Remove common words and extract meaningful tokens
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 're', 'fw', 'fwd', 'reply', 'subject'
    }
    
    # Simple tokenization
    tokens = subject.lower().split()
    tokens = [t.strip('.,!?;:"\'()[]{}') for t in tokens]
    tokens = [t for t in tokens if t and t not in stop_words and len(t) > 2]
    
    return tokens[:max_tokens]
