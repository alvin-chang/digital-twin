# OpenClaw Digital Twin System

A privacy-first system that processes Google Takeout data to extract behavioral patterns, then uses those patterns to fine-tune an LLM-based chatbot that responds like you.

**Core Principle:** Your data never leaves your machine. All processing is local.

## Architecture Overview

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│  Google Takeout │────▶│  Data Processor  │────▶│ Persona Engine  │
│    (.zip)       │     │   (Port 3002)    │     │   (Port 3001)   │
└─────────────────┘     └──────────────────┘     └────────┬────────┘
                                                          │
                              ┌───────────────────────────┘
                              ▼
                    ┌──────────────────┐
                    │   Chat Service   │
                    │   (Port 3000)    │◄── Web UI + API
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌─────────┐   ┌──────────┐   ┌──────────┐
        │PostgreSQL│   │  Redis   │   │  Gitea   │
        │ (5432)  │   │ (6379)   │   │ (3003)   │
        └─────────┘   └──────────┘   └──────────┘
```

## Quick Start

### Prerequisites
- Docker & Docker Compose
- NVIDIA GPU (optional, for training)
- ~20GB disk space

### 1. Configure Environment

```bash
cp .env.example .env
# Edit .env with your settings
```

### 2. Start Services

```bash
docker-compose up -d
```

### 3. Setup Gitea Repository

```bash
./scripts/setup-gitea.sh
```

### 4. Access Services

| Service | URL | Description |
|---------|-----|-------------|
| Web UI | http://localhost:3000 | Main chat interface |
| API | http://localhost:3000/v1 | OpenAI-compatible API |
| Gitea | http://localhost:3003 | Git repository & CI/CD |

## Components

### Data Processor (`apps/data-processor/`)
Extracts behavioral patterns from Google Takeout while enforcing strict privacy:
- Parses Gmail (MBOX), Chat/RCS (JSON), YouTube, Search, Location
- Redacts all PII (email bodies, messages, search queries)
- Fuzzes GPS coordinates to 100m grid
- Encrypts signatures with AES-256-GCM
- **~2,700 lines Python**

### Persona Engine (`apps/persona-engine/`)
Converts behavioral signatures into trainable personas:
- YAML-based persona configuration
- QLoRA fine-tuning (fits on 16GB VRAM)
- Three loading modes: prompt-only (<10ms), LoRA adapter (~500ms), hybrid
- LRU cache for multiple adapters
- **Sample persona included**: `alfie-casual.yaml`

### Chat Service (`apps/chat-service/`)
User-facing API and web interface:
- OpenAI-compatible REST API (`/v1/chat/completions`)
- Server-sent events (SSE) streaming
- Dark theme web UI (vanilla JS, no frameworks)
- Telegram bot integration
- PostgreSQL persistence + Redis sessions

## Privacy Guarantees

| Data Type | Action |
|-----------|--------|
| Email bodies | ❌ Never stored |
| Message content | ❌ Never stored |
| Search queries | ❌ Never stored |
| Precise GPS | ⚠️ Fuzzed to 100m grid |
| Contact names | ✅ SHA-256 + salt hashed |
| Behavioral metadata | ✅ AES-256-GCM encrypted |

## Development

### Run Individual Services

```bash
# Data Processor
cd apps/data-processor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python main.py

# Persona Engine
cd apps/persona-engine
source venv/bin/activate  # Same venv
uvicorn app.main:app --reload --port 3001

# Chat Service
cd apps/chat-service
npm install
npm run dev
```

### Run Tests

```bash
# Data Processor
cd apps/data-processor
pytest tests/

# Persona Engine
pytest apps/persona-engine/tests/

# Chat Service
npm test
```

### Validate System

```bash
./scripts/validate.sh
```

## API Examples

### Chat Completion

```bash
curl -X POST http://localhost:3000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openclaw-orchestrator",
    "messages": [{"role": "user", "content": "Hello!"}],
    "metadata": {"persona_id": "alfie-casual"}
  }'
```

### Switch Persona

```bash
curl -X POST http://localhost:3000/v1/persona/switch \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc123",
    "persona_id": "professional"
  }'
```

### Process Takeout Archive

```bash
curl -X POST http://localhost:3002/process \
  -F "file=@takeout.zip" \
  -F "user_id=alfie"
```

## Training a Persona

1. **Generate training data** from behavioral signatures:
   ```bash
   curl -X POST "http://localhost:3001/generate-data?persona_id=alfie&count=500"
   ```

2. **Start fine-tuning**:
   ```bash
   curl -X POST http://localhost:3001/train \
     -H "Content-Type: application/json" \
     -d '{
       "persona_id": "alfie",
       "epochs": 3,
       "batch_size": 4
     }'
   ```

3. **Load the trained persona**:
   ```bash
   curl -X POST http://localhost:3001/load \
     -H "Content-Type: application/json" \
     -d '{
       "persona_id": "alfie",
       "mode": "hybrid"
     }'
   ```

## Project Structure

```
.
├── apps/
│   ├── data-processor/      # Python FastAPI service
│   ├── persona-engine/      # Python FastAPI + QLoRA training
│   └── chat-service/        # Node.js Express + Web UI
├── scripts/
│   ├── setup-gitea.sh       # Gitea initialization
│   └── validate.sh          # System validation
├── docker-compose.yml       # Full stack orchestration
├── .env.example             # Configuration template
└── README.md                # This file
```

## License

MIT — See individual component LICENSE files.
