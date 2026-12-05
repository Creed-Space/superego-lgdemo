import { writable } from 'svelte/store';

// Create a writable store for the API key that is not persisted
export const apiKeyStore = writable<string>('');

// Helper functions to work with the API key
export function setApiKey(key: string): void {
  apiKeyStore.set(key);
}

export function clearApiKey(): void {
  apiKeyStore.set('');
}

// Export a derived store that just indicates if an API key is set
export function hasApiKey(): boolean {
  let hasKey = false;
  apiKeyStore.subscribe(key => {
    hasKey = key.trim().length > 0;
  })();
  return hasKey;
}

export function getApiKey(): string {
  let apiKey = '';
  apiKeyStore.subscribe(key => {
    apiKey = key;
  })();
  return apiKey;
}
