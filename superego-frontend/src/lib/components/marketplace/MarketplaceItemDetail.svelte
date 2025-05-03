<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import { marketplaceStore } from '$lib/state/marketplace';
  import type { MarketplaceItem } from '$lib/api/marketplace';
  import { constitutionStore } from '$lib/state/constitutions.svelte';
  import { fetchSimilarConstitutions, starConstitution, downloadConstitution, forkConstitution } from '$lib/api/marketplace';
  
  // Props
  export let itemId: string;
  
  // Event dispatcher
  const dispatch = createEventDispatcher();
  
  // State
  let item = null;
  let isLoading = true;
  let error = null;
  let copySuccess = false;
  let similarItems = [];
  let loadingSimilar = false;
  let starLoading = false;
  let downloadLoading = false;
  let forkLoading = false;
  let forkSuccess = false;
  
  // Load the item
  async function loadItem() {
    isLoading = true;
    error = null;
    
    try {
      const loadedItem = await marketplaceStore.loadItem(itemId);
      item = loadedItem;
      
      // Load similar items after main item is loaded
      loadSimilarItems();
    } catch (err) {
      console.error('Error loading item:', err);
      error = 'Failed to load the constitution details.';
    } finally {
      isLoading = false;
    }
  }
  
  // Load similar constitutions
  async function loadSimilarItems() {
    if (!itemId) return;
    
    loadingSimilar = true;
    try {
      similarItems = await fetchSimilarConstitutions(itemId);
    } catch (err) {
      console.error('Error loading similar items:', err);
      // Don't set error state for this, as it's secondary functionality
    } finally {
      loadingSimilar = false;
    }
  }
  
  // Format date
  function formatDate(dateString: string): string {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }
  
  // Handle close
  function handleClose() {
    dispatch('close');
  }
  
  // Copy content to clipboard
  async function copyToClipboard() {
    if (item?.content) {
      try {
        await navigator.clipboard.writeText(item.content);
        copySuccess = true;
        setTimeout(() => {
          copySuccess = false;
        }, 2000);
      } catch (err) {
        console.error('Failed to copy:', err);
      }
    }
  }
  
  // Add to local constitutions
  function addToLocal() {
    if (item?.title && item?.content) {
      constitutionStore.addItem(item.title, item.content);
      alert('Added to your local constitutions.');
    }
  }
  
  // Test in demo environment
  function testInDemoEnvironment() {
    if (item?.id) {
      try {
        // Create a URL with properly encoded parameters
        const url = new URL('/demo-environment', window.location.origin);
        url.searchParams.append('constitutionId', item.id);
        url.searchParams.append('source', 'marketplace');
        
        // Open in a new tab with noopener for security
        window.open(url.toString(), '_blank', 'noopener');
      } catch (err) {
        console.error('Error opening demo environment:', err);
        alert('Failed to open demo environment. Please try again.');
      }
    }
  }
  
  // Star the constitution
  async function handleStar() {
    if (!item) return;
    
    starLoading = true;
    try {
      const result = await starConstitution(item.id);
      item = { ...item, stars: result.stars };
    } catch (err) {
      console.error('Error starring constitution:', err);
      alert('Failed to star the constitution. Please try again.');
    } finally {
      starLoading = false;
    }
  }
  
  // Download the constitution
  async function handleDownload() {
    if (!item?.content) return;
    
    try {
      // Validate content is safe before download
      if (item.content.length > 1000000) {
        throw new Error('Content is too large to download');
      }
      
      // First increment the download counter
      downloadLoading = true;
      await downloadConstitution(item.id);
      
      // Create and trigger a download of the content
      const sanitizedContent = item.content
        .replace(/\u0000/g, '') // Remove null bytes
        .replace(/^\s*<\?xml.*?\?>/i, '') // Remove XML declarations
        .replace(/<\s*script.*?>.*?<\/\s*script\s*>/gi, ''); // Remove script tags
        
      const blob = new Blob([sanitizedContent], { type: 'text/markdown' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      
      // Sanitize filename
      const safeFilename = item.title
        .replace(/[^a-z0-9]/gi, '_')
        .replace(/__+/g, '_')
        .toLowerCase()
        .substring(0, 100);
      a.download = `${safeFilename}.md`;
      
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      
      // Update local item state
      item = { ...item, downloads: item.downloads + 1 };
    } catch (err) {
      console.error('Error downloading constitution:', err);
      showError('Failed to download the constitution. Please try again.');
    } finally {
      downloadLoading = false;
    }
  }
  
  // Show an error message
  function showError(message) {
    // Create a more user-friendly error display than alert()
    error = message;
    // Clear error after 5 seconds
    setTimeout(() => {
      error = null;
    }, 5000);
  }
  
  // Fork the constitution
  async function handleFork() {
    if (!item) return;
    
    const authorInput = prompt('Please enter your name as the author of this fork:');
    if (!authorInput) return;
    
    // Validate author name
    const author = authorInput.trim();
    if (author.length < 2) {
      showError('Author name must be at least 2 characters');
      return;
    }
    
    if (author.length > 50) {
      showError('Author name cannot exceed 50 characters');
      return;
    }
    
    // Basic author name validation
    if (!/^[a-zA-Z0-9\s.,'-]+$/.test(author)) {
      showError('Author name contains invalid characters');
      return;
    }
    
    forkLoading = true;
    try {
      await forkConstitution(item.id, author);
      forkSuccess = true;
      
      // Update the fork count in the UI
      item = { ...item, forks: item.forks + 1 };
      
      // Show success message briefly
      setTimeout(() => {
        forkSuccess = false;
      }, 3000);
    } catch (err) {
      console.error('Error forking constitution:', err);
      showError('Failed to fork the constitution. Please try again.');
    } finally {
      forkLoading = false;
    }
  }
  
  // Load the item on mount
  onMount(() => {
    loadItem();
  });
</script>

<div class="item-detail-container">
  {#if isLoading}
    <div class="loading">
      <p>Loading constitution details...</p>
    </div>
  {:else if error}
    <div class="error-message">
      <p>{error}</p>
      <button on:click={loadItem}>Try Again</button>
    </div>
  {:else if item}
    <div class="item-detail-header">
      <button class="back-button" on:click={handleClose}>
        &larr; Back to Marketplace
      </button>
      <h2>{item.title}</h2>
      <div class="item-meta">
        <span class="item-version">v{item.version}</span>
        <span class="item-author">By: {item.author}</span>
      </div>
    </div>
    
    <div class="item-description">
      <h3>Description</h3>
      <p>{item.description}</p>
    </div>
    
    <div class="item-metadata">
      <div class="metadata-group">
        <h3>Details</h3>
        <table>
          <tbody>
            <tr>
              <td>Created:</td>
              <td>{formatDate(item.created_at)}</td>
            </tr>
            <tr>
              <td>Updated:</td>
              <td>{formatDate(item.updated_at)}</td>
            </tr>
            <tr>
              <td>Privacy:</td>
              <td><span class="privacy-badge">{item.privacy}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
      
      <div class="metadata-group">
        <h3>Stats</h3>
        <div class="stats-grid">
          <div class="stat-item interactive" on:click={handleStar}>
            <span class="stat-icon">⭐</span>
            <span class="stat-value">{starLoading ? '...' : item.stars}</span>
            <span class="stat-label">Stars</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon">🔄</span>
            <span class="stat-value">{item.forks}</span>
            <span class="stat-label">Forks</span>
          </div>
          <div class="stat-item">
            <span class="stat-icon">⬇️</span>
            <span class="stat-value">{downloadLoading ? '...' : item.downloads}</span>
            <span class="stat-label">Downloads</span>
          </div>
        </div>
      </div>
    </div>
    
    {#if item.tags && item.tags.length > 0}
      <div class="item-tags">
        <h3>Tags</h3>
        <div class="tags-container">
          {#each item.tags as tag}
            <span class="tag">{tag}</span>
          {/each}
        </div>
      </div>
    {/if}
    
    <div class="item-content">
      <div class="content-header">
        <h3>Constitution Content</h3>
        <div class="content-actions">
          <button class="action-button" on:click={copyToClipboard}>
            {copySuccess ? 'Copied!' : 'Copy to Clipboard'}
          </button>
          <button class="action-button" on:click={addToLocal}>
            Add to My Constitutions
          </button>
          <button class="action-button" on:click={handleDownload} disabled={downloadLoading}>
            {downloadLoading ? 'Downloading...' : 'Download'}
          </button>
          <button class="action-button" on:click={handleFork} disabled={forkLoading}>
            {forkLoading ? 'Forking...' : forkSuccess ? 'Forked!' : 'Fork'}
          </button>
          <button class="action-button test-button" on:click={testInDemoEnvironment}>
            Test in Demo Environment
          </button>
        </div>
      </div>
      
      {#if item?.content}
        <div class="content-preview">
          <pre>{item.content 
            ? item.content
                .replace(/&/g, '&amp;')
                .replace(/</g, '&lt;')
                .replace(/>/g, '&gt;')
                .replace(/"/g, '&quot;')
                .replace(/'/g, '&#039;')
            : ''}
          </pre>
        </div>
      {:else}
        <p class="no-content">Content not available.</p>
      {/if}
    </div>
    
    {#if similarItems.length > 0}
      <div class="similar-constitutions">
        <h3>Similar Constitutions</h3>
        <div class="similar-items-grid">
          {#each similarItems as similarItem}
            <div class="similar-item" on:click={() => dispatch('select', {id: similarItem.id})}>
              <h4>{similarItem.title}</h4>
              <p class="similar-item-author">By: {similarItem.author}</p>
              <div class="similar-item-tags">
                {#each similarItem.tags.slice(0, 3) as tag}
                  <span class="tag">{tag}</span>
                {/each}
                {#if similarItem.tags.length > 3}
                  <span class="tag-more">+{similarItem.tags.length - 3}</span>
                {/if}
              </div>
            </div>
          {/each}
        </div>
      </div>
    {:else if loadingSimilar}
      <div class="similar-constitutions">
        <h3>Similar Constitutions</h3>
        <p>Loading similar constitutions...</p>
      </div>
    {/if}
  {/if}
</div>

<style>
  .item-detail-container {
    background-color: var(--bg-primary);
    border-radius: 8px;
    padding: 1.5rem;
    max-width: 1000px;
    margin: 0 auto;
  }
  
  .item-detail-header {
    margin-bottom: 1.5rem;
  }
  
  .back-button {
    background-color: transparent;
    border: none;
    color: var(--primary);
    cursor: pointer;
    padding: 0;
    font-size: 0.9rem;
    margin-bottom: 0.5rem;
    display: inline-block;
  }
  
  h2 {
    margin: 0.5rem 0;
    font-size: 1.8rem;
    color: var(--text-primary);
  }
  
  h3 {
    font-size: 1.2rem;
    margin: 0 0 0.75rem 0;
    color: var(--text-primary);
  }
  
  .item-meta {
    display: flex;
    gap: 1rem;
    color: var(--text-secondary);
    font-size: 0.9rem;
  }
  
  .item-version {
    background-color: var(--bg-elevated);
    padding: 0.15rem 0.4rem;
    border-radius: 4px;
  }
  
  .item-description {
    margin-bottom: 1.5rem;
    background-color: var(--bg-elevated);
    padding: 1rem;
    border-radius: 6px;
  }
  
  .item-description p {
    margin: 0;
    line-height: 1.5;
  }
  
  .item-metadata {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 1.5rem;
    margin-bottom: 1.5rem;
  }
  
  .metadata-group {
    background-color: var(--bg-elevated);
    padding: 1rem;
    border-radius: 6px;
  }
  
  table {
    width: 100%;
    border-collapse: collapse;
  }
  
  table td {
    padding: 0.4rem 0;
    line-height: 1.4;
  }
  
  table td:first-child {
    font-weight: 500;
    color: var(--text-secondary);
    width: 35%;
  }
  
  .privacy-badge {
    text-transform: capitalize;
    background-color: var(--bg-secondary);
    padding: 0.15rem 0.4rem;
    border-radius: 4px;
    font-size: 0.8rem;
  }
  
  .stats-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.5rem;
    text-align: center;
  }
  
  .stat-item {
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  
  .stat-icon {
    font-size: 1.2rem;
    margin-bottom: 0.25rem;
  }
  
  .stat-value {
    font-size: 1.1rem;
    font-weight: 500;
  }
  
  .stat-label {
    font-size: 0.8rem;
    color: var(--text-secondary);
  }
  
  .item-tags {
    margin-bottom: 1.5rem;
    background-color: var(--bg-elevated);
    padding: 1rem;
    border-radius: 6px;
  }
  
  .tags-container {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
  }
  
  .tag {
    background-color: var(--bg-secondary);
    color: var(--text-secondary);
    padding: 0.3rem 0.6rem;
    border-radius: 4px;
    font-size: 0.85rem;
  }
  
  .item-content {
    background-color: var(--bg-elevated);
    border-radius: 6px;
    overflow: hidden;
  }
  
  .content-header {
    padding: 1rem;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--input-border);
  }
  
  .content-actions {
    display: flex;
    gap: 0.5rem;
  }
  
  .action-button {
    background-color: var(--bg-secondary);
    border: none;
    padding: 0.4rem 0.8rem;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.9rem;
    color: var(--text-primary);
  }
  
  .content-display {
    padding: 1rem;
    max-height: 400px;
    overflow-y: auto;
  }
  
  pre {
    margin: 0;
    white-space: pre-wrap;
    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 0.9rem;
    line-height: 1.5;
  }
  
  .no-content {
    color: var(--text-secondary);
    font-style: italic;
  }
  
  .loading {
    text-align: center;
    padding: 2rem;
    color: var(--text-secondary);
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
    padding: 0.4rem 0.8rem;
    background-color: var(--bg-secondary);
    border: none;
    border-radius: 4px;
    cursor: pointer;
  }
  
  .test-button {
    background-color: var(--accent-color, #4caf50);
    color: white;
  }
  
  @media (max-width: 768px) {
    .item-metadata {
      grid-template-columns: 1fr;
    }
    
    .content-header {
      flex-direction: column;
      align-items: flex-start;
      gap: 0.5rem;
    }
    
    .content-actions {
      width: 100%;
    }
    
    .action-button {
      flex: 1;
      text-align: center;
    }
  }
  
  .similar-constitutions {
    margin-top: 2rem;
    padding-top: 1rem;
    border-top: 1px solid var(--input-border);
  }
  
  .similar-constitutions h3 {
    margin-bottom: 1rem;
    font-size: 1.2rem;
    color: var(--text-primary);
  }
  
  .similar-items-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
    gap: 1rem;
  }
  
  .similar-item {
    padding: 0.75rem;
    background-color: var(--bg-secondary);
    border-radius: 6px;
    transition: transform 0.2s, box-shadow 0.2s;
    cursor: pointer;
  }
  
  .similar-item:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
  }
  
  .similar-item h4 {
    margin: 0 0 0.5rem 0;
    font-size: 1rem;
    color: var(--primary);
  }
  
  .similar-item-author {
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin: 0.25rem 0;
  }
  
  .similar-item-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 0.25rem;
    margin-top: 0.5rem;
  }
  
  .tag-more {
    font-size: 0.7rem;
    background-color: var(--bg-elevated);
    color: var(--text-secondary);
    padding: 0.1rem 0.4rem;
    border-radius: 4px;
  }
  
  .stat-item.interactive {
    cursor: pointer;
    transition: transform 0.2s;
  }
  
  .stat-item.interactive:hover {
    transform: translateY(-2px);
    color: var(--primary);
  }
</style> 