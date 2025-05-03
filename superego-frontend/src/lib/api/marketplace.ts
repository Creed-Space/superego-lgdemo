import { backendUrl } from './config';

export interface MarketplaceItem {
  id: string;
  title: string;
  description: string;
  author: string;
  created_at: string;
  updated_at: string;
  tags: string[];
  privacy: 'private' | 'public' | 'unlisted';
  version: string;
  downloads: number;
  stars: number;
  forks: number;
  content?: string;
  relativePath: string;
}

export interface ConstitutionMetadata {
  id: string;
  title: string;
  description: string;
  author: string;
  created_at: string;
  updated_at: string;
  tags: string[];
  privacy: 'private' | 'public' | 'unlisted';
  version: string;
  relativePath: string;
}

export interface MarketplaceResponse {
  items: MarketplaceItem[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

export interface MarketplaceSearchParams {
  query?: string;
  tags?: string[];
  author?: string;
  sort_by?: string;
  sort_order?: string;
  page?: number;
  per_page?: number;
}

export interface ConstitutionSubmission {
  title: string;
  description: string;
  content: string;
  tags: string[];
  privacy: 'private' | 'public' | 'unlisted';
  author: string;
}

/**
 * Validates an ID to ensure it only contains safe characters
 */
function validateId(id: string): boolean {
  // Only allow alphanumeric characters, hyphens, and underscores
  return /^[a-zA-Z0-9\-_]+$/.test(id);
}

/**
 * Validates a sort field to prevent injection
 */
function validateSortField(field: string): boolean {
  // Only allow alphanumeric characters and underscores for sort fields
  const allowedFields = ['created_at', 'updated_at', 'title', 'author', 'stars', 'downloads', 'forks'];
  return allowedFields.includes(field);
}

/**
 * Validates sort order
 */
function validateSortOrder(order: string): boolean {
  return order === 'asc' || order === 'desc';
}

/**
 * Safely sanitize a string input
 */
function sanitizeString(input: string): string {
  if (!input) return '';
  // Basic sanitization: remove control characters and trim
  return input.replace(/[\x00-\x1F\x7F]/g, '').trim();
}

/**
 * Create a fetch request with timeout
 */
async function fetchWithTimeout(resource: RequestInfo, options: RequestInit = {}, timeout = 10000): Promise<Response> {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeout);
  
  try {
    const response = await fetch(resource, {
      ...options,
      signal: controller.signal
    });
    clearTimeout(id);
    return response;
  } catch (error) {
    clearTimeout(id);
    throw error;
  }
}

/**
 * Fetches constitutions from the marketplace.
 */
export async function fetchMarketplaceItems(
  page: number = 1,
  per_page: number = 20,
  sort_by: string = 'created_at',
  sort_order: string = 'desc'
): Promise<MarketplaceResponse> {
  // Validate parameters
  if (page < 1) page = 1;
  if (per_page < 1 || per_page > 100) per_page = 20;
  if (!validateSortField(sort_by)) sort_by = 'created_at';
  if (!validateSortOrder(sort_order)) sort_order = 'desc';

  const url = new URL(`${backendUrl}/api/marketplace/constitutions`);
  url.searchParams.append('page', page.toString());
  url.searchParams.append('per_page', per_page.toString());
  url.searchParams.append('sort_by', sort_by);
  url.searchParams.append('sort_order', sort_order);

  const response = await fetch(url.toString());
  if (!response.ok) {
    throw new Error(`Failed to fetch marketplace items: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Searches constitutions in the marketplace.
 */
export async function searchMarketplace(params: MarketplaceSearchParams): Promise<MarketplaceResponse> {
  // Sanitize parameters
  const sanitizedParams: MarketplaceSearchParams = {
    query: params.query ? sanitizeString(params.query) : undefined,
    author: params.author ? sanitizeString(params.author) : undefined,
    tags: params.tags ? params.tags.map(tag => sanitizeString(tag)).filter(tag => tag.length > 0) : undefined,
    sort_by: params.sort_by && validateSortField(params.sort_by) ? params.sort_by : 'created_at',
    sort_order: params.sort_order && validateSortOrder(params.sort_order) ? params.sort_order : 'desc',
    page: params.page && params.page > 0 ? params.page : 1,
    per_page: params.per_page && params.per_page > 0 && params.per_page <= 100 ? params.per_page : 20
  };

  const response = await fetch(`${backendUrl}/api/marketplace/search`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(sanitizedParams),
  });

  if (!response.ok) {
    throw new Error(`Failed to search marketplace: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Fetches a specific marketplace item by ID.
 */
export async function fetchMarketplaceItem(id: string): Promise<MarketplaceItem> {
  // Validate ID
  if (!id || !validateId(id)) {
    throw new Error('Invalid marketplace item ID');
  }

  // Using the fetch with timeout
  const response = await fetchWithTimeout(`${backendUrl}/api/marketplace/constitutions/${id}`);
  if (!response.ok) {
    throw new Error(`Failed to fetch marketplace item: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Fetches popular tags from the marketplace.
 */
export async function fetchPopularTags(limit: number = 20): Promise<Array<{name: string, count: number}>> {
  // Validate limit
  if (limit < 1 || limit > 100) limit = 20;
  
  const url = new URL(`${backendUrl}/api/marketplace/tags`);
  url.searchParams.append('limit', limit.toString());
  
  const response = await fetch(url.toString());
  if (!response.ok) {
    throw new Error(`Failed to fetch popular tags: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Fetches constitutions similar to the specified one.
 */
export async function fetchSimilarConstitutions(id: string, limit: number = 5): Promise<MarketplaceItem[]> {
  // Validate ID and limit
  if (!id || !validateId(id)) {
    throw new Error('Invalid constitution ID');
  }
  
  if (limit < 1 || limit > 20) limit = 5;
  
  const url = new URL(`${backendUrl}/api/marketplace/constitutions/${id}/similar`);
  url.searchParams.append('limit', limit.toString());
  
  const response = await fetch(url.toString());
  if (!response.ok) {
    throw new Error(`Failed to fetch similar constitutions: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Submits a new constitution to the marketplace.
 */
export async function submitConstitution(submission: ConstitutionSubmission): Promise<any> {
  // Validate submission
  if (!submission.title || submission.title.trim().length === 0) {
    throw new Error('Title is required');
  }
  
  if (!submission.content || submission.content.trim().length === 0) {
    throw new Error('Content is required');
  }
  
  if (!submission.author || submission.author.trim().length === 0) {
    throw new Error('Author is required');
  }
  
  // Content size limit
  if (submission.content.length > 1000000) {
    throw new Error('Content is too large');
  }
  
  const formData = new FormData();
  formData.append('title', sanitizeString(submission.title));
  formData.append('description', sanitizeString(submission.description));
  formData.append('content', submission.content);
  formData.append('privacy', submission.privacy);
  formData.append('author', sanitizeString(submission.author));
  
  // Convert tags array to FormData, with sanitization
  if (submission.tags && Array.isArray(submission.tags)) {
    submission.tags
      .map(tag => sanitizeString(tag))
      .filter(tag => tag.length > 0 && tag.length <= 30)
      .slice(0, 10) // Limit to 10 tags
      .forEach(tag => formData.append('tags', tag));
  }

  const response = await fetch(`${backendUrl}/api/marketplace/constitutions`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    throw new Error(`Failed to submit constitution: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Stars or unstars a constitution in the marketplace.
 */
export async function starConstitution(id: string, increment: boolean = true): Promise<{id: string, stars: number}> {
  // Validate ID
  if (!id || !validateId(id)) {
    throw new Error('Invalid constitution ID');
  }

  const url = new URL(`${backendUrl}/api/marketplace/constitutions/${id}/star`);
  url.searchParams.append('increment', increment.toString());
  
  const response = await fetchWithTimeout(url.toString(), {
    method: 'POST'
  });
  
  if (!response.ok) {
    throw new Error(`Failed to star constitution: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Increments the download counter for a constitution.
 */
export async function downloadConstitution(id: string): Promise<{id: string, downloads: number}> {
  // Validate ID
  if (!id || !validateId(id)) {
    throw new Error('Invalid constitution ID');
  }

  const response = await fetchWithTimeout(`${backendUrl}/api/marketplace/constitutions/${id}/download`, {
    method: 'POST'
  });
  
  if (!response.ok) {
    throw new Error(`Failed to record download: ${response.statusText}`);
  }

  return await response.json();
}

/**
 * Forks a constitution to create a new one.
 */
export async function forkConstitution(id: string, author: string): Promise<any> {
  // Validate inputs
  if (!id || !validateId(id)) {
    throw new Error('Invalid constitution ID');
  }

  if (!author || author.trim().length === 0) {
    throw new Error('Author name is required');
  }
  
  if (author.trim().length > 50) {
    throw new Error('Author name cannot exceed 50 characters');
  }
  
  // Only allow standard characters in author name
  if (!/^[a-zA-Z0-9\s.,'-]+$/.test(author.trim())) {
    throw new Error('Author name contains invalid characters');
  }

  const formData = new FormData();
  formData.append('author', author.trim());
  
  const response = await fetchWithTimeout(`${backendUrl}/api/marketplace/constitutions/${id}/fork`, {
    method: 'POST',
    body: formData
  });
  
  if (!response.ok) {
    throw new Error(`Failed to fork constitution: ${response.statusText}`);
  }

  return await response.json();
} 