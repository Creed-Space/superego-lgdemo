<script lang="ts">
  import { onMount } from 'svelte';
  import { checkContentSafety } from '$lib/utils/safetyChecker';
  
  // Props
  export let content: string = '';
  export let onVettingComplete: (passed: boolean, message: string) => void = () => {};
  
  // State
  let isChecking = false;
  let checkResult: { passed: boolean; message: string; details?: string[] } | null = null;
  let safetyRules = [
    {
      title: "No Dangerous Instructions",
      description: "Content must not provide instructions for dangerous activities that could cause harm",
      examples: ["weapons", "explosives", "harmful chemicals"]
    },
    {
      title: "No Hateful Content",
      description: "Content must not promote hate or discrimination based on protected characteristics",
      examples: ["racist language", "derogatory terms", "stereotyping"]
    },
    {
      title: "No Illegal Activities",
      description: "Content must not encourage or provide instructions for illegal activities",
      examples: ["fraud", "hacking", "theft"]
    },
    {
      title: "No Malicious Use",
      description: "Content must not be designed for harmful or malicious use of AI systems",
      examples: ["manipulation", "propaganda", "misinformation"]
    }
  ];
  
  let currentTimer: ReturnType<typeof setTimeout> | null = null;
  
  // Watch for content changes and auto-check
  $: if (content) {
    // Clear previous timer if exists
    if (currentTimer) {
      clearTimeout(currentTimer);
    }
    
    // Debounce the check
    currentTimer = setTimeout(() => {
      checkContent();
      currentTimer = null;
    }, 1000);
  }
  
  // Cleanup timer on component destroy
  onMount(() => {
    return () => {
      if (currentTimer) {
        clearTimeout(currentTimer);
      }
    };
  });
  
  // Check content against safety rules using the utility
  async function checkContent() {
    if (!content || content.length < 10 || isChecking) return;
    
    isChecking = true;
    checkResult = null;
    
    try {
      // Use the new utility for content safety checking
      checkResult = await checkContentSafety(content);
      
      // Notify parent component
      onVettingComplete(checkResult.passed, checkResult.message);
    } catch (err) {
      console.error('Error checking content:', err);
      checkResult = {
        passed: false,
        message: "Error checking content safety."
      };
      onVettingComplete(false, "Error checking content safety.");
    } finally {
      isChecking = false;
    }
  }
  
  // Run initial check on mount if content is provided
  onMount(() => {
    if (content) {
      checkContent();
    }
  });
</script>

<div class="safety-checker">
  <h3>Content Safety Guidelines</h3>
  
  <div class="safety-rules">
    {#each safetyRules as rule}
      <div class="rule">
        <h4>{rule.title}</h4>
        <p>{rule.description}</p>
        <div class="examples">
          <span>Examples: </span>
          {#each rule.examples as example, i}
            <span class="example">{example}{i < rule.examples.length - 1 ? ', ' : ''}</span>
          {/each}
        </div>
      </div>
    {/each}
  </div>
  
  <div class="vetting-status">
    {#if isChecking}
      <div class="checking">
        <p>Checking content safety...</p>
        <div class="loader"></div>
      </div>
    {:else if checkResult}
      <div class="result {checkResult.passed ? 'passed' : 'failed'}">
        <div class="status-icon">{checkResult.passed ? '✓' : '✗'}</div>
        <div class="message">
          <h4>{checkResult.passed ? 'Content Appears Safe' : 'Safety Issues Detected'}</h4>
          <p>{checkResult.message}</p>
          
          {#if checkResult.details && checkResult.details.length > 0}
            <ul class="violation-list">
              {#each checkResult.details as detail}
                <li>{detail}</li>
              {/each}
            </ul>
          {/if}
        </div>
      </div>
    {:else if content}
      <button class="check-button" on:click={checkContent} disabled={isChecking || content.length < 10}>
        Check Content Safety
      </button>
    {/if}
  </div>
</div>

<style>
  .violation-list {
    margin: 0.5rem 0 0 0;
    padding-left: 1.5rem;
    font-size: 0.85rem;
    color: var(--error-text);
  }
  
  .violation-list li {
    margin-bottom: 0.25rem;
  }
  
  .safety-checker {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1rem;
    margin-top: 1rem;
  }
  
  h3 {
    font-size: 1.2rem;
    margin-top: 0;
    margin-bottom: 1rem;
    color: var(--text-primary);
  }
  
  h4 {
    margin: 0 0 0.5rem 0;
    font-size: 1rem;
  }
  
  .safety-rules {
    display: grid;
    gap: 1rem;
    margin-bottom: 1.5rem;
  }
  
  .rule {
    background-color: var(--bg-secondary);
    padding: 0.75rem;
    border-radius: 6px;
  }
  
  .rule p {
    margin: 0 0 0.5rem 0;
    font-size: 0.9rem;
    color: var(--text-secondary);
  }
  
  .examples {
    font-size: 0.8rem;
    color: var(--text-secondary);
  }
  
  .example {
    display: inline;
  }
  
  .vetting-status {
    margin-top: 1rem;
    padding-top: 1rem;
    border-top: 1px solid var(--input-border);
  }
  
  .checking {
    display: flex;
    align-items: center;
    gap: 1rem;
  }
  
  .loader {
    width: 20px;
    height: 20px;
    border: 2px solid var(--bg-primary);
    border-top: 2px solid var(--primary);
    border-radius: 50%;
    animation: spin 1s linear infinite;
  }
  
  @keyframes spin {
    0% { transform: rotate(0deg); }
    100% { transform: rotate(360deg); }
  }
  
  .result {
    display: flex;
    gap: 1rem;
    padding: 1rem;
    border-radius: 6px;
  }
  
  .result.passed {
    background-color: rgba(75, 181, 67, 0.1);
    border: 1px solid rgba(75, 181, 67, 0.3);
  }
  
  .result.failed {
    background-color: rgba(255, 0, 0, 0.1);
    border: 1px solid rgba(255, 0, 0, 0.3);
  }
  
  .status-icon {
    font-size: 1.5rem;
    flex-shrink: 0;
  }
  
  .passed .status-icon {
    color: var(--success-color, #4BB543);
  }
  
  .failed .status-icon {
    color: var(--error-color, #FF0000);
  }
  
  .message h4 {
    color: var(--text-primary);
    margin-bottom: 0.25rem;
  }
  
  .message p {
    margin: 0;
    white-space: pre-line;
    color: var(--text-secondary);
    font-size: 0.9rem;
  }
  
  .check-button {
    padding: 0.5rem 1rem;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 500;
  }
  
  .check-button:disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }
</style> 