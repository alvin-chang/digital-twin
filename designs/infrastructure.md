# Infrastructure Design Document

**Project:** OpenClaw Orchestrator Chatbot System  
**Author:** infra-designer subagent  
**Date:** 2026-02-23  
**Version:** 1.0

---

## 1. System Architecture Diagram

### High-Level Component Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           OPENCLAW CHATBOT SYSTEM                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐                │
│  │   Telegram   │     │   Web UI     │     │   CLI/API    │                │
│  │   Bot        │     │   (React)    │     │   Clients    │                │
│  └──────┬───────┘     └──────┬───────┘     └──────┬───────┘                │
│         │                    │                    │                         │
│         └────────────────────┼────────────────────┘                         │
│                              │                                              │
│                    ┌─────────▼─────────┐                                   │
│                    │   API Gateway     │                                   │
│                    │   (Kong/Traefik)  │                                   │
│                    │   Port: 8080      │                                   │
│                    └─────────┬─────────┘                                   │
│                              │                                              │
│         ┌────────────────────┼────────────────────┐                        │
│         │                    │                    │                        │
│  ┌──────▼───────┐   ┌───────▼────────┐  ┌───────▼───────┐                 │
│  │   Chat       │   │   Persona      │  │   Data        │                 │
│  │   Service    │   │   Engine       │  │   Processor   │                 │
│  │   (Node.js)  │   │   (Python)     │  │   (Python)    │                 │
│  │   Port:3000  │   │   Port: 3001   │  │   Port: 3002  │                 │
│  └──────┬───────┘   └───────┬────────┘  └───────┬───────┘                 │
│         │                   │                    │                         │
│         └───────────────────┼────────────────────┘                         │
│                             │                                              │
│                    ┌────────▼────────┐                                    │
│                    │   Inference     │                                    │
│                    │   API Client    │                                    │
│                    │   (DashScope/   │                                    │
│                    │    OpenAI)      │                                    │
│                    └────────┬────────┘                                    │
│                             │                                              │
│         ┌───────────────────┼───────────────────┐                         │
│         │                   │                   │                         │
│  ┌──────▼───────┐  ┌───────▼───────┐  ┌───────▼───────┐                  │
│  │   Redis      │  │   PostgreSQL  │  │   Gitea       │                  │
│  │   (Cache)    │  │   (Sessions)  │  │   (Git/CI)    │                  │
│  │   Port:6379  │  │   Port:5432   │  │   Port:3003   │                  │
│  └──────────────┘  └───────────────┘  └───────────────┘                  │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Descriptions

| Component | Technology | Port | Responsibility |
|-----------|------------|------|----------------|
| **API Gateway** | Traefik/Kong | 8080 | Routing, rate limiting, SSL termination |
| **Chat Service** | Node.js + Express | 3000 | Message handling, session management, Telegram integration |
| **Persona Engine** | Python + FastAPI | 3001 | Personality injection, context management, response formatting |
| **Data Processor** | Python + FastAPI | 3002 | Memory storage, retrieval, summarization |
| **Inference Client** | Python/Node | - | External LLM API communication (DashScope, OpenAI) |
| **Redis** | Redis | 6379 | Caching, pub/sub, ephemeral session data |
| **PostgreSQL** | PostgreSQL | 5432 | Persistent storage (users, conversations, memories) |
| **Gitea** | Gitea | 3003 | Version control, CI/CD pipelines, user 'alfie' workspace |

---

## 2. Gitea Repository Structure and CI/CD Workflow

### Repository Structure for User 'alfie'

```
gitea.localhost/alfie/openclaw-orchestrator/
├── .gitea/
│   └── workflows/
│       ├── ci.yml              # Continuous Integration
│       ├── cd-dev.yml          # Deploy to development
│       └── cd-prod.yml         # Deploy to production
├── apps/
│   ├── chat-service/
│   │   ├── src/
│   │   ├── package.json
│   │   ├── Dockerfile
│   │   └── README.md
│   ├── persona-engine/
│   │   ├── src/
│   │   ├── requirements.txt
│   │   ├── Dockerfile
│   │   └── README.md
│   └── data-processor/
│       ├── src/
│       ├── requirements.txt
│       ├── Dockerfile
│       └── README.md
├── infra/
│   ├── docker-compose.yml
│   ├── docker-compose.dev.yml
│   ├── docker-compose.prod.yml
│   └── traefik/
│       ├── dynamic.yml
│       └── certificates/
├── docs/
│   ├── API.md
│   ├── DEPLOYMENT.md
│   └── ARCHITECTURE.md
├── scripts/
│   ├── setup.sh
│   ├── backup.sh
│   └── migrate.sh
├── .gitignore
├── .env.example
└── README.md
```

### CI/CD Workflow (`.gitea/workflows/ci.yml`)

```yaml
name: CI Pipeline

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Lint Chat Service
        uses: actions/setup-node@v4
        with:
          node-version: '22'
      - run: cd apps/chat-service && npm ci && npm run lint
      
      - name: Lint Python Services
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: pip install flake8 mypy
      - run: cd apps/persona-engine && flake8 src/ && mypy src/
      - run: cd apps/data-processor && flake8 src/ && mypy src/

  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_PASSWORD: testpass
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      redis:
        image: redis:7-alpine
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
      - uses: actions/checkout@v4
      
      - name: Run Tests
        run: |
          cd apps/chat-service && npm ci && npm test
          cd apps/persona-engine && pip install -r requirements.txt && pytest
          cd apps/data-processor && pip install -r requirements.txt && pytest

  build:
    needs: [lint, test]
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      
      - name: Build Docker Images
        run: |
          docker build -t openclaw/chat-service:latest ./apps/chat-service
          docker build -t openclaw/persona-engine:latest ./apps/persona-engine
          docker build -t openclaw/data-processor:latest ./apps/data-processor
      
      - name: Push to Gitea Registry
        run: |
          echo ${{ secrets.GITEA_TOKEN }} | docker login gitea.localhost -u alfie --password-stdin
          docker push gitea.localhost/alfie/openclaw-chat-service:latest
          docker push gitea.localhost/alfie/openclaw-persona-engine:latest
          docker push gitea.localhost/alfie/openclaw-data-processor:latest
```

### Deployment Workflow (`.gitea/workflows/cd-dev.yml`)

```yaml
name: CD - Development

on:
  push:
    branches: [develop]

jobs:
  deploy-dev:
    runs-on: self-hosted
    environment: development
    steps:
      - uses: actions/checkout@v4
      
      - name: Deploy to Development
        run: |
          cd /opt/openclaw/dev
          git pull origin develop
          docker-compose -f docker-compose.dev.yml up -d --build
          docker system prune -f
```

---

## 3. Docker Compose Setup for Local Deployment

### `docker-compose.yml` (Production)

```yaml
version: '3.9'

services:
  # API Gateway
  traefik:
    image: traefik:v3.0
    command:
      - "--api.insecure=true"
      - "--providers.docker=true"
      - "--providers.docker.exposedbydefault=false"
      - "--entrypoints.web.address=:80"
      - "--entrypoints.websecure.address=:443"
    ports:
      - "80:80"
      - "443:443"
      - "8080:8080"
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock:ro
      - ./infra/traefik:/etc/traefik
    networks:
      - openclaw-network
    labels:
      - "traefik.enable=true"

  # Chat Service
  chat-service:
    build:
      context: ./apps/chat-service
      dockerfile: Dockerfile
    environment:
      - NODE_ENV=production
      - PORT=3000
      - DATABASE_URL=postgresql://openclaw:secret@postgres:5432/openclaw
      - REDIS_URL=redis://redis:6379
      - PERSONA_ENGINE_URL=http://persona-engine:3001
      - DATA_PROCESSOR_URL=http://data-processor:3002
      - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
      - JWT_SECRET=${JWT_SECRET}
    depends_on:
      - postgres
      - redis
      - persona-engine
      - data-processor
    networks:
      - openclaw-network
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.chat.rule=Host(`chat.openclaw.local`)"
      - "traefik.http.services.chat.loadbalancer.server.port=3000"

  # Persona Engine
  persona-engine:
    build:
      context: ./apps/persona-engine
      dockerfile: Dockerfile
    environment:
      - PYTHONUNBUFFERED=1
      - PORT=3001
      - DATABASE_URL=postgresql://openclaw:secret@postgres:5432/openclaw
      - REDIS_URL=redis://redis:6379
      - LLM_API_KEY=${LLM_API_KEY}
      - LLM_PROVIDER=dashscope
    depends_on:
      - postgres
      - redis
    networks:
      - openclaw-network
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.persona.rule=Host(`persona.openclaw.local`)"
      - "traefik.http.services.persona.loadbalancer.server.port=3001"

  # Data Processor
  data-processor:
    build:
      context: ./apps/data-processor
      dockerfile: Dockerfile
    environment:
      - PYTHONUNBUFFERED=1
      - PORT=3002
      - DATABASE_URL=postgresql://openclaw:secret@postgres:5432/openclaw
      - REDIS_URL=redis://redis:6379
      - LLM_API_KEY=${LLM_API_KEY}
    depends_on:
      - postgres
      - redis
    networks:
      - openclaw-network
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.data.rule=Host(`data.openclaw.local`)"
      - "traefik.http.services.data.loadbalancer.server.port=3002"

  # PostgreSQL
  postgres:
    image: postgres:16-alpine
    environment:
      - POSTGRES_USER=openclaw
      - POSTGRES_PASSWORD=secret
      - POSTGRES_DB=openclaw
    volumes:
      - postgres-data:/var/lib/postgresql/data
      - ./infra/postgres/init.sql:/docker-entrypoint-initdb.d/init.sql
    networks:
      - openclaw-network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U openclaw"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Redis
  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes
    volumes:
      - redis-data:/data
    networks:
      - openclaw-network
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5

  # Gitea (Local Git Server)
  gitea:
    image: gitea/gitea:1.21
    environment:
      - USER_UID=1000
      - USER_GID=1000
      - GITEA__database__DB_TYPE=postgres
      - GITEA__database__HOST=postgres:5432
      - GITEA__database__NAME=gitea
      - GITEA__database__USER=gitea
      - GITEA__database__PASSWD=secret
    volumes:
      - gitea-data:/data
      - /etc/timezone:/etc/timezone:ro
      - /etc/localtime:/etc/localtime:ro
    ports:
      - "3003:3000"
      - "2222:22"
    depends_on:
      - postgres
    networks:
      - openclaw-network
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.gitea.rule=Host(`git.openclaw.local`)"
      - "traefik.http.services.gitea.loadbalancer.server.port=3000"

  # Web UI
  web-ui:
    build:
      context: ./apps/web-ui
      dockerfile: Dockerfile
    environment:
      - NODE_ENV=production
      - API_URL=http://chat-service:3000
    depends_on:
      - chat-service
    networks:
      - openclaw-network
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.web.rule=Host(`openclaw.local`)"
      - "traefik.http.services.web.loadbalancer.server.port=3000"

networks:
  openclaw-network:
    driver: bridge

volumes:
  postgres-data:
  redis-data:
  gitea-data:
```

### `docker-compose.dev.yml` (Development Override)

```yaml
version: '3.9'

services:
  chat-service:
    build:
      context: ./apps/chat-service
      dockerfile: Dockerfile.dev
    volumes:
      - ./apps/chat-service/src:/app/src
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=development
      - DEBUG=*

  persona-engine:
    build:
      context: ./apps/persona-engine
      dockerfile: Dockerfile.dev
    volumes:
      - ./apps/persona-engine/src:/app/src
    ports:
      - "3001:3001"

  data-processor:
    build:
      context: ./apps/data-processor
      dockerfile: Dockerfile.dev
    volumes:
      - ./apps/data-processor/src:/app/src
    ports:
      - "3002:3002"

  # pgAdmin for development
  pgadmin:
    image: dpage/pgadmin4:latest
    environment:
      - PGADMIN_DEFAULT_EMAIL=alfie@openclaw.local
      - PGADMIN_DEFAULT_PASSWORD=admin
    ports:
      - "5050:80"
    depends_on:
      - postgres
    networks:
      - openclaw-network
```

---

## 4. API Design for the Chatbot

### OpenAI-Compatible API Design

The chatbot exposes an OpenAI-compatible API for maximum compatibility with existing tools and libraries.

#### Base URL
```
https://chat.openclaw.local/v1
```

#### Authentication
```
Authorization: Bearer <JWT_TOKEN>
```

### Endpoints

#### POST /v1/chat/completions

```http
POST /v1/chat/completions
Content-Type: application/json
Authorization: Bearer <token>

{
  "model": "openclaw-orchestrator",
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful assistant with a witty personality."
    },
    {
      "role": "user",
      "content": "What's the weather like today?"
    }
  ],
  "temperature": 0.7,
  "max_tokens": 1024,
  "stream": false,
  "metadata": {
    "session_id": "abc123",
    "persona_id": "default"
  }
}
```

**Response:**
```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1708675200,
  "model": "openclaw-orchestrator",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "I don't have real-time weather data, but I can help you check!"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 25,
    "completion_tokens": 18,
    "total_tokens": 43
  }
}
```

#### POST /v1/chat/completions (Streaming)

```http
POST /v1/chat/completions
Content-Type: application/json
Authorization: Bearer <token>

{
  "model": "openclaw-orchestrator",
  "messages": [...],
  "stream": true
}
```

**Response (Server-Sent Events):**
```
data: {"id":"chatcmpl-abc123","choices":[{"delta":{"content":"Hello"},"index":0}]}

data: {"id":"chatcmpl-abc123","choices":[{"delta":{"content":" there"},"index":0}]}

data: [DONE]
```

#### GET /v1/models

```http
GET /v1/models
Authorization: Bearer <token>
```

**Response:**
```json
{
  "object": "list",
  "data": [
    {
      "id": "openclaw-orchestrator",
      "object": "model",
      "created": 1708675200,
      "owned_by": "openclaw"
    }
  ]
}
```

### Custom Endpoints (OpenClaw Specific)

#### POST /v1/memory/store

```http
POST /v1/memory/store
Content-Type: application/json
Authorization: Bearer <token>

{
  "session_id": "abc123",
  "content": "User prefers to be called Alfie",
  "type": "preference",
  "ttl_days": 365
}
```

#### GET /v1/memory/retrieve

```http
GET /v1/memory/retrieve?session_id=abc123&query=preferences
Authorization: Bearer <token>
```

**Response:**
```json
{
  "memories": [
    {
      "id": "mem_001",
      "content": "User prefers to be called Alfie",
      "type": "preference",
      "relevance_score": 0.95
    }
  ]
}
```

#### POST /v1/persona/switch

```http
POST /v1/persona/switch
Content-Type: application/json
Authorization: Bearer <token>

{
  "session_id": "abc123",
  "persona_id": "professional"
}
```

### Error Responses

```json
{
  "error": {
    "message": "Invalid API key",
    "type": "authentication_error",
    "code": "invalid_api_key"
  }
}
```

---

## 5. Web UI Mockup

### Simple HTML Sketch

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>OpenClaw Orchestrator</title>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { 
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background: #1a1a2e;
      color: #eee;
      height: 100vh;
      display: flex;
    }
    
    /* Sidebar */
    .sidebar {
      width: 280px;
      background: #16213e;
      padding: 20px;
      display: flex;
      flex-direction: column;
      border-right: 1px solid #0f3460;
    }
    .logo {
      font-size: 24px;
      font-weight: bold;
      color: #e94560;
      margin-bottom: 30px;
    }
    .new-chat {
      background: #e94560;
      color: white;
      border: none;
      padding: 12px 20px;
      border-radius: 8px;
      cursor: pointer;
      font-size: 14px;
      margin-bottom: 20px;
    }
    .history {
      flex: 1;
      overflow-y: auto;
    }
    .history-item {
      padding: 10px;
      border-radius: 6px;
      cursor: pointer;
      margin-bottom: 5px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .history-item:hover { background: #0f3460; }
    .history-item.active { background: #0f3460; }
    .user-info {
      padding-top: 20px;
      border-top: 1px solid #0f3460;
      font-size: 12px;
      color: #888;
    }
    
    /* Main Chat Area */
    .main {
      flex: 1;
      display: flex;
      flex-direction: column;
    }
    
    /* Header */
    .header {
      padding: 15px 30px;
      border-bottom: 1px solid #0f3460;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    .persona-selector {
      background: #16213e;
      border: 1px solid #0f3460;
      color: #eee;
      padding: 8px 15px;
      border-radius: 6px;
    }
    
    /* Messages */
    .messages {
      flex: 1;
      overflow-y: auto;
      padding: 30px;
    }
    .message {
      max-width: 70%;
      margin-bottom: 20px;
      padding: 15px 20px;
      border-radius: 12px;
      line-height: 1.5;
    }
    .message.user {
      background: #0f3460;
      margin-left: auto;
      border-bottom-right-radius: 4px;
    }
    .message.assistant {
      background: #16213e;
      border-bottom-left-radius: 4px;
    }
    .message.system {
      background: transparent;
      color: #888;
      font-size: 12px;
      text-align: center;
      max-width: 100%;
    }
    
    /* Input Area */
    .input-area {
      padding: 20px 30px;
      border-top: 1px solid #0f3460;
      background: #16213e;
    }
    .input-container {
      display: flex;
      gap: 15px;
      max-width: 900px;
      margin: 0 auto;
    }
    .input-container input {
      flex: 1;
      background: #1a1a2e;
      border: 1px solid #0f3460;
      color: #eee;
      padding: 15px 20px;
      border-radius: 10px;
      font-size: 14px;
    }
    .input-container input:focus {
      outline: none;
      border-color: #e94560;
    }
    .input-container button {
      background: #e94560;
      color: white;
      border: none;
      padding: 15px 30px;
      border-radius: 10px;
      cursor: pointer;
      font-size: 14px;
    }
    .input-container button:hover {
      background: #ff6b6b;
    }
    .input-container button:disabled {
      background: #555;
      cursor: not-allowed;
    }
    
    /* Typing Indicator */
    .typing {
      display: flex;
      gap: 5px;
      padding: 15px 20px;
    }
    .typing span {
      width: 8px;
      height: 8px;
      background: #888;
      border-radius: 50%;
      animation: bounce 1.4s infinite;
    }
    .typing span:nth-child(2) { animation-delay: 0.2s; }
    .typing span:nth-child(3) { animation-delay: 0.4s; }
    @keyframes bounce {
      0%, 60%, 100% { transform: translateY(0); }
      30% { transform: translateY(-10px); }
    }
  </style>
</head>
<body>
  <aside class="sidebar">
    <div class="logo">🦞 OpenClaw</div>
    <button class="new-chat">+ New Chat</button>
    <div class="history">
      <div class="history-item active">Infrastructure Design Discussion</div>
      <div class="history-item">API Architecture Planning</div>
      <div class="history-item">Docker Setup Help</div>
      <div class="history-item">Gitea CI/CD Configuration</div>
    </div>
    <div class="user-info">
      <p>Logged in as: alfie</p>
      <p>Session: active</p>
    </div>
  </aside>
  
  <main class="main">
    <header class="header">
      <h2>Infrastructure Design Discussion</h2>
      <select class="persona-selector">
        <option value="default">Default Persona</option>
        <option value="professional">Professional</option>
        <option value="witty">Witty & Fun</option>
        <option value="concise">Concise</option>
      </select>
    </header>
    
    <div class="messages">
      <div class="message user">
        Can you help me design the infrastructure for my chatbot system?
      </div>
      
      <div class="message assistant">
        Absolutely! I'd be happy to help you design the infrastructure. Let me outline the key components you'll need:
        <br><br>
        1. <strong>API Gateway</strong> - For routing and load balancing<br>
        2. <strong>Chat Service</strong> - Core message handling<br>
        3. <strong>Persona Engine</strong> - Personality management<br>
        4. <strong>Data Processor</strong> - Memory and context<br>
        5. <strong>Database</strong> - PostgreSQL for persistence<br>
        6. <strong>Cache</strong> - Redis for sessions<br>
        <br>
        Would you like me to create a detailed architecture diagram?
      </div>
      
      <div class="message user">
        Yes please, and include Docker Compose setup too.
      </div>
      
      <div class="typing">
        <span></span><span></span><span></span>
      </div>
    </div>
    
    <div class="input-area">
      <div class="input-container">
        <input type="text" placeholder="Type your message..." disabled>
        <button disabled>Send</button>
      </div>
    </div>
  </main>
  
  <script>
    // Basic interactivity mockup
    const input = document.querySelector('input');
    const sendBtn = document.querySelector('button');
    const typing = document.querySelector('.typing');
    
    input.addEventListener('input', () => {
      sendBtn.disabled = !input.value.trim();
    });
    
    // Simulate message sending
    sendBtn.addEventListener('click', () => {
      // Remove typing indicator, add message, show new typing...
    });
  </script>
</body>
</html>
```

### UI Features Summary

| Feature | Description |
|---------|-------------|
| **Sidebar** | Chat history, new chat button, user info |
| **Persona Selector** | Switch between different personality modes |
| **Message Display** | Distinct styling for user/assistant/system messages |
| **Typing Indicator** | Animated dots while AI is responding |
| **Responsive Design** | Works on desktop and mobile |
| **Dark Theme** | Easy on the eyes for extended use |

---

## 6. Security Considerations for Handling Personal Data

### Data Classification

| Data Type | Classification | Storage | Retention |
|-----------|---------------|---------|-----------|
| User IDs | Internal | PostgreSQL | Indefinite |
| Conversation History | Confidential | PostgreSQL (encrypted) | User-defined |
| API Keys | Secret | Environment variables / Vault | Until rotated |
| Session Tokens | Secret | Redis (encrypted) | 24 hours |
| Personal Preferences | Confidential | PostgreSQL | User-defined |
| System Logs | Internal | File/ELK | 90 days |

### Security Measures

#### 1. Authentication & Authorization

```yaml
# JWT Configuration
- Algorithm: RS256 (asymmetric)
- Access Token TTL: 15 minutes
- Refresh Token TTL: 7 days
- Token rotation on refresh
- Secure cookie flags: HttpOnly, Secure, SameSite=Strict
```

#### 2. Data Encryption

```
At Rest:
- PostgreSQL: AES-256 encryption via pgcrypto
- Sensitive fields: email, preferences, memories
- Database-level TDE (Transparent Data Encryption)

In Transit:
- TLS 1.3 for all external connections
- mTLS between internal services
- Certificate rotation every 90 days
```

#### 3. Network Security

```
- All services on isolated Docker network
- No direct database access from outside
- API Gateway as single entry point
- Rate limiting: 100 req/min per user
- IP allowlisting for admin endpoints
- Fail2ban for brute force protection
```

#### 4. Input Validation & Sanitization

```javascript
// Example validation middleware
const validateInput = (req, res, next) => {
  const schema = Joi.object({
    message: Joi.string().max(4096).required(),
    session_id: Joi.string().uuid().required()
  });
  
  const { error } = schema.validate(req.body);
  if (error) return res.status(400).json({ error: error.message });
  
  // Sanitize to prevent XSS
  req.body.message = sanitizeHtml(req.body.message);
  next();
};
```

#### 5. Audit Logging

```python
# Audit log structure
{
  "timestamp": "2026-02-23T01:06:00Z",
  "user_id": "usr_abc123",
  "action": "message_sent",
  "resource": "conversation:conv_456",
  "ip_address": "192.168.1.100",
  "user_agent": "Telegram Bot API",
  "status": "success"
}
```

#### 6. Secrets Management

```
Development:
- .env files (gitignored)
- Docker secrets

Production:
- HashiCorp Vault or AWS Secrets Manager
- Automatic rotation every 30 days
- No secrets in code or logs
- Access logging for all secret retrievals
```

#### 7. Privacy Compliance (GDPR/CCPA)

- **Right to Access**: API endpoint to export all user data
- **Right to Deletion**: `/api/v1/user/delete` - hard delete all data
- **Data Minimization**: Only store necessary data
- **Consent Management**: Explicit opt-in for data storage
- **Data Portability**: Export in JSON/CSV format

#### 8. Security Headers

```yaml
# Traefik middleware
SecurityHeaders:
  headers:
    customFrameOptionsValue: "DENY"
    customRequestHeaders:
      X-Forwarded-Proto: "https"
    stsSeconds: 31536000
    stsIncludeSubdomains: true
    stsPreload: true
    forceSTSHeader: true
    contentTypeNosniff: true
    browserXssFilter: true
    referrerPolicy: "strict-origin-when-cross-origin"
```

#### 9. Incident Response Plan

```
1. Detection
   - Automated alerts on suspicious activity
   - Log monitoring via ELK stack

2. Containment
   - Immediate token revocation
   - IP blocking
   - Service isolation

3. Eradication
   - Root cause analysis
   - Patch deployment
   - Credential rotation

4. Recovery
   - Service restoration
   - Data integrity verification
   - User notification (if required)

5. Post-Incident
   - Documentation
   - Process improvement
   - Security review
```

### Security Checklist

- [ ] All dependencies scanned for vulnerabilities (npm audit, safety, trivy)
- [ ] Regular penetration testing scheduled
- [ ] Security headers implemented
- [ ] Rate limiting configured
- [ ] Audit logging enabled
- [ ] Backup encryption verified
- [ ] Incident response plan documented
- [ ] Team security training completed
- [ ] Data retention policies implemented
- [ ] Privacy policy published

---

## Appendix: Quick Start Commands

```bash
# Clone and setup
git clone https://git.openclaw.local/alfie/openclaw-orchestrator.git
cd openclaw-orchestrator
cp .env.example .env

# Development
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d

# Production
docker-compose -f docker-compose.yml up -d --build

# View logs
docker-compose logs -f chat-service

# Backup database
docker-compose exec postgres pg_dump -U openclaw openclaw > backup.sql

# Health check
curl -H "Authorization: Bearer $TOKEN" https://chat.openclaw.local/health
```

---

*Document generated by OpenClaw infra-designer subagent*
