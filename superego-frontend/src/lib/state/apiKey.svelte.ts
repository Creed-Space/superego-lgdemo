import { writable } from 'svelte/store';
import { encryptApiKey } from '../utils/crypto';

// localStorage key for storing the encrypted API key
const STORAGE_KEY = 'superego-encrypted-api-key';

// Create a writable store for the API key that is not persisted (for security reasons)
export const apiKeyStore = writable<string>('');

// Create a writable store for the encrypted API key
// Initialize from localStorage if available
let initialEncryptedKey = '';
if (typeof window !== 'undefined') {
  try {
    initialEncryptedKey = localStorage.getItem(STORAGE_KEY) || '';
    console.log('[apiKey.svelte.ts] Loaded encrypted API key from localStorage, length:', 
      initialEncryptedKey ? initialEncryptedKey.length : 0);
  } catch (e) {
    console.error('[apiKey.svelte.ts] Error reading from localStorage:', e);
  }
}
export const encryptedApiKeyStore = writable<string>(initialEncryptedKey);

// Helper functions to work with the API key
export function setApiKey(key: string): void {
  console.log('[apiKey.svelte.ts] Setting API key, length:', key ? key.length : 0);
  apiKeyStore.set(key);
  
  // When the API key is set, also update the encrypted version
  if (key) {
    const encrypted = encryptApiKey(key);
    console.log('[apiKey.svelte.ts] Encrypted API key, length:', encrypted ? encrypted.length : 0);
    encryptedApiKeyStore.set(encrypted);
    
    // Store encrypted key in localStorage (only if in browser)
    if (typeof window !== 'undefined') {
      try {
        localStorage.setItem(STORAGE_KEY, encrypted);
        console.log('[apiKey.svelte.ts] Saved encrypted API key to localStorage');
      } catch (e) {
        console.error('[apiKey.svelte.ts] Error writing to localStorage:', e);
      }
    }
  } else {
    console.log('[apiKey.svelte.ts] Clearing encrypted API key');
    encryptedApiKeyStore.set('');
    
    // Remove from localStorage
    if (typeof window !== 'undefined') {
      try {
        localStorage.removeItem(STORAGE_KEY);
        console.log('[apiKey.svelte.ts] Removed encrypted API key from localStorage');
      } catch (e) {
        console.error('[apiKey.svelte.ts] Error removing from localStorage:', e);
      }
    }
  }
}

export function clearApiKey(): void {
  apiKeyStore.set('');
  encryptedApiKeyStore.set('');
  
  // Remove from localStorage
  if (typeof window !== 'undefined') {
    try {
      localStorage.removeItem(STORAGE_KEY);
      console.log('[apiKey.svelte.ts] Removed encrypted API key from localStorage');
    } catch (e) {
      console.error('[apiKey.svelte.ts] Error removing from localStorage:', e);
    }
  }
}

// Export a derived store that just indicates if an API key is set
export function hasApiKey(): boolean {
  let hasKey = false;
  apiKeyStore.subscribe(key => {
    hasKey = key.trim().length > 0;
  })();
  return hasKey;
}

// Get the current encrypted API key value
export function getEncryptedApiKey(): string {
  let encryptedKey = '';
  encryptedApiKeyStore.subscribe(key => {
    encryptedKey = key;
  })();
  console.log('[apiKey.svelte.ts] Getting encrypted API key, length:', encryptedKey ? encryptedKey.length : 0);
  return encryptedKey;
}
