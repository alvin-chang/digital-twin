/**
 * OpenClaw Chat Service
 * OpenAI-compatible API with persona injection and session management
 */

require('dotenv').config();
const express = require('express');
const cors = require('cors');
const path = require('path');
const { v4: uuidv4 } = require('uuid');

const chatRoutes = require('./routes/chat');
const modelsRoutes = require('./routes/models');
const memoryRoutes = require('./routes/memory');
const personaRoutes = require('./routes/persona');
const { initPostgres } = require('./db/postgres');
const { initRedis } = require('./db/redis');
const telegramBot = require('./telegram/bot');

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

// Serve static files
app.use('/static', express.static(path.join(__dirname, '../static')));

// Health check endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// API Routes
app.use('/v1/chat', chatRoutes);
app.use('/v1/models', modelsRoutes);
app.use('/v1/memory', memoryRoutes);
app.use('/v1/persona', personaRoutes);

// Serve Web UI
app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, '../static/index.html'));
});

// 404 handler
app.use((req, res) => {
  res.status(404).json({ error: { message: 'Not found', type: 'not_found_error' } });
});

// Error handler
app.use((err, req, res, next) => {
  console.error('Error:', err.message);
  res.status(500).json({ 
    error: { 
      message: err.message || 'Internal server error', 
      type: 'server_error' 
    } 
  });
});

// Initialize services and start server
async function start() {
  try {
    // Initialize databases
    await initPostgres();
    await initRedis();
    
    // Start Telegram bot if configured
    if (process.env.TELEGRAM_BOT_TOKEN) {
      telegramBot.start();
      console.log('Telegram bot started');
    }
    
    app.listen(PORT, () => {
      console.log(`Chat service running on port ${PORT}`);
      console.log(`Web UI available at http://localhost:${PORT}`);
      console.log(`API available at http://localhost:${PORT}/v1`);
    });
  } catch (error) {
    console.error('Failed to start service:', error);
    process.exit(1);
  }
}

start();

module.exports = app;
