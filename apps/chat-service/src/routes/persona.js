/**
 * Persona Routes - Persona Management
 */

const express = require('express');
const router = express.Router();
const { getSession, setSession } = require('../db/redis');
const { switchPersona, getActivePersona, getPersonas } = require('../services/personaClient');

/**
 * POST /v1/persona/switch
 * Switch the active persona for a session
 */
router.post('/switch', async (req, res) => {
  try {
    const { session_id, persona_id } = req.body;

    if (!session_id || !persona_id) {
      return res.status(400).json({
        error: {
          message: 'session_id and persona_id are required',
          type: 'invalid_request_error',
        },
      });
    }

    // Get available personas to validate
    const personas = await getPersonas();
    const validPersona = personas.find((p) => p.id === persona_id);

    if (!validPersona && persona_id !== 'default') {
      return res.status(400).json({
        error: {
          message: `Invalid persona_id: ${persona_id}`,
          type: 'invalid_request_error',
        },
      });
    }

    // Get or create session
    let session = await getSession(session_id);
    if (!session) {
      session = {
        id: session_id,
        persona_id,
        created_at: new Date().toISOString(),
      };
    } else {
      session.persona_id = persona_id;
    }

    // Update session in Redis
    await setSession(session_id, session);

    // Also notify persona-engine
    await switchPersona(session_id, persona_id);

    res.json({
      success: true,
      session_id,
      persona_id,
      persona_name: validPersona?.name || persona_id,
    });
  } catch (error) {
    console.error('Persona switch error:', error);
    res.status(500).json({
      error: {
        message: 'Failed to switch persona',
        type: 'server_error',
      },
    });
  }
});

/**
 * GET /v1/persona/active
 * Get the active persona for a session
 */
router.get('/active', async (req, res) => {
  try {
    const { session_id } = req.query;

    if (!session_id) {
      return res.status(400).json({
        error: {
          message: 'session_id is required',
          type: 'invalid_request_error',
        },
      });
    }

    // Check Redis first
    const session = await getSession(session_id);
    if (session?.persona_id) {
      return res.json({
        session_id,
        persona_id: session.persona_id,
      });
    }

    // Fall back to persona-engine
    const personaId = await getActivePersona(session_id);

    res.json({
      session_id,
      persona_id: personaId,
    });
  } catch (error) {
    console.error('Get active persona error:', error);
    // Default response
    res.json({
      session_id: req.query.session_id,
      persona_id: 'default',
    });
  }
});

/**
 * GET /v1/persona/list
 * List all available personas
 */
router.get('/list', async (req, res) => {
  try {
    const personas = await getPersonas();
    res.json({ personas });
  } catch (error) {
    console.error('List personas error:', error);
    // Return default personas
    res.json({
      personas: [
        { id: 'default', name: 'Default', description: 'Standard assistant persona' },
        { id: 'professional', name: 'Professional', description: 'Formal and business-like' },
        { id: 'witty', name: 'Witty', description: 'Fun and humorous' },
        { id: 'concise', name: 'Concise', description: 'Brief and to the point' },
      ],
    });
  }
});

module.exports = router;
