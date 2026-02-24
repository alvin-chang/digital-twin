/**
 * API Endpoint Tests
 * Uses Node.js built-in test runner
 */

const { describe, it, before, after } = require('node:test');
const assert = require('node:assert');
const http = require('http');

const TEST_PORT = 3099;
let server;

// Simple HTTP request helper
function request(path, options = {}) {
  return new Promise((resolve, reject) => {
    const req = http.request({
      hostname: 'localhost',
      port: TEST_PORT,
      path,
      method: options.method || 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
    }, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        try {
          resolve({
            status: res.statusCode,
            headers: res.headers,
            body: data ? JSON.parse(data) : null,
          });
        } catch (e) {
          resolve({
            status: res.statusCode,
            headers: res.headers,
            body: data,
          });
        }
      });
    });
    
    req.on('error', reject);
    
    if (options.body) {
      req.write(JSON.stringify(options.body));
    }
    
    req.end();
  });
}

describe('Chat Service API', () => {
  before(async () => {
    // Set test environment variables
    process.env.PORT = TEST_PORT;
    process.env.DATABASE_URL = 'postgresql://test:test@localhost:5432/test';
    process.env.REDIS_URL = 'redis://localhost:6379';
    process.env.PERSONA_ENGINE_URL = 'http://localhost:3098';
    
    // Start server
    const app = require('../src/index');
    server = app.listen(TEST_PORT);
    
    // Wait for server to start
    await new Promise(resolve => setTimeout(resolve, 500));
  });
  
  after(() => {
    if (server) {
      server.close();
    }
  });
  
  describe('Health Check', () => {
    it('GET /health should return ok status', async () => {
      const res = await request('/health');
      assert.strictEqual(res.status, 200);
      assert.strictEqual(res.body.status, 'ok');
      assert.ok(res.body.timestamp);
    });
  });
  
  describe('Models Endpoint', () => {
    it('GET /v1/models should return list of models', async () => {
      const res = await request('/v1/models');
      assert.strictEqual(res.status, 200);
      assert.strictEqual(res.body.object, 'list');
      assert.ok(Array.isArray(res.body.data));
      assert.ok(res.body.data.length > 0);
      
      const model = res.body.data[0];
      assert.ok(model.id);
      assert.strictEqual(model.object, 'model');
      assert.ok(model.created);
      assert.ok(model.owned_by);
    });
  });
  
  describe('Chat Completions', () => {
    it('POST /v1/chat/completions should reject empty messages', async () => {
      const res = await request('/v1/chat/completions', {
        method: 'POST',
        body: {},
      });
      assert.strictEqual(res.status, 400);
      assert.ok(res.body.error);
      assert.strictEqual(res.body.error.type, 'invalid_request_error');
    });
    
    it('POST /v1/chat/completions should accept valid messages', async () => {
      const res = await request('/v1/chat/completions', {
        method: 'POST',
        body: {
          model: 'openclaw-orchestrator',
          messages: [{ role: 'user', content: 'Hello' }],
          metadata: { session_id: 'test_session_123' },
        },
      });
      
      // Should return 200 or 500 depending on persona-engine availability
      assert.ok([200, 500].includes(res.status));
      
      if (res.status === 200) {
        assert.ok(res.body.id);
        assert.strictEqual(res.body.object, 'chat.completion');
        assert.ok(res.body.choices);
        assert.ok(Array.isArray(res.body.choices));
      }
    });
    
    it('POST /v1/chat/completions with streaming should return SSE', async () => {
      const res = await request('/v1/chat/completions', {
        method: 'POST',
        body: {
          model: 'openclaw-orchestrator',
          messages: [{ role: 'user', content: 'Hello' }],
          stream: true,
          metadata: { session_id: 'test_session_456' },
        },
      });
      
      // Streaming returns text/event-stream
      assert.strictEqual(res.status, 200);
      assert.ok(res.headers['content-type'].includes('text/event-stream'));
    });
  });
  
  describe('Persona Endpoints', () => {
    it('GET /v1/persona/active should return persona for session', async () => {
      const res = await request('/v1/persona/active?session_id=test_session_789');
      assert.strictEqual(res.status, 200);
      assert.ok(res.body.session_id);
      assert.ok(res.body.persona_id);
    });
    
    it('POST /v1/persona/switch should switch persona', async () => {
      const res = await request('/v1/persona/switch', {
        method: 'POST',
        body: {
          session_id: 'test_session_789',
          persona_id: 'professional',
        },
      });
      
      // Should succeed or gracefully degrade
      assert.ok([200, 500].includes(res.status));
      
      if (res.status === 200) {
        assert.strictEqual(res.body.success, true);
        assert.strictEqual(res.body.persona_id, 'professional');
      }
    });
    
    it('POST /v1/persona/switch should reject missing params', async () => {
      const res = await request('/v1/persona/switch', {
        method: 'POST',
        body: {},
      });
      assert.strictEqual(res.status, 400);
      assert.ok(res.body.error);
    });
  });
  
  describe('Memory Endpoints', () => {
    it('POST /v1/memory/search should reject missing session_id', async () => {
      const res = await request('/v1/memory/search', {
        method: 'POST',
        body: { query: 'test' },
      });
      assert.strictEqual(res.status, 400);
      assert.ok(res.body.error);
    });
    
    it('POST /v1/memory/search should reject missing query', async () => {
      const res = await request('/v1/memory/search', {
        method: 'POST',
        body: { session_id: 'test_123' },
      });
      assert.strictEqual(res.status, 400);
      assert.ok(res.body.error);
    });
    
    it('POST /v1/memory/search should return memories', async () => {
      const res = await request('/v1/memory/search', {
        method: 'POST',
        body: {
          session_id: 'test_123',
          query: 'test',
        },
      });
      assert.strictEqual(res.status, 200);
      assert.ok(res.body.memories);
      assert.ok(Array.isArray(res.body.memories));
    });
    
    it('POST /v1/memory/store should store memory', async () => {
      const res = await request('/v1/memory/store', {
        method: 'POST',
        body: {
          session_id: 'test_123',
          content: 'Test memory content',
          type: 'preference',
        },
      });
      
      // Should succeed or fail gracefully
      assert.ok([201, 500].includes(res.status));
      
      if (res.status === 201) {
        assert.strictEqual(res.body.success, true);
        assert.ok(res.body.memory);
        assert.ok(res.body.memory.id);
      }
    });
    
    it('GET /v1/memory/retrieve should return memories', async () => {
      const res = await request('/v1/memory/retrieve?session_id=test_123');
      assert.strictEqual(res.status, 200);
      assert.ok(res.body.memories);
      assert.ok(Array.isArray(res.body.memories));
    });
  });
  
  describe('404 Handler', () => {
    it('should return 404 for unknown routes', async () => {
      const res = await request('/v1/unknown/route');
      assert.strictEqual(res.status, 404);
      assert.ok(res.body.error);
      assert.strictEqual(res.body.error.type, 'not_found_error');
    });
  });
});

console.log('Running API tests...');
