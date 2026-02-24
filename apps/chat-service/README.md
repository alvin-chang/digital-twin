# OpenClaw Chat Service

Node.js + Express service providing an OpenAI-compatible API for the OpenClaw Orchestrator chatbot system.

## Features

- **OpenAI-Compatible API** - Drop-in replacement for OpenAI API
- **SSE Streaming** - Server-sent events for real-time responses
- **Persona Management** - Switch between different personality modes
- **Session Management** - Redis-backed session storage
- **Persistent History** - PostgreSQL conversation storage
- **Semantic Memory** - Store and retrieve conversation memories
- **Telegram Bot** - Built-in Telegram integration
- **Web UI** - Responsive single-page application (vanilla JS)

## Quick Start

### Development

```bash
# Install dependencies
npm install

# Start with hot-reloading
npm run dev

# Or start normally
npm start
```

### Docker

```bash
# Build image
docker build -t openclaw/chat-service:latest .

# Run container
docker run -p 3000:3000 \
  -e DATABASE_URL=postgresql://user:pass@host:5432/db \
  -e REDIS_URL=redis://localhost:6379 \
  openclaw/chat-service:latest
```

### Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f chat-service
```

## API Reference

### Base URL
```
http://localhost:3000/v1
```

### Authentication
Currently open for development. Add JWT middleware for production.

### Endpoints

#### POST /v1/chat/completions

Generate a chat completion.

```bash
curl -X POST http://localhost:3000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openclaw-orchestrator",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": false,
    "metadata": {"session_id": "abc123"}
  }'
```

**Streaming:**

```bash
curl -X POST http://localhost:3000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "openclaw-orchestrator",
    "messages": [{"role": "user", "content": "Hello!"}],
    "stream": true
  }'
```

#### GET /v1/models

List available personas (presented as models).

```bash
curl http://localhost:3000/v1/models
```

#### POST /v1/memory/search

Search conversation memories.

```bash
curl -X POST http://localhost:3000/v1/memory/search \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc123",
    "query": "preferences"
  }'
```

#### POST /v1/memory/store

Store a new memory.

```bash
curl -X POST http://localhost:3000/v1/memory/store \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc123",
    "content": "User prefers dark mode",
    "type": "preference"
  }'
```

#### POST /v1/persona/switch

Switch active persona for a session.

```bash
curl -X POST http://localhost:3000/v1/persona/switch \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc123",
    "persona_id": "professional"
  }'
```

#### GET /v1/persona/active

Get active persona for a session.

```bash
curl "http://localhost:3000/v1/persona/active?session_id=abc123"
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PORT` | Server port | `3000` |
| `DATABASE_URL` | PostgreSQL connection string | `postgresql://openclaw:secret@localhost:5432/openclaw` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379` |
| `PERSONA_ENGINE_URL` | Persona engine service URL | `http://localhost:3001` |
| `LLM_PROVIDER` | LLM provider (`dashscope` or `openai`) | `dashscope` |
| `LLM_API_KEY` | API key for LLM provider | - |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token (optional) | - |
| `CHAT_SERVICE_URL` | Self URL for Telegram bot | `http://localhost:3000` |

### Example `.env`

```env
PORT=3000
DATABASE_URL=postgresql://openclaw:secret@localhost:5432/openclaw
REDIS_URL=redis://localhost:6379
PERSONA_ENGINE_URL=http://localhost:3001
LLM_PROVIDER=dashscope
LLM_API_KEY=your-api-key-here
TELEGRAM_BOT_TOKEN=your-telegram-token
```

## Web UI

Access the web interface at `http://localhost:3000`

Features:
- Dark theme sidebar layout
- Persona selector dropdown
- Real-time streaming responses
- Typing indicators
- Chat history (localStorage)
- Mobile-responsive design
- No JavaScript frameworks required

## Telegram Bot

Enable Telegram integration by setting `TELEGRAM_BOT_TOKEN`:

```bash
export TELEGRAM_BOT_TOKEN="your-bot-token"
npm start
```

### Bot Commands

- `/start` - Show welcome message
- `/help` - Show help
- `/persona` - Change personality
- `/clear` - Clear conversation
- `/status` - Show session status

## Testing

```bash
# Run tests
npm test

# Run with coverage
npm test -- --coverage
```

## Project Structure

```
apps/chat-service/
├── src/
│   ├── index.js          # Main entry point
│   ├── routes/
│   │   ├── chat.js       # Chat completions
│   │   ├── models.js     # Models list
│   │   ├── memory.js     # Memory operations
│   │   └── persona.js    # Persona management
│   ├── services/
│   │   ├── personaClient.js  # Persona engine client
│   │   └── inferenceClient.js # LLM API client
│   ├── db/
│   │   ├── postgres.js   # PostgreSQL connection
│   │   └── redis.js      # Redis connection
│   └── telegram/
│       └── bot.js        # Telegram bot integration
├── static/
│   └── index.html        # Web UI
├── tests/
│   └── api.test.js       # API tests
├── Dockerfile
├── Dockerfile.dev
├── package.json
└── README.md
```

## Graceful Degradation

The service is designed to degrade gracefully when dependencies are unavailable:

- **Persona Engine Down**: Uses default personas, skips persona injection
- **PostgreSQL Down**: Continues operating without persistent history
- **Redis Down**: Uses in-memory sessions (non-persistent)
- **LLM API Down**: Returns appropriate error responses

## Production Deployment

### Security Checklist

- [ ] Enable JWT authentication
- [ ] Set up HTTPS/TLS termination
- [ ] Configure rate limiting
- [ ] Enable audit logging
- [ ] Set up monitoring and alerts
- [ ] Configure backup strategy
- [ ] Review and rotate secrets

### Docker Compose Production

```yaml
services:
  chat-service:
    build: ./apps/chat-service
    environment:
      - NODE_ENV=production
      - DATABASE_URL=postgresql://openclaw:secret@postgres:5432/openclaw
      - REDIS_URL=redis://redis:6379
      - PERSONA_ENGINE_URL=http://persona-engine:3001
    depends_on:
      - postgres
      - redis
      - persona-engine
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.chat.rule=Host(`chat.openclaw.local`)"
```

## License

MIT
