<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import type { MarketplaceItem } from '$lib/api/marketplace';
  
  // Props
  export let item: MarketplaceItem;
  
  // Event dispatcher
  const dispatch = createEventDispatcher();
  
  // Format date
  function formatDate(dateString: string): string {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  }
  
  // Truncate text
  function truncate(text: string, maxLength: number): string {
    if (text.length <= maxLength) return text;
    return text.substr(0, maxLength) + '...';
  }
  
  // Handle click
  function handleClick() {
    dispatch('select', { id: item.id });
  }
</script>

<div class="marketplace-item-card" on:click={handleClick}>
  <div class="card-header">
    <h3 class="item-title">{truncate(item.title, 40)}</h3>
    <span class="item-version">v{item.version}</span>
  </div>
  
  <p class="item-description">{truncate(item.description, 100)}</p>
  
  <div class="item-meta">
    <span class="item-author">By: {item.author}</span>
    <span class="item-date">Created: {formatDate(item.created_at)}</span>
  </div>
  
  <div class="item-tags">
    {#each item.tags as tag}
      <span class="tag">{tag}</span>
    {/each}
  </div>
  
  <div class="item-stats">
    <span class="stat">
      <i class="icon">⭐</i> {item.stars}
    </span>
    <span class="stat">
      <i class="icon">🔄</i> {item.forks}
    </span>
    <span class="stat">
      <i class="icon">⬇️</i> {item.downloads}
    </span>
  </div>
</div>

<style>
  .marketplace-item-card {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1rem;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    transition: transform 0.2s, box-shadow 0.2s;
    cursor: pointer;
    display: flex;
    flex-direction: column;
    height: 100%;
    min-height: 180px;
  }
  
  .marketplace-item-card:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
  }
  
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 0.5rem;
  }
  
  .item-title {
    margin: 0;
    font-size: 1.2rem;
    font-weight: 600;
    color: var(--primary);
    line-height: 1.2;
    flex: 1;
  }
  
  .item-version {
    font-size: 0.75rem;
    color: var(--text-secondary);
    background-color: var(--bg-secondary);
    padding: 0.15rem 0.3rem;
    border-radius: 4px;
    white-space: nowrap;
    margin-left: 0.5rem;
  }
  
  .item-description {
    color: var(--text-primary);
    margin: 0.5rem 0;
    flex-grow: 1;
    font-size: 0.9rem;
    line-height: 1.4;
  }
  
  .item-meta {
    display: flex;
    justify-content: space-between;
    margin-top: 0.5rem;
    font-size: 0.8rem;
    color: var(--text-secondary);
  }
  
  .item-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    margin-top: 0.75rem;
  }
  
  .tag {
    font-size: 0.7rem;
    background-color: var(--tag-bg, var(--bg-secondary));
    color: var(--tag-text, var(--text-secondary));
    padding: 0.1rem 0.4rem;
    border-radius: 4px;
    white-space: nowrap;
  }
  
  .item-stats {
    display: flex;
    gap: 1rem;
    margin-top: 0.75rem;
    font-size: 0.8rem;
    color: var(--text-secondary);
  }
  
  .stat {
    display: flex;
    align-items: center;
    gap: 0.25rem;
  }
  
  .icon {
    font-size: 0.9rem;
    font-style: normal;
  }
</style> 