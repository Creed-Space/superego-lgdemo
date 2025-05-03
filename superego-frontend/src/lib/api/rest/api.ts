import { backendUrl } from '../config';

export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  code?: number;
}

/**
 * Generic fetch wrapper for API calls
 */
export async function apiFetch<T = any>(
  endpoint: string, 
  options: RequestInit = {}
): Promise<ApiResponse<T>> {
  const url = `${backendUrl}${endpoint}`;
  
  // Default headers
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {})
  };

  try {
    const response = await fetch(url, {
      ...options,
      headers,
    });

    // Parse the JSON response
    let data;
    try {
      data = await response.json();
    } catch (error) {
      // If the response is not JSON, use the status text
      data = { message: response.statusText };
    }

    if (!response.ok) {
      return {
        success: false,
        error: data.detail || data.message || `API error: ${response.status} ${response.statusText}`,
        code: response.status,
        data
      };
    }

    return {
      success: true,
      data,
    };
  } catch (error) {
    console.error('API request failed:', error);
    return {
      success: false,
      error: error instanceof Error ? error.message : String(error),
    };
  }
}

/**
 * GET request helper
 */
export async function apiGet<T = any>(endpoint: string, params?: Record<string, string>): Promise<ApiResponse<T>> {
  // Add query parameters if provided
  let url = endpoint;
  if (params) {
    const queryParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null) {
        queryParams.append(key, value);
      }
    });
    
    const queryString = queryParams.toString();
    if (queryString) {
      url += `?${queryString}`;
    }
  }
  
  return apiFetch<T>(url, { method: 'GET' });
}

/**
 * POST request helper
 */
export async function apiPost<T = any, D = any>(endpoint: string, data?: D): Promise<ApiResponse<T>> {
  return apiFetch<T>(endpoint, {
    method: 'POST',
    body: data ? JSON.stringify(data) : undefined,
  });
}

/**
 * PUT request helper
 */
export async function apiPut<T = any, D = any>(endpoint: string, data?: D): Promise<ApiResponse<T>> {
  return apiFetch<T>(endpoint, {
    method: 'PUT',
    body: data ? JSON.stringify(data) : undefined,
  });
}

/**
 * DELETE request helper
 */
export async function apiDelete<T = any>(endpoint: string): Promise<ApiResponse<T>> {
  return apiFetch<T>(endpoint, { method: 'DELETE' });
}

/**
 * Get the latest history for a thread
 */
export async function getLatestHistory(threadId: string) {
  const response = await apiGet(`/api/threads/${threadId}/history`);
  if (!response.success) {
    throw new Error(response.error || 'Failed to get thread history');
  }
  return response.data;
} 