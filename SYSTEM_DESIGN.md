# Digital Twin System — Unified Architecture

**Project:** Google Takeout → Persona Chatbot  
**Repository:** gitea.localhost/alfie/openclaw-orchestrator  
**Date:** 2026-02-23  
**Status:** Design Complete → Ready for Implementation

---

## Executive Summary

A privacy-first system that processes your Google Takeout data to extract behavioral patterns, then uses those patterns to fine-tune an LLM-based chatbot that responds like you.

**Core Principle:** Your data never leaves your machine. All processing is local.

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         DIGITAL TWIN PIPELINE                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  PHASE 1: INGEST                    PHASE 2: PROCESS              PHASE 3: SERVE
│  ┌──────────────┐                   ┌──────────────┐              ┌──────────────┐
│  │ Google       │                   │ Data         │              │ Chatbot      │
│  │ Takeout      │ ────────────────▶ │ Processor    │ ───────────▶ │ API          │
│  │ (.zip)       │   Extract/Redact  │ (Python)     │   Train      │ (Node.js)    │
│  └──────────────┘                   └──────┬───────┘              └──────┬───────┘
│                                            │                           │
│                              ┌─────────────▼──────────────┐            │
│                              │ Behavioral Signatures      │            │
│                              │ (JSON Schema)              │            │
│                              └─────────────┬──────────────┘            │
│                                            │                           │
│                              ┌─────────────▼──────────────┐            │
│                              │ Persona Engine             │◄───────────┘
│                              │ (LoRA Adapters)            │   Queries
│                              │ • alfie-casual.yaml        │
│                              │ • Training Pipeline        │
│                              └────────────────────────────┘
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Component Architecture

### 1. Data Processing Layer (`data-processor`)

| Aspect | Details |
|--------|---------|
| **Language** | Python 3.12 + FastAPI |
| **Port** | 3002 |
| **Input** | Google Takeout ZIP |
| **Output** | Behavioral Signatures (JSON) |

**Processing Pipeline:**
1. **Extract** → Unpack Takeout archive
2. **Validate** → Check structure, report missing components
3. **Parse** → MBOX (Gmail), JSON (Chat/YouTube/Search/Location)
4. **Filter** → Privacy redaction (critical checkpoint)
5. **Feature** → Compute temporal, frequency, interaction, spatial patterns
6. **Build** → Assemble signatures with confidence scores
7. **Store** → Encrypt and persist
8. **Cleanup** → Secure delete all raw data

**Privacy Guarantees:**
- ❌ Email bodies discarded
- ❌ Message content discarded  
- ❌ Search queries discarded
- ❌ Precise GPS fuzzed to 100m grid
- ✅ Only behavioral metadata stored

### 2. Persona Engine (`persona-engine`)

| Aspect | Details |
|--------|---------|
| **Language** | Python 3.12 + FastAPI |
| **Port** | 3001 |
| **Base Model** | Qwen2.5-7B-Instruct (recommended) |
| **Training** | QLoRA (fits on 16GB VRAM) |

**Persona Representation (YAML):**
```yaml
persona:
  id: "alfie-casual"
  speech_patterns:
    sentence_length: { avg: 12, min: 3, max: 35 }
    punctuation_style: "moderate"
    emoji_usage: "sparse"
    filler_words: ["like", "basically", "honestly"]
  vocabulary_preferences:
    technical_level: "conversational"
    slang_usage: "moderate"
  emotional_tone:
    baseline_mood: "cheerful"
    formality_scale: 0.25  # Very casual
  humor_style:
    primary_style: "witty"
    joke_frequency: 0.4
```

**Loading Modes:**
| Mode | Switch Time | Fidelity | Use Case |
|------|-------------|----------|----------|
| System Prompt | <10ms | 70-85% | Rapid switching |
| LoRA Adapter | 500-2000ms | 90-98% | Dedicated persona |
| **Hybrid** (recommended) | Variable | 85-95% | Flexible deployment |

### 3. Chat Service (`chat-service`)

| Aspect | Details |
|--------|---------|
| **Language** | Node.js 22 + Express |
| **Port** | 3000 |
| **Protocol** | OpenAI-compatible REST API |
| **Interfaces** | Web UI, Telegram Bot, CLI |

**API Endpoints:**
```
POST /v1/chat/completions      # Main chat endpoint (streaming supported)
GET  /v1/models                # List available personas
POST /v1/memory/search         # Semantic memory search
POST /v1/persona/switch        # Change active persona
GET  /v1/persona/active        # Get current persona
```

### 4. Infrastructure Stack

| Component | Technology | Port | Purpose |
|-----------|------------|------|---------|
| API Gateway | Traefik | 8080 | Routing, SSL, rate limiting |
| Cache | Redis | 6379 | Session data, pub/sub |
| Database | PostgreSQL | 5432 | Persistent storage |
| Git/CI | Gitea | 3003 | Version control, pipelines |

---

## Repository Structure (Gitea)

```
gitea.localhost/alfie/openclaw-orchestrator/
├── .gitea/workflows/
│   ├── ci.yml              # Lint → Test → Build → Push
│   ├── cd-dev.yml          # Deploy to dev environment
│   └── cd-prod.yml         # Deploy to production
├── apps/
│   ├── chat-service/       # Node.js API
│   ├── persona-engine/     # Python persona management
│   └── data-processor/     # Python Takeout processing
├── infra/
│   ├── docker-compose.yml      # Production orchestration
│   ├── docker-compose.dev.yml  # Development override
│   └── traefik/                # Gateway configuration
├── models/
│   ├── base/               # Downloaded base models
│   └── adapters/           # Fine-tuned LoRA adapters
├── personas/
│   └── alfie-casual.yaml   # Generated persona config
├── training-data/
│   ├── raw/                # Temporary extracted data
│   ├── processed/          # Instruction-tuning format
│   └── validation/         # Hold-out test set
└── docs/
    ├── API.md
    ├── DEPLOYMENT.md
    └── PRIVACY.md
```

---

## Implementation Roadmap

### Phase 1: Foundation (Week 1-2)
- [ ] Set up Gitea repository and CI/CD
- [ ] Implement data processor core (parsers, redaction)
- [ ] Create behavioral signature schema validator
- [ ] Build Docker Compose development environment

### Phase 2: Persona Pipeline (Week 3-4)
- [ ] Implement YAML persona parser
- [ ] Build conversation extractor from behavioral signatures
- [ ] Create instruction-tuning dataset formatter
- [ ] Set up QLoRA fine-tuning scripts

### Phase 3: Inference Engine (Week 5-6)
- [ ] Implement persona loader (all three modes)
- [ ] Build chat service API (OpenAI-compatible)
- [ ] Create Web UI (dark theme, sidebar layout)
- [ ] Add Telegram bot integration

### Phase 4: Integration & Polish (Week 7-8)
- [ ] Wire all services together
- [ ] Implement memory/search endpoints
- [ ] Security audit and hardening
- [ ] Documentation and examples

---

## Security & Privacy

### Data Classification

| Level | Examples | Storage | Retention |
|-------|----------|---------|-----------|
| **Critical** | Raw Takeout, email bodies | ❌ Never stored | N/A |
| **Sensitive** | Hashed IDs, fuzzed coordinates | 🔒 Encrypted at rest | 90 days default |
| **Internal** | Behavioral signatures | 🔒 Encrypted at rest | User-controlled |
| **Public** | Persona configs (sanitized) | ✅ Plaintext | Indefinite |

### Compliance Features
- GDPR: Right to deletion (instant wipe capability)
- CCPA: Data export in portable format
- Encryption: AES-256-GCM at rest, TLS 1.3 in transit
- Audit: Immutable append-only logs

---

## Next Steps

1. **Initialize Gitea** → Complete setup at localhost:3000
2. **Create Repository** → Push initial scaffold
3. **Implement Data Processor** → Start with Gmail MBOX parser
4. **Parallel Track** → Begin persona engine scaffolding

Ready to begin implementation when you are.
