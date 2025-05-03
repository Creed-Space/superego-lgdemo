<script lang="ts">
  import { authStore, loginWithOAuth, loginAsAdmin } from '$lib/services/auth';
  
  export let isOpen: boolean;
  export let onClose: () => void;
  
  let loading: boolean;
  let error: string | null;
  
  // Subscribe to auth store
  authStore.subscribe(state => {
    loading = state.loading;
    error = state.error;
    
    // Close modal on successful login
    if (state.isAuthenticated) {
      onClose();
    }
  });
  
  // Login with Google
  function handleGoogleLogin() {
    loginWithOAuth('google');
  }
  
  // Login with GitHub
  function handleGithubLogin() {
    loginWithOAuth('github');
  }
  
  // Demo admin login (for testing)
  function handleAdminLogin() {
    loginAsAdmin();
  }
  
  // Close modal when clicking outside
  function handleBackdropClick(e: MouseEvent) {
    if (e.target === e.currentTarget) {
      onClose();
    }
  }
</script>

{#if isOpen}
<div class="modal-overlay" onclick={handleBackdropClick}>
  <div class="modal-container">
    <div class="modal-header">
      <h2>Sign In</h2>
      <button class="close-btn" onclick={onClose}>×</button>
    </div>
    
    <div class="modal-content">
      {#if error}
        <div class="error-message">
          {error}
        </div>
      {/if}
      
      <p class="info-text">Sign in to access the Constitutional Marketplace</p>
      
      <div class="login-buttons">
        <button 
          class="oauth-btn google" 
          onclick={handleGoogleLogin} 
          disabled={loading}
        >
          <span class="icon">G</span>
          <span class="text">Continue with Google</span>
        </button>
        
        <button 
          class="oauth-btn github" 
          onclick={handleGithubLogin}
          disabled={loading}
        >
          <span class="icon">GH</span>
          <span class="text">Continue with GitHub</span>
        </button>
        
        <div class="divider">
          <span>Demo Accounts</span>
        </div>
        
        <button 
          class="demo-btn"
          onclick={handleGoogleLogin}
          disabled={loading}
        >
          Login as Regular User
        </button>
        
        <button 
          class="demo-btn admin"
          onclick={handleAdminLogin}
          disabled={loading}
        >
          Login as Administrator
        </button>
      </div>
      
      {#if loading}
        <div class="loading-spinner"></div>
      {/if}
    </div>
  </div>
</div>
{/if}

<style>
  .modal-overlay {
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(0, 0, 0, 0.6);
    display: flex;
    align-items: center;
    justify-content: center;
    z-index: 1000;
    backdrop-filter: blur(3px);
  }
  
  .modal-container {
    background-color: var(--bg-surface);
    border-radius: 8px;
    width: 90%;
    max-width: 400px;
    box-shadow: 0 4px 24px rgba(0, 0, 0, 0.2);
    overflow: hidden;
  }
  
  .modal-header {
    padding: 16px 20px;
    border-bottom: 1px solid var(--input-border);
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .modal-header h2 {
    margin: 0;
    font-size: 1.2rem;
    color: var(--text-primary);
  }
  
  .close-btn {
    background: none;
    border: none;
    font-size: 24px;
    color: var(--text-secondary);
    cursor: pointer;
    width: 32px;
    height: 32px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 50%;
  }
  
  .close-btn:hover {
    background-color: var(--hover-bg);
  }
  
  .modal-content {
    padding: 24px;
    position: relative;
  }
  
  .info-text {
    text-align: center;
    margin-bottom: 24px;
    color: var(--text-secondary);
  }
  
  .login-buttons {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  
  .oauth-btn {
    display: flex;
    align-items: center;
    padding: 10px 16px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background-color: var(--bg-elevated);
    color: var(--text-primary);
    font-size: 0.9rem;
    cursor: pointer;
    transition: all 0.2s;
  }
  
  .oauth-btn:hover:not(:disabled) {
    background-color: var(--hover-bg);
    border-color: var(--primary-light);
  }
  
  .oauth-btn:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
  
  .oauth-btn .icon {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background-color: var(--primary-light);
    display: flex;
    align-items: center;
    justify-content: center;
    margin-right: 12px;
    font-size: 14px;
    font-weight: bold;
  }
  
  .oauth-btn.google .icon {
    background-color: #DB4437;
    color: white;
  }
  
  .oauth-btn.github .icon {
    background-color: #24292e;
    color: white;
  }
  
  .oauth-btn .text {
    flex: 1;
    text-align: center;
  }
  
  .divider {
    display: flex;
    align-items: center;
    margin: 20px 0;
    color: var(--text-secondary);
    font-size: 0.8rem;
  }
  
  .divider::before,
  .divider::after {
    content: "";
    flex: 1;
    height: 1px;
    background-color: var(--input-border);
  }
  
  .divider span {
    padding: 0 12px;
  }
  
  .demo-btn {
    padding: 10px 16px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background-color: var(--bg-elevated);
    color: var(--text-primary);
    cursor: pointer;
    transition: all 0.2s;
  }
  
  .demo-btn:hover:not(:disabled) {
    background-color: var(--hover-bg);
  }
  
  .demo-btn:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
  
  .demo-btn.admin {
    background-color: var(--primary-light);
    color: var(--primary-text);
    border-color: var(--primary);
  }
  
  .demo-btn.admin:hover:not(:disabled) {
    background-color: var(--primary);
    color: white;
  }
  
  .error-message {
    background-color: rgba(244, 67, 54, 0.1);
    color: #f44336;
    padding: 12px;
    border-radius: 4px;
    margin-bottom: 16px;
    font-size: 0.9rem;
  }
  
  .loading-spinner {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(255, 255, 255, 0.6);
    display: flex;
    align-items: center;
    justify-content: center;
  }
  
  .loading-spinner::after {
    content: "";
    width: 32px;
    height: 32px;
    border: 3px solid var(--primary-light);
    border-top-color: var(--primary);
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }
  
  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
</style> 