const SESSION_ID_PATTERN = /^[a-f0-9]{64}$/;
const LOOPBACK_HOSTS = new Set(['localhost', '127.0.0.1', '[::1]']);

/** Prevent the bearer session token from traversing plaintext networks. */
export function requireSecureApiTransport(url: string): void {
  const parsedUrl = new URL(url, globalThis.location?.origin ?? 'http://localhost');
  const isLoopback = LOOPBACK_HOSTS.has(parsedUrl.hostname);

  if (parsedUrl.protocol !== 'https:' && !(parsedUrl.protocol === 'http:' && isLoopback)) {
    throw new Error('Authenticated API requests require HTTPS or a loopback address.');
  }
}

/**
 * Generates a random session ID
 * @returns A random session ID
 */
export function generateSessionId(): string {
  const randomBytes = new Uint8Array(32);
  globalThis.crypto.getRandomValues(randomBytes);
  return Array.from(randomBytes, (byte) => byte.toString(16).padStart(2, '0')).join('');
}

/**
 * Gets the current session ID from localStorage or generates a new one
 * @returns The current session ID
 */
export function getOrCreateSessionId(): string {
  const storageKey = 'superego-session-id';
  let sessionId = localStorage.getItem(storageKey);
  
  if (!sessionId || !SESSION_ID_PATTERN.test(sessionId)) {
    sessionId = generateSessionId();
    localStorage.setItem(storageKey, sessionId);
  }
  
  return sessionId;
}
