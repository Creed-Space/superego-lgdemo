<script lang="ts">
  import { marketplaceStore } from '$lib/state/marketplace';
  import type { MarketplaceItem } from '$lib/api/marketplace';
  import MarketplaceItemCard from './MarketplaceItemCard.svelte';
  import MarketplaceSearch from './MarketplaceSearch.svelte';
  import MarketplacePagination from './MarketplacePagination.svelte';
  import MarketplaceSubmit from './MarketplaceSubmit.svelte';
  import MarketplaceItemDetail from './MarketplaceItemDetail.svelte';
  import MarketplaceTagCloud from './MarketplaceTagCloud.svelte';
  import { onMount } from 'svelte';

  // State for showing/hiding components
  let showSubmitForm = $state(false);
  let selectedItemId = $state<string | null>(null);

  // Reactively get the items from the store
  $effect(() => {
    console.log(`[MarketplacePage] Items updated: ${marketplaceStore.marketplaceItems.length} items`);
  });

  // Handle item selection
  function selectItem(item: MarketplaceItem) {
    selectedItemId = item.id;
  }

  function closeItemDetail() {
    selectedItemId = null;
  }

  function toggleSubmitForm() {
    showSubmitForm = !showSubmitForm;
  }

  onMount(() => {
    marketplaceStore.loadItems();
  });
</script>

<div class="marketplace-page">
  <div class="marketplace-header">
    <h1>Constitution Marketplace</h1>
    <button class="primary-button" on:click={toggleSubmitForm}>
      {showSubmitForm ? 'Cancel' : 'Submit Constitution'}
    </button>
  </div>
  
  {#if marketplaceStore.error}
    <div class="error-message">
      <p>{marketplaceStore.error}</p>
      <button on:click={() => marketplaceStore.loadItems()}>Retry</button>
    </div>
  {/if}

  {#if showSubmitForm}
    <MarketplaceSubmit on:close={toggleSubmitForm} />
  {:else if selectedItemId}
    <MarketplaceItemDetail 
      itemId={selectedItemId} 
      on:close={closeItemDetail} 
    />
  {:else}
    <div class="marketplace-layout">
      <div class="marketplace-sidebar">
        <MarketplaceTagCloud />
      </div>
      <div class="marketplace-main">
        <MarketplaceSearch />

        <div class="marketplace-sorting">
          <label for="sort-by">Sort by:</label>
          <select 
            id="sort-by" 
            bind:value={marketplaceStore.sortBy}
            on:change={() => marketplaceStore.setSorting(marketplaceStore.sortBy, marketplaceStore.sortOrder)}
          >
            <option value="created_at">Date Created</option>
            <option value="updated_at">Date Updated</option>
            <option value="title">Title</option>
            <option value="author">Author</option>
            <option value="downloads">Downloads</option>
            <option value="stars">Stars</option>
          </select>
          
          <label for="sort-order">Order:</label>
          <select 
            id="sort-order" 
            bind:value={marketplaceStore.sortOrder}
            on:change={() => marketplaceStore.setSorting(marketplaceStore.sortBy, marketplaceStore.sortOrder)}
          >
            <option value="desc">Descending</option>
            <option value="asc">Ascending</option>
          </select>
        </div>

        {#if marketplaceStore.isLoading}
          <div class="loading-indicator">
            <p>Loading...</p>
          </div>
        {:else if marketplaceStore.marketplaceItems.length === 0}
          <div class="empty-state">
            <p>No constitutions found.</p>
          </div>
        {:else}
          <div class="marketplace-items-grid">
            {#each marketplaceStore.marketplaceItems as item (item.id)}
              <MarketplaceItemCard {item} on:select={() => selectItem(item)} />
            {/each}
          </div>
          
          <MarketplacePagination 
            currentPage={marketplaceStore.currentPage}
            totalPages={marketplaceStore.totalPages}
            onPageChange={(page) => marketplaceStore.setPage(page)}
          />
        {/if}
      </div>
    </div>
  {/if}
</div>

<style>
  .marketplace-page {
    padding: 1rem;
    max-width: 1200px;
    margin: 0 auto;
  }

  .marketplace-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 1.5rem;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid var(--input-border);
  }

  h1 {
    font-size: 1.8rem;
    margin: 0;
    color: var(--text-primary);
  }

  .marketplace-items-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 1rem;
    margin: 1.5rem 0;
  }

  .marketplace-sorting {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin: 1rem 0;
    padding: 0.5rem;
    background-color: var(--bg-elevated);
    border-radius: 4px;
  }

  .marketplace-sorting label {
    margin-right: 0.25rem;
    color: var(--text-secondary);
  }

  .marketplace-sorting select {
    padding: 0.25rem 0.5rem;
    border: 1px solid var(--input-border);
    border-radius: 4px;
    background-color: var(--bg-primary);
    color: var(--text-primary);
  }

  .error-message {
    padding: 1rem;
    background-color: rgba(255, 0, 0, 0.1);
    border: 1px solid rgba(255, 0, 0, 0.3);
    border-radius: 4px;
    margin: 1rem 0;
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

  .loading-indicator {
    text-align: center;
    padding: 2rem;
    color: var(--text-secondary);
  }

  .empty-state {
    text-align: center;
    padding: 2rem;
    color: var(--text-secondary);
    background-color: var(--bg-elevated);
    border-radius: 4px;
    margin: 1rem 0;
  }

  .primary-button {
    padding: 0.5rem 1rem;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-weight: 500;
    transition: background-color 0.2s;
  }

  .primary-button:hover {
    background-color: var(--primary-dark);
  }

  .marketplace-layout {
    display: grid;
    grid-template-columns: 250px 1fr;
    gap: 1.5rem;
    margin-top: 1rem;
  }
  
  .marketplace-sidebar {
    /* Sidebar styles */
  }
  
  .marketplace-main {
    /* Main content area styles */
  }
  
  @media (max-width: 768px) {
    .marketplace-header {
      flex-direction: column;
      align-items: flex-start;
      gap: 0.5rem;
    }

    .marketplace-sorting {
      flex-wrap: wrap;
    }

    .marketplace-items-grid {
      grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
    }

    .marketplace-layout {
      grid-template-columns: 1fr;
    }
  }
</style> 