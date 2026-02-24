/**
 * Chat Routes - OpenAI-compatible /v1/chat/completions
 */

const express = require('express');
const { v4: uuidv4 } = require('uuid');
const router = express.Router();
const { query } = require('../db/postgres');
const { getSession, setSession } = require('../db/redis');
const { injectPersona } = require('../services/personaClient');
const { generateCompletion, streamCompletion } = require('../services/inferenceClient');

/**
 * POST /v1/chat/completions
 * OpenAI-compatible chat completion endpoint
 */
router.post('/completions', async (req, res) => {
  try {
    const {
      model,
      messages,
      temperature = 0.7,
      max_tokens = 1024,
      stream = false,
      metadata = {},
    } = req.body;

    if (!messages || !Array.isArray(messages) || messages.length === 0) {
      return res.status(400).json({
        error: {
          message: 'messages array is required',
          type: 'invalid_request_error',
        },
      });
    }

    const sessionId = metadata.session_id || uuidv4();
    const personaId = metadata.persona_id || 'default';

    // Get or create session
    let session = await getSession(sessionId);
    if (!session) {
      session = {
        id: sessionId,
        persona_id: personaId,
        created_at: new Date().toISOString(),
      };
      await setSession(sessionId, session);
    }

    // Inject persona into messages
    const enhancedMessages = await injectPersona(messages, session.persona_id);

    // Save user message to database
    const lastUserMessage = messages[messages.length - 1];
    if (lastUserMessage?.role === 'user') {
      await saveMessage(sessionId, lastUserMessage);
    }

    if (stream) {
      // Handle streaming response
      res.setHeader('Content-Type', 'text/event-stream');
      res.setHeader('Cache-Control', 'no-cache');
      res.setHeader('Connection', 'keep-alive');

      const completionId = `chatcmpl-${uuidv4()}`;

      try {
        const { payload } = await generateCompletion(enhancedMessages, {
          temperature,
          max_tokens,
          stream: true,
          model,
        });

        let fullContent = '';

        await streamCompletion(payload, (chunk, done) => {
          if (done) {
            res.write('data: [DONE]\n\n');
            res.end();
            // Save assistant response
            saveMessage(sessionId, { role: 'assistant', content: fullContent });
          } else if (chunk) {
            const content = chunk.choices?.[0]?.delta?.content || '';
            if (content) {
              fullContent += content;
              const sseData = {
                id: completionId,
                object: 'chat.completion.chunk',
                created: Math.floor(Date.now() / 1000),
                model: model || 'openclaw-orchestrator',
                choices: [{
                  index: 0,
                  delta: { content },
                  finish_reason: null,
                }],
              };
              res.write(`data: ${JSON.stringify(sseData)}\n\n`);
            }
          }
        });
      } catch (error) {
        // Send error via SSE
        res.write(`data: ${JSON.stringify({ error: error.message })}\n\n`);
        res.end();
      }
    } else {
      // Handle non-streaming response
      const completion = await generateCompletion(enhancedMessages, {
        temperature,
        max_tokens,
        stream: false,
        model,
      });

      // Save assistant response
      const assistantMessage = completion.choices?.[0]?.message;
      if (assistantMessage) {
        await saveMessage(sessionId, assistantMessage);
      }

      res.json(completion);
    }
  } catch (error) {
    console.error('Chat completion error:', error);
    res.status(500).json({
      error: {
        message: error.message || 'Failed to generate completion',
        type: 'server_error',
      },
    });
  }
});

/**
 * Save message to database
 */
async function saveMessage(sessionId, message) {
  try {
    // Get or create conversation
    const convResult = await query(
      `SELECT id FROM conversations WHERE session_id = $1 LIMIT 1`,
      [sessionId]
    );

    let conversationId;
    if (convResult.rows.length === 0) {
      const newConv = await query(
        `INSERT INTO conversations (session_id) VALUES ($1) RETURNING id`,
        [sessionId]
      );
      conversationId = newConv.rows[0].id;
    } else {
      conversationId = convResult.rows[0].id;
    }

    // Insert message
    await query(
      `INSERT INTO messages (conversation_id, role, content, metadata)
       VALUES ($1, $2, $3, $4)`,
      [conversationId, message.role, message.content, JSON.stringify({})]
    );

    // Update conversation timestamp
    await query(
      `UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = $1`,
      [conversationId]
    );
  } catch (error) {
    console.error('Failed to save message:', error.message);
    // Don't fail the request if DB is unavailable
  }
}

module.exports = router;
