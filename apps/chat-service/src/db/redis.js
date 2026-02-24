/**
 * Redis Connection for Session Management and Caching
 */

const { createClient } = require('redis');

let redisClient = null;
let isInitialized = false;

async function initRedis() {
  if (isInitialized) return;
  
  const redisUrl = process.env.REDIS_URL || 'redis://localhost:6379';
  
  redisClient = createClient({ url: redisUrl });
  
  redisClient.on('error', (err) => {
    console.error('Redis Client Error:', err.message);
  });
  
  redisClient.on('connect', () => {
    console.log('Redis connected');
  });
  
  try {
    await redisClient.connect();
    isInitialized = true;
  } catch (error) {
    console.error('Redis initialization error (will retry):', error.message);
    // Don't fail startup - allow graceful degradation
    isInitialized = true;
  }
}

async function getRedis() {
  return redisClient;
}

async function setSession(sessionId, data, ttlSeconds = 86400) {
  if (!redisClient || !redisClient.isOpen) return false;
  try {
    await redisClient.setEx(
      `session:${sessionId}`,
      ttlSeconds,
      JSON.stringify(data)
    );
    return true;
  } catch (error) {
    console.error('Redis setSession error:', error.message);
    return false;
  }
}

async function getSession(sessionId) {
  if (!redisClient || !redisClient.isOpen) return null;
  try {
    const data = await redisClient.get(`session:${sessionId}`);
    return data ? JSON.parse(data) : null;
  } catch (error) {
    console.error('Redis getSession error:', error.message);
    return null;
  }
}

async function deleteSession(sessionId) {
  if (!redisClient || !redisClient.isOpen) return false;
  try {
    await redisClient.del(`session:${sessionId}`);
    return true;
  } catch (error) {
    console.error('Redis deleteSession error:', error.message);
    return false;
  }
}

async function cacheGet(key) {
  if (!redisClient || !redisClient.isOpen) return null;
  try {
    const data = await redisClient.get(`cache:${key}`);
    return data ? JSON.parse(data) : null;
  } catch (error) {
    console.error('Redis cacheGet error:', error.message);
    return null;
  }
}

async function cacheSet(key, data, ttlSeconds = 3600) {
  if (!redisClient || !redisClient.isOpen) return false;
  try {
    await redisClient.setEx(`cache:${key}`, ttlSeconds, JSON.stringify(data));
    return true;
  } catch (error) {
    console.error('Redis cacheSet error:', error.message);
    return false;
  }
}

module.exports = { 
  initRedis, 
  getRedis, 
  setSession, 
  getSession, 
  deleteSession,
  cacheGet,
  cacheSet
};
