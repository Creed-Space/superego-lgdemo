// Default backend URL for development
let backendUrl = 'http://localhost:8000';

// In production, the backend may be at a different URL or relative path
if (import.meta.env.PROD) {
  // Use relative URL in production by default
  backendUrl = '';
  
  // If a specific BACKEND_URL is provided in the environment, use that
  if (import.meta.env.VITE_BACKEND_URL) {
    backendUrl = import.meta.env.VITE_BACKEND_URL;
  }
}

export { backendUrl }; 