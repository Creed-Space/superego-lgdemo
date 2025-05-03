import { writable } from 'svelte/store';

// User interface
export interface User {
  id: string;
  name: string;
  email: string;
  role: 'admin' | 'user';
  avatar?: string;
}

// Auth state interface
interface AuthState {
  isAuthenticated: boolean;
  user: User | null;
  token: string | null;
  loading: boolean;
  error: string | null;
}

// Initial auth state
const initialState: AuthState = {
  isAuthenticated: false,
  user: null,
  token: null,
  loading: false,
  error: null
};

// Create the auth store
export const authStore = writable<AuthState>(initialState);

// For development/demo purposes, we'll use local storage to persist the auth state
const STORAGE_KEY = 'superego_auth';

// Initialize auth from local storage if available
try {
  const storedAuth = localStorage.getItem(STORAGE_KEY);
  if (storedAuth) {
    const parsedAuth = JSON.parse(storedAuth);
    authStore.set(parsedAuth);
  }
} catch (error) {
  console.error('Failed to restore auth from localStorage:', error);
}

// Auth API URL
const AUTH_API_URL = 'http://localhost:8000/api/auth';

// Handle OAuth redirect
export async function handleOAuthRedirect(params: URLSearchParams): Promise<boolean> {
  const code = params.get('code');
  if (!code) return false;
  
  try {
    authStore.update(state => ({ ...state, loading: true, error: null }));
    const response = await fetch(`${AUTH_API_URL}/oauth/callback`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ code })
    });
    
    if (!response.ok) {
      throw new Error(`OAuth error: ${response.statusText}`);
    }
    
    const data = await response.json();
    
    // Update auth store with user data and token
    authStore.update(state => ({
      ...state,
      isAuthenticated: true,
      user: data.user,
      token: data.token,
      loading: false,
      error: null
    }));
    
    // Save to local storage
    localStorage.setItem(STORAGE_KEY, JSON.stringify({
      isAuthenticated: true,
      user: data.user,
      token: data.token,
      loading: false,
      error: null
    }));
    
    return true;
  } catch (error) {
    console.error('OAuth callback error:', error);
    authStore.update(state => ({ 
      ...state, 
      loading: false, 
      error: error instanceof Error ? error.message : 'Failed to authenticate'
    }));
    return false;
  }
}

// Login with OAuth provider
export function loginWithOAuth(provider: string): void {
  // For a real implementation, this would redirect to the OAuth provider
  // For our demo, we'll simulate the OAuth flow with mock data
  
  // Demo purposes only - simulate OAuth flow
  authStore.update(state => ({ ...state, loading: true, error: null }));
  
  // Simulate API call delay
  setTimeout(() => {
    try {
      // Demo user data
      const demoUser: User = {
        id: `user-${Date.now()}`,
        name: 'Demo User',
        email: 'demo@example.com',
        role: 'user',
        avatar: 'https://ui-avatars.com/api/?name=Demo+User'
      };
      
      // Update auth store
      const updatedState = {
        isAuthenticated: true,
        user: demoUser,
        token: 'demo-token-' + Math.random().toString(36).substring(2),
        loading: false,
        error: null
      };
      
      authStore.update(() => updatedState);
      
      // Save to local storage
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updatedState));
        console.log('Auth state saved to localStorage');
      } catch (storageError) {
        console.error('Failed to save auth to localStorage:', storageError);
      }
    } catch (error) {
      authStore.update(state => ({
        ...state,
        loading: false,
        error: 'Failed to authenticate: ' + (error instanceof Error ? error.message : String(error))
      }));
    }
  }, 1000);
}

// Login as admin (demo only)
export function loginAsAdmin(): void {
  authStore.update(state => ({ ...state, loading: true, error: null }));
  
  // Simulate API call delay
  setTimeout(() => {
    try {
      // Demo admin data
      const adminUser: User = {
        id: `admin-${Date.now()}`,
        name: 'Admin User',
        email: 'admin@example.com',
        role: 'admin',
        avatar: 'https://ui-avatars.com/api/?name=Admin+User'
      };
      
      // Update auth store
      const updatedState = {
        isAuthenticated: true,
        user: adminUser,
        token: 'admin-token-' + Math.random().toString(36).substring(2),
        loading: false,
        error: null
      };
      
      authStore.update(() => updatedState);
      
      // Save to local storage
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updatedState));
        console.log('Admin auth state saved to localStorage');
      } catch (storageError) {
        console.error('Failed to save admin auth to localStorage:', storageError);
      }
    } catch (error) {
      authStore.update(state => ({
        ...state,
        loading: false,
        error: 'Failed to authenticate as admin: ' + (error instanceof Error ? error.message : String(error))
      }));
    }
  }, 1000);
}

// Logout
export function logout(): void {
  // Clear auth store
  authStore.set(initialState);
  
  // Clear local storage
  localStorage.removeItem(STORAGE_KEY);
}

// Check if user is an admin
export function isAdmin(user: User | null): boolean {
  return user?.role === 'admin';
}

// Helper to get current auth state
export function getAuthState(): AuthState {
  let state: AuthState = initialState;
  authStore.subscribe(s => {
    state = s;
  })();
  return state;
} 