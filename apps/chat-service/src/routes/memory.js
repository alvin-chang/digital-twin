/**
 * Memory Routes - Semantic Memory Storage and Retrieval
 */

const express = require('express');
const router = express.Router();
const { query } = require('../db/postgres');
const { cacheGet, cacheSet } = require('../db/redis');

/**
 * POST /v1/memory/search
 * Search memories by semantic similarity
 */
router.post('/search', async (req, res) => {
  try {
    const { session_id, query: searchQuery, limit = 10 } = req.body;

    if (!session_id) {
      return res.status(400).json({
        error: {
          message: 'session_id is required',
          type: 'invalid_request_error',
        },
      });
    }

    if (!searchQuery) {
      return res.status(400).json({
        error: {
          message: 'query is required',
          type: 'invalid_request_error',
        },
      });
    }

    // Try to get from cache first
    const cacheKey = `memory_search:${session_id}:${searchQuery}`;
    const cached = await cacheGet(cacheKey);
    if (cached) {
      return res.json(cached);
    }

    // Search in database
    // Note: For proper semantic search, you'd use pgvector with embeddings
    // This is a simple text search fallback
    const result = await query(
      `SELECT id, content, type, relevance_score
       FROM memories
       WHERE session_id = $1 
       AND (expires_at IS NULL OR expires_at > NOW())
       AND content ILIKE $2
       ORDER BY created_at DESC
       LIMIT $3`,
      [session_id, `%${searchQuery}%`, limit]
    );

    const memories = result.rows.map((row) => ({
      id: row.id,
      content: row.content,
      type: row.type,
      relevance_score: row.relevance_score || 0.5,
    }));

    const response = { memories };

    // Cache the result
    await cacheSet(cacheKey, response, 300); // 5 minutes

    res.json(response);
  } catch (error) {
    console.error('Memory search error:', error);
    res.json({ memories: [] }); // Graceful degradation
  }
});

/**
 * POST /v1/memory/store
 * Store a new memory
 */
router.post('/store', async (req, res) => {
  try {
    const { session_id, content, type = 'general', ttl_days = 365 } = req.body;

    if (!session_id || !content) {
      return res.status(400).json({
        error: {
          message: 'session_id and content are required',
          type: 'invalid_request_error',
        },
      });
    }

    const expiresAt = ttl_days
      ? `NOW() + INTERVAL '${ttl_days} days'`
      : 'NULL';

    const result = await query(
      `INSERT INTO memories (session_id, content, type, expires_at)
       VALUES ($1, $2, $3, ${expiresAt})
       RETURNING id, created_at`,
      [session_id, content, type]
    );

    const memory = {
      id: result.rows[0].id,
      session_id,
      content,
      type,
      created_at: result.rows[0].created_at,
    };

    res.status(201).json({ success: true, memory });
  } catch (error) {
    console.error('Memory store error:', error);
    res.status(500).json({
      error: {
        message: 'Failed to store memory',
        type: 'server_error',
      },
    });
  }
});

/**
 * GET /v1/memory/retrieve
 * Retrieve memories for a session
 */
router.get('/retrieve', async (req, res) => {
  try {
    const { session_id, query: searchQuery, limit = 10 } = req.query;

    if (!session_id) {
      return res.status(400).json({
        error: {
          message: 'session_id is required',
          type: 'invalid_request_error',
        },
      });
    }

    let result;
    if (searchQuery) {
      result = await query(
        `SELECT id, content, type
         FROM memories
         WHERE session_id = $1 
         AND (expires_at IS NULL OR expires_at > NOW())
         AND content ILIKE $2
         ORDER BY created_at DESC
         LIMIT $3`,
        [session_id, `%${searchQuery}%`, limit]
      );
    } else {
      result = await query(
        `SELECT id, content, type, created_at
         FROM memories
         WHERE session_id = $1 
         AND (expires_at IS NULL OR expires_at > NOW())
         ORDER BY created_at DESC
         LIMIT $2`,
        [session_id, limit]
      );
    }

    const memories = result.rows.map((row) => ({
      id: row.id,
      content: row.content,
      type: row.type,
      created_at: row.created_at,
    }));

    res.json({ memories });
  } catch (error) {
    console.error('Memory retrieve error:', error);
    res.json({ memories: [] }); // Graceful degradation
  }
});

/**
 * DELETE /v1/memory/:id
 * Delete a specific memory
 */
router.delete('/:id', async (req, res) => {
  try {
    const { id } = req.params;

    await query(`DELETE FROM memories WHERE id = $1`, [id]);

    res.json({ success: true });
  } catch (error) {
    console.error('Memory delete error:', error);
    res.status(500).json({
      error: {
        message: 'Failed to delete memory',
        type: 'server_error',
      },
    });
  }
});

module.exports = router;
