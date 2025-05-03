<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { checkContentSafety } from '$lib/api/safety';
  import { debounce } from '$lib/utils/helpers';
  
  export let content: string = '';
  export let autoCheck: boolean = true;
  
  const dispatch = createEventDispatcher();
  
  let isLoading = false;
  let isPassing = true;
  let violations: string[] = [];
  let error: string | null = null;
  let lastCheckedContent = '';
  
  // Debounced content check function to avoid too many API calls
  const debouncedCheck = debounce(async (textToCheck: string) => {
    if (!textToCheck.trim() || textToCheck === lastCheckedContent) {
      return;
    }
    
    await checkContent(textToCheck);
  }, 1000);
  
  // Watch for content changes and trigger check if autoCheck is enabled
  $: if (content && autoCheck) {
    debouncedCheck(content);
  }
  
  // Main function to check content
  async function checkContent(textToCheck: string = content) {
    if (!textToCheck.trim()) {
      resetState();
      return;
    }
    
    try {
      isLoading = true;
      error = null;
      
      const result = await checkContentSafety(textToCheck);
      
      lastCheckedContent = textToCheck;
      isPassing = result.safe;
      violations = result.violations || [];
      
      // Dispatch the result to parent component
      dispatch('checkComplete', {
        isPassing,
        isLoading: false,
        violations,
        error: null
      });
    } catch (err) {
      console.error('Error checking content safety:', err);
      error = err instanceof Error ? err.message : 'Failed to check content safety';
      isPassing = false;
      
      dispatch('checkComplete', {
        isPassing: false,
        isLoading: false,
        violations: [],
        error
      });
    } finally {
      isLoading = false;
    }
  }
  
  function resetState() {
    isLoading = false;
    isPassing = true;
    violations = [];
    error = null;
    
    dispatch('checkComplete', {
      isPassing: true,
      isLoading: false,
      violations: [],
      error: null
    });
  }
  
  // Check content on mount if available and autoCheck is enabled
  onMount(() => {
    if (content && autoCheck) {
      checkContent();
    }
  });
</script>

<div class="safety-checker">
  {#if isLoading}
    <div class="checking">
      <div class="spinner"></div>
      <span>Checking content safety...</span>
    </div>
  {:else if error}
    <div class="error">
      <span class="icon">⚠️</span>
      <span>Error: {error}</span>
      <button on:click={() => checkContent()} disabled={isLoading}>
        Try Again
      </button>
    </div>
  {:else if content.trim() && !isPassing}
    <div class="violations">
      <h4>Safety Check Failed</h4>
      <p>The following issues were detected:</p>
      <ul>
        {#each violations as violation}
          <li>{violation}</li>
        {/each}
        {#if violations.length === 0}
          <li>Content violates safety guidelines</li>
        {/if}
      </ul>
      <button on:click={() => checkContent()} disabled={isLoading}>
        Check Again
      </button>
    </div>
  {:else if content.trim()}
    <div class="passed">
      <span class="icon">✅</span>
      <span>Content passes safety check</span>
    </div>
  {/if}
  
  {#if !autoCheck}
    <div class="manual-check">
      <button 
        on:click={() => checkContent()} 
        disabled={isLoading || !content.trim()}>
        {isLoading ? 'Checking...' : 'Check Content Safety'}
      </button>
    </div>
  {/if}
</div>

<style>
  .safety-checker {
    margin: 1rem 0;
    padding: 1rem;
    border-radius: 4px;
    background-color: #f9f9f9;
  }
  
  .checking, .passed, .violations, .error {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem;
    border-radius: 4px;
  }
  
  .checking {
    background-color: #f0f8ff;
  }
  
  .passed {
    background-color: #f0fff0;
    color: #2e7d32;
  }
  
  .violations {
    background-color: #fff0f0;
    color: #c62828;
    flex-direction: column;
    align-items: flex-start;
  }
  
  .violations h4 {
    margin: 0 0 0.5rem 0;
  }
  
  .violations ul {
    margin: 0.5rem 0;
    padding-left: 1.5rem;
  }
  
  .error {
    background-color: #fff3e0;
    color: #e65100;
  }
  
  .spinner {
    width: 16px;
    height: 16px;
    border: 2px solid #ccc;
    border-top-color: #3498db;
    border-radius: 50%;
    animation: spin 1s infinite linear;
  }
  
  .icon {
    font-size: 1.2rem;
  }
  
  button {
    padding: 0.4rem 0.8rem;
    border: none;
    border-radius: 4px;
    background-color: #2196f3;
    color: white;
    cursor: pointer;
    font-size: 0.9rem;
    margin-top: 0.5rem;
  }
  
  button:hover {
    background-color: #0d8aee;
  }
  
  button:disabled {
    background-color: #cccccc;
    cursor: not-allowed;
  }
  
  .manual-check {
    margin-top: 1rem;
    text-align: right;
  }
  
  @keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
</style> 