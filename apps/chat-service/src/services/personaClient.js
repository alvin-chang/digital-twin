/**
 * Persona Engine HTTP Client
 * Handles communication with the persona-engine service
 */

const axios = require('axios');

const PERSONA_ENGINE_URL = process.env.PERSONA_ENGINE_URL || 'http://localhost:3001';

const personaClient = axios.create({
  baseURL: PERSONA_ENGINE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add response interceptor for error handling
personaClient.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('Persona Engine Error:', error.message);
    return Promise.reject(error);
  }
);

/**
 * Inject persona into messages
 * @param {Array} messages - Array of message objects
 * @param {string} personaId - Persona identifier
 * @returns {Promise<Array>} - Messages with persona injection
 */
async function injectPersona(messages, personaId) {
  try {
    const response = await personaClient.post('/v1/inject', {
      messages,
      persona_id: personaId,
    });
    return response.data.messages || messages;
  } catch (error) {
    // Graceful degradation - return original messages
    console.warn('Persona injection failed, using original messages:', error.message);
    return messages;
  }
}

/**
 * Get available personas
 * @returns {Promise<Array>} - List of available personas
 */
async function getPersonas() {
  try {
    const response = await personaClient.get('/v1/personas');
    return response.data.personas || [];
  } catch (error) {
    // Return default personas if persona-engine is unavailable
    console.warn('Failed to fetch personas, using defaults:', error.message);
    return [
      { id: 'default', name: 'Default', description: 'Standard assistant persona' },
      { id: 'professional', name: 'Professional', description: 'Formal and business-like' },
      { id: 'witty', name: 'Witty', description: 'Fun and humorous' },
      { id: 'concise', name: 'Concise', description: 'Brief and to the point' },
    ];
  }
}

/**
 * Switch active persona for a session
 * @param {string} sessionId - Session identifier
 * @param {string} personaId - New persona identifier
 * @returns {Promise<Object>} - Updated session info
 */
async function switchPersona(sessionId, personaId) {
  try {
    const response = await personaClient.post('/v1/switch', {
      session_id: sessionId,
      persona_id: personaId,
    });
    return response.data;
  } catch (error) {
    // Graceful degradation
    console.warn('Persona switch failed:', error.message);
    return { success: true, persona_id: personaId };
  }
}

/**
 * Get active persona for a session
 * @param {string} sessionId - Session identifier
 * @returns {Promise<string>} - Active persona ID
 */
async function getActivePersona(sessionId) {
  try {
    const response = await personaClient.get(`/v1/active/${sessionId}`);
    return response.data.persona_id || 'default';
  } catch (error) {
    // Default to 'default' persona
    return 'default';
  }
}

/**
 * Format response with persona
 * @param {string} content - Response content
 * @param {string} personaId - Persona identifier
 * @returns {Promise<string>} - Formatted content
 */
async function formatResponse(content, personaId) {
  try {
    const response = await personaClient.post('/v1/format', {
      content,
      persona_id: personaId,
    });
    return response.data.content || content;
  } catch (error) {
    return content;
  }
}

module.exports = {
  injectPersona,
  getPersonas,
  switchPersona,
  getActivePersona,
  formatResponse,
};
