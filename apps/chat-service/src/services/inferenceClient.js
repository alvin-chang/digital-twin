/**
 * Inference API Client
 * Handles communication with external LLM providers (DashScope, OpenAI)
 */

const axios = require('axios');

const LLM_PROVIDER = process.env.LLM_PROVIDER || 'dashscope';
const LLM_API_KEY = process.env.LLM_API_KEY || '';
const DASHSCOPE_URL = 'https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation';
const OPENAI_URL = 'https://api.openai.com/v1/chat/completions';

/**
 * Generate completion from LLM
 * @param {Array} messages - Array of message objects
 * @param {Object} options - Generation options
 * @returns {Promise<Object>} - Completion response
 */
async function generateCompletion(messages, options = {}) {
  const {
    temperature = 0.7,
    max_tokens = 1024,
    stream = false,
    model = 'qwen-plus',
  } = options;

  if (LLM_PROVIDER === 'openai') {
    return generateOpenAI(messages, { temperature, max_tokens, stream, model });
  } else {
    return generateDashScope(messages, { temperature, max_tokens, stream, model });
  }
}

/**
 * Generate using DashScope (Aliyun)
 */
async function generateDashScope(messages, options) {
  const { temperature, max_tokens, stream, model } = options;
  
  const payload = {
    model: model || 'qwen-plus',
    input: { messages },
    parameters: {
      temperature,
      max_tokens,
      result_format: 'message',
    },
  };

  if (stream) {
    // For streaming, we'll handle it at the route level
    return { stream: true, payload };
  }

  try {
    const response = await axios.post(DASHSCOPE_URL, payload, {
      headers: {
        'Authorization': `Bearer ${LLM_API_KEY}`,
        'Content-Type': 'application/json',
      },
    });

    const choice = response.data.output.choices[0];
    return {
      id: `chatcmpl-${Date.now()}`,
      object: 'chat.completion',
      created: Math.floor(Date.now() / 1000),
      model: model || 'qwen-plus',
      choices: [{
        index: 0,
        message: choice.message,
        finish_reason: choice.finish_reason || 'stop',
      }],
      usage: response.data.usage,
    };
  } catch (error) {
    console.error('DashScope API error:', error.response?.data || error.message);
    throw new Error('Failed to generate completion');
  }
}

/**
 * Generate using OpenAI
 */
async function generateOpenAI(messages, options) {
  const { temperature, max_tokens, stream, model } = options;

  const payload = {
    model: model || 'gpt-3.5-turbo',
    messages,
    temperature,
    max_tokens,
    stream,
  };

  if (stream) {
    return { stream: true, payload };
  }

  try {
    const response = await axios.post(OPENAI_URL, payload, {
      headers: {
        'Authorization': `Bearer ${LLM_API_KEY}`,
        'Content-Type': 'application/json',
      },
    });

    return response.data;
  } catch (error) {
    console.error('OpenAI API error:', error.response?.data || error.message);
    throw new Error('Failed to generate completion');
  }
}

/**
 * Create streaming response
 * @param {Object} streamPayload - Payload for streaming
 * @param {Function} onChunk - Callback for each chunk
 * @returns {Promise<void>}
 */
async function streamCompletion(streamPayload, onChunk) {
  const url = LLM_PROVIDER === 'openai' ? OPENAI_URL : DASHSCOPE_URL;
  
  const headers = {
    'Authorization': `Bearer ${LLM_API_KEY}`,
    'Content-Type': 'application/json',
  };

  try {
    const response = await axios.post(url, streamPayload, {
      headers,
      responseType: 'stream',
    });

    response.data.on('data', (chunk) => {
      const text = chunk.toString();
      // Parse SSE format
      const lines = text.split('\n').filter(line => line.trim());
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') {
            onChunk(null, true);
          } else {
            try {
              const parsed = JSON.parse(data);
              onChunk(parsed, false);
            } catch (e) {
              // Ignore parse errors
            }
          }
        }
      }
    });

    return new Promise((resolve, reject) => {
      response.data.on('end', () => resolve());
      response.data.on('error', reject);
    });
  } catch (error) {
    console.error('Streaming error:', error.message);
    throw error;
  }
}

module.exports = {
  generateCompletion,
  streamCompletion,
};
