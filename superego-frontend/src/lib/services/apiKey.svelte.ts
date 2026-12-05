import { logExecution } from '../utils/utils';
import { activeStore } from '$lib/state/active.svelte';
import { getApiKey } from '$lib/state/apiKey.svelte';
import { getOrCreateSessionId, requireSecureApiTransport } from '$lib/utils/crypto';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

/**
 * Sends the API key over HTTPS, or plain HTTP only for loopback development.
 * @returns A promise that resolves to a success message or rejects with an error
 */
export async function sendApiKeyToBackend(): Promise<{ status: string; message: string }> {
  return logExecution('Send API key to backend', async () => {
    activeStore.clearGlobalError();
    
    const apiKey = getApiKey();
    const sessionId = getOrCreateSessionId();
    const endpoint = `${BASE_URL}/key/set`;
    requireSecureApiTransport(endpoint);
    
    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Session-ID': sessionId,
        },
        body: JSON.stringify({ api_key: apiKey }),
      });
      
      // Always parse the response, even if it's not "ok"
      const result = await response.json();
      
      // Check if the response indicates we need an API key
      if (result.status === "needs_key") {
        activeStore.setGlobalError(result.message || "Please enter your API key");
        throw new Error(result.message || "API key is required");
      }
      
      // Check for other error responses
      if (!response.ok) {
        let errorMsg = `HTTP error! Status: ${response.status}`;
        if (result.detail || result.message) {
          errorMsg += ` - ${result.detail || result.message}`;
        }
        activeStore.setGlobalError(errorMsg);
        throw new Error(errorMsg);
      }
      
      return result;
    } catch (error) {
      console.error('Error sending API key to backend:', error);
      const errorMsg = error instanceof Error ? error.message : String(error);
      activeStore.setGlobalError(errorMsg || 'An unknown error occurred while sending API key');
      throw error;
    }
  });
}

export async function checkApiKeyStatus(): Promise<{
  status: string;
  message: string;
  has_key: boolean;
  ready: boolean;
}> {
  const sessionId = getOrCreateSessionId();
  const endpoint = `${BASE_URL}/key/check`;
  requireSecureApiTransport(endpoint);
  const response = await fetch(endpoint, {
    headers: { 'X-Session-ID': sessionId },
  });
  if (!response.ok) {
    throw new Error(`API key status check failed with status ${response.status}`);
  }
  return response.json();
}

export async function clearApiKeyFromBackend(): Promise<void> {
  const sessionId = getOrCreateSessionId();
  const endpoint = `${BASE_URL}/key`;
  requireSecureApiTransport(endpoint);
  const response = await fetch(endpoint, {
    method: 'DELETE',
    headers: { 'X-Session-ID': sessionId },
  });
  if (!response.ok) {
    throw new Error(`API key clear failed with status ${response.status}`);
  }
}
