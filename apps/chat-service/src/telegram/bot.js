/**
 * Telegram Bot Integration
 * Handles Telegram message forwarding to chat service
 */

const TelegramBot = require('node-telegram-bot-api');
const axios = require('axios');

const TELEGRAM_BOT_TOKEN = process.env.TELEGRAM_BOT_TOKEN;
const CHAT_SERVICE_URL = process.env.CHAT_SERVICE_URL || 'http://localhost:3000';

let bot = null;
const userSessions = new Map();

/**
 * Start the Telegram bot
 */
function start() {
  if (!TELEGRAM_BOT_TOKEN) {
    console.log('Telegram bot not configured (no TELEGRAM_BOT_TOKEN)');
    return;
  }

  try {
    bot = new TelegramBot(TELEGRAM_BOT_TOKEN, { polling: true });
    console.log('Telegram bot initialized');

    // Handle text messages
    bot.on('message', async (msg) => {
      if (!msg.text) return;

      const chatId = msg.chat.id;
      const userId = msg.from.id;
      const text = msg.text;

      // Handle commands
      if (text.startsWith('/')) {
        await handleCommand(chatId, text, userId);
        return;
      }

      // Send typing indicator
      bot.sendChatAction(chatId, 'typing');

      // Get or create session for this user
      let sessionId = userSessions.get(userId);
      if (!sessionId) {
        sessionId = `telegram_${userId}`;
        userSessions.set(userId, sessionId);
      }

      try {
        // Forward to chat service
        const response = await axios.post(
          `${CHAT_SERVICE_URL}/v1/chat/completions`,
          {
            model: 'openclaw-orchestrator',
            messages: [{ role: 'user', content: text }],
            metadata: { session_id: sessionId },
          },
          {
            headers: { 'Content-Type': 'application/json' },
          }
        );

        const reply = response.data.choices?.[0]?.message?.content || 'Sorry, I could not process that.';
        
        // Send response (split if too long)
        await sendLongMessage(chatId, reply);
      } catch (error) {
        console.error('Telegram bot error:', error.message);
        bot.sendMessage(chatId, 'Sorry, I encountered an error. Please try again later.');
      }
    });

    // Handle callback queries (inline buttons)
    bot.on('callback_query', async (callbackQuery) => {
      const action = callbackQuery.data;
      const chatId = callbackQuery.message.chat.id;
      const userId = callbackQuery.from.id;

      if (action.startsWith('persona:')) {
        const personaId = action.split(':')[1];
        let sessionId = userSessions.get(userId);
        if (!sessionId) {
          sessionId = `telegram_${userId}`;
          userSessions.set(userId, sessionId);
        }

        try {
          await axios.post(
            `${CHAT_SERVICE_URL}/v1/persona/switch`,
            { session_id: sessionId, persona_id: personaId },
            { headers: { 'Content-Type': 'application/json' } }
          );

          bot.answerCallbackQuery(callbackQuery.id, {
            text: `Persona switched to ${personaId}`,
          });

          bot.sendMessage(chatId, `✓ Persona switched to *${personaId}*`, {
            parse_mode: 'Markdown',
          });
        } catch (error) {
          bot.answerCallbackQuery(callbackQuery.id, {
            text: 'Failed to switch persona',
          });
        }
      }
    });

  } catch (error) {
    console.error('Failed to start Telegram bot:', error.message);
  }
}

/**
 * Handle Telegram commands
 */
async function handleCommand(chatId, command, userId) {
  const cmd = command.toLowerCase();

  if (cmd === '/start' || cmd === '/help') {
    bot.sendMessage(
      chatId,
      `🦞 *Welcome to OpenClaw Orchestrator!*

I'm your AI assistant. Just send me a message and I'll respond.

*Commands:*
/start - Show this help message
/persona - Change my personality
/clear - Clear conversation history
/status - Show current session status`,
      { parse_mode: 'Markdown' }
    );
  } else if (cmd === '/persona') {
    const keyboard = {
      inline_keyboard: [
        [{ text: '🤖 Default', callback_data: 'persona:default' }],
        [{ text: '💼 Professional', callback_data: 'persona:professional' }],
        [{ text: '😄 Witty', callback_data: 'persona:witty' }],
        [{ text: '📝 Concise', callback_data: 'persona:concise' }],
      ],
    };

    bot.sendMessage(chatId, 'Choose a persona:', {
      reply_markup: keyboard,
    });
  } else if (cmd === '/clear') {
    userSessions.delete(userId);
    bot.sendMessage(chatId, '✓ Conversation history cleared. Starting fresh!');
  } else if (cmd === '/status') {
    const sessionId = userSessions.get(userId);
    bot.sendMessage(
      chatId,
      `*Session Status*
Session ID: \`${sessionId || 'none'}\`
Status: Active`,
      { parse_mode: 'Markdown' }
    );
  } else {
    bot.sendMessage(chatId, `Unknown command: ${command}\nUse /help for available commands.`);
  }
}

/**
 * Send long messages (Telegram has 4096 char limit)
 */
async function sendLongMessage(chatId, text, maxLength = 4000) {
  if (text.length <= maxLength) {
    bot.sendMessage(chatId, text, { parse_mode: 'Markdown' });
    return;
  }

  // Split into chunks
  const chunks = [];
  let start = 0;
  while (start < text.length) {
    let end = Math.min(start + maxLength, text.length);
    
    // Try to split at sentence boundary
    if (end < text.length) {
      const lastPeriod = text.lastIndexOf('.', end);
      const lastNewline = text.lastIndexOf('\n', end);
      const splitPoint = Math.max(lastPeriod, lastNewline);
      if (splitPoint > start) {
        end = splitPoint + 1;
      }
    }

    chunks.push(text.slice(start, end));
    start = end;
  }

  // Send chunks
  for (const chunk of chunks) {
    await bot.sendMessage(chatId, chunk, { parse_mode: 'Markdown' });
  }
}

/**
 * Stop the bot
 */
function stop() {
  if (bot) {
    bot.stopPolling();
    bot = null;
  }
}

module.exports = { start, stop };
