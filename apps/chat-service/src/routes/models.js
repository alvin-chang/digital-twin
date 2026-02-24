/**
 * Models Routes - GET /v1/models
 * Returns available personas as "models"
 */

const express = require('express');
const router = express.Router();
const { getPersonas } = require('../services/personaClient');

/**
 * GET /v1/models
 * List available personas (presented as models for OpenAI compatibility)
 */
router.get('/', async (req, res) => {
  try {
    const personas = await getPersonas();

    const models = personas.map((persona) => ({
      id: persona.id,
      object: 'model',
      created: Math.floor(Date.now() / 1000),
      owned_by: 'openclaw',
      name: persona.name,
      description: persona.description,
    }));

    // Always include the default model
    if (!models.find((m) => m.id === 'openclaw-orchestrator')) {
      models.unshift({
        id: 'openclaw-orchestrator',
        object: 'model',
        created: Math.floor(Date.now() / 1000),
        owned_by: 'openclaw',
        name: 'OpenClaw Orchestrator',
        description: 'Default chatbot model',
      });
    }

    res.json({
      object: 'list',
      data: models,
    });
  } catch (error) {
    console.error('Models list error:', error);
    // Return default models even if persona-engine is down
    res.json({
      object: 'list',
      data: [
        {
          id: 'openclaw-orchestrator',
          object: 'model',
          created: Math.floor(Date.now() / 1000),
          owned_by: 'openclaw',
          name: 'OpenClaw Orchestrator',
          description: 'Default chatbot model',
        },
        {
          id: 'default',
          object: 'model',
          created: Math.floor(Date.now() / 1000),
          owned_by: 'openclaw',
          name: 'Default',
          description: 'Standard assistant persona',
        },
        {
          id: 'professional',
          object: 'model',
          created: Math.floor(Date.now() / 1000),
          owned_by: 'openclaw',
          name: 'Professional',
          description: 'Formal and business-like',
        },
        {
          id: 'witty',
          object: 'model',
          created: Math.floor(Date.now() / 1000),
          owned_by: 'openclaw',
          name: 'Witty',
          description: 'Fun and humorous',
        },
        {
          id: 'concise',
          object: 'model',
          created: Math.floor(Date.now() / 1000),
          owned_by: 'openclaw',
          name: 'Concise',
          description: 'Brief and to the point',
        },
      ],
    });
  }
});

module.exports = router;
