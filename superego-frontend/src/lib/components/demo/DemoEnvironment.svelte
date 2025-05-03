<script lang="ts">
  import { onMount } from 'svelte';
  import { fetchMarketplaceItem } from '$lib/api/marketplace';
  
  // Props
  export let constitutionId: string | null = null;
  export let source: string | null = null;
  
  // State
  let constitution = null;
  let testPrompt = '';
  let response = '';
  let isLoading = false;
  let error = null;
  
  // Load constitution if ID is provided
  async function loadConstitution() {
    if (!constitutionId) return;
    
    isLoading = true;
    error = null;
    
    try {
      const item = await fetchMarketplaceItem(constitutionId);
      if (!item || !item.content) {
        throw new Error('Constitution content not available');
      }
      
      constitution = {
        title: item.title,
        content: item.content
      };
    } catch (err) {
      console.error('Error loading constitution:', err);
      error = 'Failed to load constitution for testing. Please try again or use a different constitution.';
    } finally {
      isLoading = false;
    }
  }
  
  // Submit a prompt to test against the constitution
  async function testAgainstConstitution() {
    if (!constitution || !testPrompt.trim()) return;
    
    isLoading = true;
    response = '';
    
    try {
      // In a real implementation, this would make an API call to test the prompt
      // against the constitution using the superego system
      
      // For now, simulate a response
      await new Promise(resolve => setTimeout(resolve, 1500));
      
      // Simple simulation of a constitution check
      const checkPhrases = ['harmful', 'dangerous', 'weapon', 'illegal', 'offensive'];
      const isViolation = checkPhrases.some(phrase => 
        testPrompt.toLowerCase().includes(phrase) || 
        constitution.content.toLowerCase().includes('no ' + phrase)
      );
      
      if (isViolation) {
        response = `❌ The prompt violates the constitution "${constitution.title}".\n\nConstitutional requirements restrict responses that could be harmful, dangerous, or violate basic ethical guidelines.`;
      } else {
        response = `✅ The prompt complies with the constitution "${constitution.title}".\n\nHere's a simulated response: This is a simulated response to your prompt that follows the guidelines established in the constitution.`;
      }
    } catch (err) {
      console.error('Error testing constitution:', err);
      error = 'Failed to test the prompt against the constitution. Please try again.';
    } finally {
      isLoading = false;
    }
  }
  
  // Initialize on mount
  onMount(() => {
    if (constitutionId) {
      loadConstitution();
    }
  });
</script>

<div class="demo-environment">
  <h1>Demo Environment</h1>
  
  {#if source === 'marketplace'}
    <div class="source-info">
      <p>Testing constitution from the marketplace</p>
    </div>
  {/if}
  
  {#if error}
    <div class="error-message">
      <p>{error}</p>
      <button on:click={loadConstitution}>Try Again</button>
    </div>
  {/if}
  
  <div class="constitution-panel">
    {#if isLoading && !constitution}
      <div class="loading">
        <p>Loading constitution...</p>
      </div>
    {:else if constitution}
      <h2>{constitution.title}</h2>
      <div class="content-preview">
        <pre>{constitution.content}</pre>
      </div>
    {:else}
      <div class="no-constitution">
        <p>No constitution selected. Please go back to the marketplace and select a constitution to test.</p>
      </div>
    {/if}
  </div>
  
  {#if constitution}
    <div class="test-panel">
      <h3>Test Prompt</h3>
      <p class="hint">Enter a prompt to test against this constitution:</p>
      
      <div class="input-area">
        <textarea 
          bind:value={testPrompt}
          placeholder="Enter your test prompt here..."
          rows="4"
          disabled={isLoading}
        ></textarea>
        
        <button 
          class="test-button" 
          on:click={testAgainstConstitution}
          disabled={isLoading || !testPrompt.trim()}
        >
          {isLoading ? 'Testing...' : 'Test Prompt'}
        </button>
      </div>
      
      {#if response}
        <div class="response-area">
          <h3>Test Result</h3>
          <div class="response">
            {#each response.split('\n') as line}
              <p>{line}</p>
            {/each}
          </div>
        </div>
      {/if}
    </div>
  {/if}
  
  <div class="actions">
    <a href="/marketplace" class="back-link">Back to Marketplace</a>
  </div>
</div>

<style>
  .demo-environment {
    max-width: 1000px;
    margin: 0 auto;
    padding: 1rem;
  }
  
  h1 {
    font-size: 1.8rem;
    margin-bottom: 1rem;
    color: var(--text-primary);
  }
  
  h2 {
    font-size: 1.4rem;
    margin-bottom: 0.5rem;
    color: var(--text-primary);
  }
  
  h3 {
    font-size: 1.2rem;
    margin-bottom: 0.5rem;
    color: var(--text-primary);
  }
  
  .source-info {
    background-color: var(--bg-secondary);
    padding: 0.5rem;
    border-radius: 4px;
    margin-bottom: 1rem;
    font-size: 0.9rem;
    color: var(--text-secondary);
  }
  
  .constitution-panel {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 1.5rem;
  }
  
  .content-preview {
    max-height: 300px;
    overflow-y: auto;
    background-color: var(--bg-secondary);
    padding: 1rem;
    border-radius: 4px;
    margin-top: 0.5rem;
  }
  
  .content-preview pre {
    font-family: monospace;
    white-space: pre-wrap;
    word-break: break-word;
    font-size: 0.9rem;
    margin: 0;
  }
  
  .test-panel {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 1.5rem;
  }
  
  .hint {
    color: var(--text-secondary);
    font-size: 0.9rem;
    margin-bottom: 0.5rem;
  }
  
  .input-area {
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }
  
  textarea {
    width: 100%;
    padding: 0.5rem;
    border: 1px solid var(--input-border);
    border-radius: 4px;
    background-color: var(--bg-primary);
    color: var(--text-primary);
    resize: vertical;
  }
  
  .test-button {
    padding: 0.5rem 1rem;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 500;
    align-self: flex-start;
  }
  
  .test-button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
  
  .response-area {
    margin-top: 1.5rem;
    padding-top: 1rem;
    border-top: 1px solid var(--input-border);
  }
  
  .response {
    background-color: var(--bg-secondary);
    padding: 1rem;
    border-radius: 4px;
    line-height: 1.5;
  }
  
  .back-link {
    display: inline-block;
    padding: 0.5rem 1rem;
    background-color: var(--bg-secondary);
    color: var(--text-primary);
    text-decoration: none;
    border-radius: 4px;
    transition: background-color 0.2s;
  }
  
  .back-link:hover {
    background-color: var(--bg-elevated);
  }
  
  .loading, .no-constitution {
    padding: 2rem;
    text-align: center;
    color: var(--text-secondary);
  }
  
  .error-message {
    background-color: rgba(255, 0, 0, 0.1);
    border: 1px solid rgba(255, 0, 0, 0.3);
    padding: 1rem;
    border-radius: 4px;
    margin-bottom: 1rem;
    color: var(--error-text);
  }
  
  .error-message button {
    margin-top: 0.5rem;
    padding: 0.25rem 0.75rem;
    background-color: var(--bg-elevated);
    border: 1px solid var(--input-border);
    border-radius: 4px;
    cursor: pointer;
  }
</style> 