import { writable, get } from 'svelte/store';
import { 
  fetchMarketplaceItems, 
  searchMarketplace, 
  fetchMarketplaceItem, 
  submitConstitution,
  type MarketplaceItem,
  type MarketplaceResponse,
  type MarketplaceSearchParams,
  type ConstitutionSubmission
} from '$lib/api/marketplace';

export class MarketplaceStore {
  // Current marketplace items
  marketplaceItems: MarketplaceItem[] = [];
  
  // Pagination info
  totalItems: number = 0;
  currentPage: number = 1;
  perPage: number = 20;
  totalPages: number = 0;
  
  // Sorting options
  sortBy: string = 'created_at';
  sortOrder: string = 'desc';
  
  // Search params
  searchQuery: string = '';
  searchTags: string[] = [];
  searchAuthor: string = '';
  
  // Loading and error states
  isLoading: boolean = false;
  error: string | null = null;
  
  // Selected item
  selectedItem: MarketplaceItem | null = null;
  
  // Store
  private store = writable(this);
  
  constructor() {
    // Load initial items
    this.loadItems();
  }
  
  // Method to update the store
  private update() {
    this.store.set(this);
  }
  
  // Subscribe method
  subscribe(run: (value: MarketplaceStore) => void) {
    return this.store.subscribe(run);
  }
  
  /**
   * Loads marketplace items with current pagination and sorting.
   */
  async loadItems() {
    this.isLoading = true;
    this.error = null;
    this.update();
    
    try {
      const response = await fetchMarketplaceItems(
        this.currentPage,
        this.perPage,
        this.sortBy,
        this.sortOrder
      );
      
      this.marketplaceItems = response.items;
      this.totalItems = response.total;
      this.totalPages = response.total_pages;
      
      console.log(`[MarketplaceStore] Loaded ${response.items.length} items`);
    } catch (error) {
      console.error('[MarketplaceStore] Error loading items:', error);
      this.error = error instanceof Error ? error.message : 'Unknown error loading marketplace items';
    } finally {
      this.isLoading = false;
      this.update();
    }
  }
  
  /**
   * Searches the marketplace with the current search parameters.
   */
  async search() {
    this.isLoading = true;
    this.error = null;
    this.update();
    
    try {
      const params: MarketplaceSearchParams = {
        query: this.searchQuery || undefined,
        tags: this.searchTags.length > 0 ? this.searchTags : undefined,
        author: this.searchAuthor || undefined,
        sort_by: this.sortBy,
        sort_order: this.sortOrder,
        page: this.currentPage,
        per_page: this.perPage
      };
      
      const response = await searchMarketplace(params);
      
      this.marketplaceItems = response.items;
      this.totalItems = response.total;
      this.totalPages = response.total_pages;
      
      console.log(`[MarketplaceStore] Search returned ${response.items.length} items`);
    } catch (error) {
      console.error('[MarketplaceStore] Error searching:', error);
      this.error = error instanceof Error ? error.message : 'Unknown error searching marketplace';
    } finally {
      this.isLoading = false;
      this.update();
    }
  }
  
  /**
   * Fetches and loads a specific marketplace item by ID.
   */
  async loadItem(id: string) {
    this.isLoading = true;
    this.error = null;
    this.update();
    
    try {
      const item = await fetchMarketplaceItem(id);
      this.selectedItem = item;
      console.log(`[MarketplaceStore] Loaded item: ${item.title}`);
      return item;
    } catch (error) {
      console.error(`[MarketplaceStore] Error loading item ${id}:`, error);
      this.error = error instanceof Error ? error.message : 'Unknown error loading item';
      return null;
    } finally {
      this.isLoading = false;
      this.update();
    }
  }
  
  /**
   * Submits a new constitution to the marketplace.
   */
  async submitConstitution(submission: ConstitutionSubmission) {
    this.isLoading = true;
    this.error = null;
    this.update();
    
    try {
      const result = await submitConstitution(submission);
      console.log(`[MarketplaceStore] Submitted constitution: ${result.title}`);
      
      // Refresh the marketplace list
      await this.loadItems();
      
      return result;
    } catch (error) {
      console.error('[MarketplaceStore] Error submitting constitution:', error);
      this.error = error instanceof Error ? error.message : 'Unknown error submitting constitution';
      return null;
    } finally {
      this.isLoading = false;
      this.update();
    }
  }
  
  /**
   * Sets the pagination options and reloads items.
   */
  async setPage(page: number) {
    if (page < 1 || page > this.totalPages) return;
    
    this.currentPage = page;
    this.update();
    
    if (this.searchQuery || this.searchTags.length > 0 || this.searchAuthor) {
      await this.search();
    } else {
      await this.loadItems();
    }
  }
  
  /**
   * Sets the sorting options and reloads items.
   */
  async setSorting(sortBy: string, sortOrder: string) {
    this.sortBy = sortBy;
    this.sortOrder = sortOrder;
    this.currentPage = 1; // Reset to first page
    this.update();
    
    if (this.searchQuery || this.searchTags.length > 0 || this.searchAuthor) {
      await this.search();
    } else {
      await this.loadItems();
    }
  }
  
  /**
   * Sets the search query and performs a search.
   */
  async setSearchQuery(query: string) {
    this.searchQuery = query;
    this.currentPage = 1; // Reset to first page
    this.update();
    await this.search();
  }
  
  /**
   * Sets the search tags and performs a search.
   */
  async setSearchTags(tags: string[]) {
    this.searchTags = tags;
    this.currentPage = 1; // Reset to first page
    this.update();
    await this.search();
  }
  
  /**
   * Sets the search author and performs a search.
   */
  async setSearchAuthor(author: string) {
    this.searchAuthor = author;
    this.currentPage = 1; // Reset to first page
    this.update();
    await this.search();
  }
  
  /**
   * Adds a tag to the current search tags and performs a search.
   */
  async addSearchTag(tag: string) {
    if (!this.searchTags.includes(tag)) {
      this.searchTags = [...this.searchTags, tag];
      this.currentPage = 1; // Reset to first page
      this.update();
      await this.search();
    }
  }
  
  /**
   * Removes a tag from the current search tags and performs a search.
   */
  async removeSearchTag(tag: string) {
    this.searchTags = this.searchTags.filter(t => t !== tag);
    this.currentPage = 1; // Reset to first page
    this.update();
    await this.search();
  }
  
  /**
   * Clears all search parameters and loads items.
   */
  async clearSearch() {
    this.searchQuery = '';
    this.searchTags = [];
    this.searchAuthor = '';
    this.currentPage = 1;
    this.update();
    await this.loadItems();
  }
}

// Export singleton instance
export const marketplaceStore = new MarketplaceStore(); 