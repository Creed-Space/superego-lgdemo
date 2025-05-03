<script lang="ts">
  import { marketplaceStore } from '$lib/state/marketplace';
  
  // Local state
  let query = $state('');
  let tagsInput = $state('');
  let author = $state('');
  
  // Handle search submission
  function handleSearch(event: Event) {
    event.preventDefault();
    
    // Parse tags from comma-separated input
    const tags = tagsInput
      .split(',')
      .map(tag => tag.trim())
      .filter(tag => tag.length > 0);
    
    // Update store and perform search
    marketplaceStore.setSearchQuery(query);
    marketplaceStore.setSearchTags(tags);
    marketplaceStore.setSearchAuthor(author);
  }
  
  // Clear search
  function clearSearch() {
    query = '';
    tagsInput = '';
    author = '';
    marketplaceStore.clearSearch();
  }

  // Initialize inputs with store values
  $effect(() => {
    query = marketplaceStore.searchQuery;
    tagsInput = marketplaceStore.searchTags.join(', ');
    author = marketplaceStore.searchAuthor;
  });
</script>

<div class="marketplace-search">
  <form on:submit={handleSearch}>
    <div class="search-grid">
      <div class="search-field">
        <label for="search-query">Search</label>
        <input 
          id="search-query" 
          type="text" 
          placeholder="Search by title or description" 
          bind:value={query}
        />
      </div>
      
      <div class="search-field">
        <label for="search-tags">Tags</label>
        <input 
          id="search-tags" 
          type="text" 
          placeholder="Enter tags (comma separated)" 
          bind:value={tagsInput}
        />
      </div>
      
      <div class="search-field">
        <label for="search-author">Author</label>
        <input 
          id="search-author" 
          type="text" 
          placeholder="Search by author" 
          bind:value={author}
        />
      </div>
      
      <div class="search-actions">
        <button type="submit" class="search-button">
          Search
        </button>
        <button type="button" class="clear-button" on:click={clearSearch}>
          Clear
        </button>
      </div>
    </div>
  </form>
  
  {#if marketplaceStore.searchQuery || marketplaceStore.searchTags.length > 0 || marketplaceStore.searchAuthor}
    <div class="search-filters">
      <p>
        Showing results for: 
        {#if marketplaceStore.searchQuery}
          <span class="filter-tag">
            "{marketplaceStore.searchQuery}"
          </span>
        {/if}
        
        {#each marketplaceStore.searchTags as tag}
          <span class="filter-tag">
            tag: {tag}
          </span>
        {/each}
        
        {#if marketplaceStore.searchAuthor}
          <span class="filter-tag">
            author: {marketplaceStore.searchAuthor}
          </span>
        {/if}
      </p>
    </div>
  {/if}
</div>

<style>
  .marketplace-search {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1rem;
    margin-bottom: 1rem;
  }
  
  .search-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
  }
  
  .search-field {
    display: flex;
    flex-direction: column;
  }
  
  .search-field label {
    font-size: 0.8rem;
    margin-bottom: 0.25rem;
    color: var(--text-secondary);
  }
  
  .search-field input {
    padding: 0.5rem;
    border: 1px solid var(--input-border);
    border-radius: 4px;
    background-color: var(--bg-primary);
    color: var(--text-primary);
  }
  
  .search-actions {
    display: flex;
    align-items: flex-end;
    gap: 0.5rem;
  }
  
  .search-button {
    padding: 0.5rem 1rem;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 500;
    min-width: 80px;
  }
  
  .clear-button {
    padding: 0.5rem 1rem;
    background-color: transparent;
    color: var(--text-secondary);
    border: 1px solid var(--input-border);
    border-radius: 4px;
    cursor: pointer;
  }
  
  .search-filters {
    margin-top: 0.75rem;
    font-size: 0.9rem;
  }
  
  .filter-tag {
    display: inline-block;
    background-color: var(--tag-bg, var(--bg-secondary));
    color: var(--tag-text, var(--text-primary));
    padding: 0.2rem 0.5rem;
    border-radius: 4px;
    margin-right: 0.5rem;
    margin-bottom: 0.25rem;
  }
  
  @media (max-width: 768px) {
    .search-grid {
      grid-template-columns: 1fr;
    }
    
    .search-actions {
      margin-top: 0.5rem;
    }
  }
</style> 