<script lang="ts">
  import { onMount } from 'svelte';
  import { fetchPopularTags } from '$lib/api/marketplace';
  import { marketplaceStore } from '$lib/state/marketplace';
  
  // State
  let popularTags = $state<Array<{name: string, count: number}>>([]);
  let isLoading = $state(true);
  let error = $state<string | null>(null);
  
  // Load popular tags
  async function loadPopularTags() {
    isLoading = true;
    error = null;
    
    try {
      popularTags = await fetchPopularTags(30); // Get top 30 tags
    } catch (err) {
      console.error('Error loading popular tags:', err);
      error = 'Failed to load popular tags.';
    } finally {
      isLoading = false;
    }
  }
  
  // Calculate font size based on count
  function calculateFontSize(count: number): number {
    // Find max count for relative sizing
    const maxCount = Math.max(...popularTags.map(tag => tag.count));
    const minSize = 0.8; // minimum font size in rem
    const maxSize = 1.5; // maximum font size in rem
    
    if (maxCount === 0) return minSize;
    
    // Calculate relative size
    return minSize + ((count / maxCount) * (maxSize - minSize));
  }
  
  // Handle tag click
  function handleTagClick(tagName: string) {
    // Set the search tag and trigger a search
    marketplaceStore.setSearchTags([tagName]);
  }
  
  // Load tags on mount
  onMount(() => {
    loadPopularTags();
  });
</script>

<div class="tag-cloud">
  <h3>Popular Tags</h3>
  
  {#if isLoading}
    <div class="loading-tags">
      <p>Loading tags...</p>
    </div>
  {:else if error}
    <div class="error-message">
      <p>{error}</p>
      <button on:click={loadPopularTags}>Retry</button>
    </div>
  {:else if popularTags.length === 0}
    <p class="no-tags">No tags found.</p>
  {:else}
    <div class="tags-container">
      {#each popularTags as tag}
        <span 
          class="cloud-tag" 
          style="font-size: {calculateFontSize(tag.count)}rem"
          on:click={() => handleTagClick(tag.name)}
        >
          {tag.name}
          <span class="tag-count">({tag.count})</span>
        </span>
      {/each}
    </div>
  {/if}
</div>

<style>
  .tag-cloud {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: .5rem;
  }
  
  h3 {
    margin-top: 0;
    margin-bottom: 1rem;
    font-size: 1rem;
    color: var(--text-primary);
  }
  
  .tags-container {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
  }
  
  .cloud-tag {
    display: inline-block;
    background-color: var(--tag-bg, var(--bg-secondary));
    color: var(--primary);
    padding: 0.3rem 0.6rem;
    border-radius: 4px;
    transition: background-color 0.2s, transform 0.2s;
    cursor: pointer;
  }
  
  .cloud-tag:hover {
    background-color: var(--primary-lighter, #e6f7ff);
    transform: translateY(-1px);
  }
  
  .tag-count {
    font-size: 0.75em;
    opacity: 0.7;
    margin-left: 0.2rem;
  }
  
  .loading-tags, .error-message, .no-tags {
    padding: 0.5rem;
    text-align: center;
    color: var(--text-secondary);
    font-size: 0.9rem;
  }
  
  .error-message {
    color: var(--error-text);
  }
  
  .error-message button {
    margin-top: 0.5rem;
    padding: 0.25rem 0.5rem;
    background-color: var(--bg-secondary);
    border: 1px solid var(--input-border);
    border-radius: 4px;
    cursor: pointer;
  }
</style> 