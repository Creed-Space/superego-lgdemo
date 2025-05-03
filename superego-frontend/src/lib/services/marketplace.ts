// Types
export interface Constitution {
  id: string;
  title: string;
  description: string;
  content: string;
  author: string;
  tags: string[];
  status?: 'pending' | 'approved' | 'rejected' | string;
  rating?: number;
  created_at: string;
  updated_at: string;
  is_public?: boolean;
  privacy?: string;
  relativePath?: string;
}

export interface MarketplaceResponse {
  items: Constitution[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}

const API_BASE_URL = 'http://localhost:8000/api';

// Fetch all constitutions
export async function fetchConstitutions(): Promise<Constitution[]> {
  try {
    const response = await fetch(`${API_BASE_URL}/marketplace/constitutions`);
    if (!response.ok) {
      throw new Error(`Error fetching constitutions: ${response.statusText}`);
    }
    const data = await response.json();
    
    if (Array.isArray(data)) {
      return data;
    }
    
    if (data.items && Array.isArray(data.items)) {
      return data.items;
    }
    
    return data.constitutions || [];
  } catch (error) {
    console.error('Failed to fetch constitutions:', error);
    return [];
  }
}

// Fetch a single constitution by ID
export async function fetchConstitutionById(id: string): Promise<Constitution | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/marketplace/constitutions/${id}`);
    if (!response.ok) {
      throw new Error(`Error fetching constitution: ${response.statusText}`);
    }
    return await response.json();
  } catch (error) {
    console.error(`Failed to fetch constitution ${id}:`, error);
    return null;
  }
}

// Submit a new constitution
export async function submitConstitution(constitution: Omit<Constitution, 'id' | 'created_at' | 'updated_at' | 'status'>): Promise<Constitution | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/marketplace/constitutions`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(constitution),
    });
    
    if (!response.ok) {
      throw new Error(`Error submitting constitution: ${response.statusText}`);
    }
    
    return await response.json();
  } catch (error) {
    console.error('Failed to submit constitution:', error);
    return null;
  }
}

// Rate a constitution
export async function rateConstitution(id: string, rating: number): Promise<boolean> {
  try {
    const response = await fetch(`${API_BASE_URL}/marketplace/constitutions/${id}/rate`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ rating }),
    });
    
    return response.ok;
  } catch (error) {
    console.error(`Failed to rate constitution ${id}:`, error);
    return false;
  }
} 