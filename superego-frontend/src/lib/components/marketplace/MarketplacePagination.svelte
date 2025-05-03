<script lang="ts">
  // Props
  export let currentPage: number;
  export let totalPages: number;
  export let onPageChange: (page: number) => void;
  
  // Generate page numbers to display
  function getPageNumbers(): (number | string)[] {
    if (totalPages <= 7) {
      // Show all pages if there are 7 or fewer
      return Array.from({ length: totalPages }, (_, i) => i + 1);
    }
    
    // Always show first and last pages
    const pages: (number | string)[] = [];
    
    // Add first page
    pages.push(1);
    
    // Add ellipsis or second page
    if (currentPage > 3) {
      pages.push('...');
    } else {
      pages.push(2);
    }
    
    // Add pages around current page
    const start = Math.max(2, currentPage - 1);
    const end = Math.min(totalPages - 1, currentPage + 1);
    
    for (let i = start; i <= end; i++) {
      if (i !== 1 && i !== totalPages) {
        pages.push(i);
      }
    }
    
    // Add ellipsis or second-to-last page
    if (currentPage < totalPages - 2) {
      pages.push('...');
    } else if (currentPage !== totalPages && totalPages > 1) {
      pages.push(totalPages - 1);
    }
    
    // Add last page
    if (totalPages > 1) {
      pages.push(totalPages);
    }
    
    return pages;
  }
  
  // Navigate to page
  function goToPage(page: number) {
    if (page >= 1 && page <= totalPages && page !== currentPage) {
      onPageChange(page);
    }
  }
</script>

{#if totalPages > 1}
  <div class="pagination">
    <button 
      class="pagination-button" 
      disabled={currentPage === 1}
      on:click={() => goToPage(currentPage - 1)}
    >
      &larr;
    </button>
    
    {#each getPageNumbers() as page}
      {#if typeof page === 'number'}
        <button 
          class="pagination-button" 
          class:active={page === currentPage}
          on:click={() => goToPage(page)}
        >
          {page}
        </button>
      {:else}
        <span class="pagination-ellipsis">...</span>
      {/if}
    {/each}
    
    <button 
      class="pagination-button" 
      disabled={currentPage === totalPages}
      on:click={() => goToPage(currentPage + 1)}
    >
      &rarr;
    </button>
  </div>
{/if}

<style>
  .pagination {
    display: flex;
    justify-content: center;
    align-items: center;
    margin: 1.5rem 0;
    gap: 0.25rem;
  }
  
  .pagination-button {
    min-width: 2rem;
    height: 2rem;
    background-color: var(--bg-elevated);
    border: 1px solid var(--input-border);
    border-radius: 4px;
    display: flex;
    justify-content: center;
    align-items: center;
    cursor: pointer;
    color: var(--text-primary);
    transition: background-color 0.2s;
  }
  
  .pagination-button:hover:not(:disabled) {
    background-color: var(--bg-secondary);
  }
  
  .pagination-button:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  
  .pagination-button.active {
    background-color: var(--primary);
    color: white;
    border-color: var(--primary);
  }
  
  .pagination-ellipsis {
    padding: 0 0.5rem;
    color: var(--text-secondary);
  }
</style> 