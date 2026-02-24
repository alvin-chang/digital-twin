# Google Takeout Data Processor

Privacy-preserving behavioral pattern extraction from Google Takeout archives.

## Overview

This service processes Google Takeout data to extract behavioral patterns while enforcing strict privacy redaction. It never stores raw email bodies, message content, search queries, or precise location data.

## Features

- **MBOX Parser**: Extracts Gmail metadata (discards bodies)
- **JSON Parsers**: Handles Chat, YouTube, Search, and Location data
- **Privacy Filter**: Redacts PII using SHA-256 + salt hashing
- **Coordinate Fuzzing**: Snaps GPS to 100m grid
- **Encryption**: AES-256-GCM for all stored signatures
- **Secure Cleanup**: Temp files wiped after processing

## Quick Start

### Using Docker

```bash
# Build the image
docker build -t takeout-processor .

# Run the container
docker run -d \
  -p 8000:8000 \
  -e HASH_SALT=your-secure-salt \
  -e ENCRYPTION_KEY=your-base64-encoded-key \
  --name takeout-processor \
  takeout-processor
```

### Using Python

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
export HASH_SALT=your-secure-salt
export ENCRYPTION_KEY=your-base64-encoded-key

# Run the server
python main.py
```

## API Endpoints

### POST /process

Upload and process a Google Takeout ZIP archive.

```bash
curl -X POST http://localhost:8000/process \
  -F "file=@takeout.zip"
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Processing started..."
}
```

### GET /status/{job_id}

Check processing job status.

```bash
curl http://localhost:8000/status/550e8400-e29b-41d4-a716-446655440000
```

Response:
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "progress": 100,
  "created_at": "2026-02-23T08:00:00Z",
  "completed_at": "2026-02-23T08:05:00Z",
  "signatures": [
    {
      "signature_id": "...",
      "source_type": "gmail",
      "created_at": "..."
    }
  ]
}
```

### GET /health

Health check endpoint.

```bash
curl http://localhost:8000/health
```

## Privacy Guarantees

### What is NEVER stored:

- ❌ Email bodies
- ❌ Message content (Chat/RCS)
- ❌ Search query text
- ❌ Full URLs visited
- ❌ Precise GPS coordinates
- ❌ Contact names/emails (hashed only)
- ❌ Attachment contents

### What IS stored (encrypted):

- ✅ Timestamps (temporal patterns)
- ✅ Event counts and frequencies
- ✅ Hashed identifiers (SHA-256 + salt)
- ✅ Fuzzed coordinates (100m grid)
- ✅ Behavioral feature vectors
- ✅ Session metadata

## Security

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `HASH_SALT` | Salt for identifier hashing | Yes (in production) |
| `ENCRYPTION_KEY` | Base64-encoded AES-256 key | Yes (in production) |

### Generate Secure Keys

```bash
# Generate hash salt
export HASH_SALT=$(openssl rand -hex 32)

# Generate encryption key
export ENCRYPTION_KEY=$(openssl rand -base64 32)
```

## Testing

```bash
# Install test dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v
```

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Takeout   │────▶│   Parsers    │────▶│   Privacy   │
│   Archive   │     │  (MBOX/JSON) │     │   Filter    │
└─────────────┘     └──────────────┘     └─────────────┘
                                                │
                                                ▼
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Encrypted  │◀────│  Signature   │◀────│  Features   │
│   Storage   │     │   Builder    │     │  Extraction │
└─────────────┘     └──────────────┘     └─────────────┘
```

## Data Sources

| Source | Format | Features Extracted |
|--------|--------|-------------------|
| Gmail | MBOX | Temporal, Frequency, Interaction, Content |
| Chat | JSON | Temporal, Frequency, Interaction, Content |
| YouTube | JSON | Temporal, Frequency, Interaction, Content |
| Search | JSON | Temporal, Frequency, Device |
| Location | JSON | Temporal, Frequency, Spatial |

## License

MIT License

## Version

1.0.0
