import { writable } from 'svelte/store';

// Create a type for UI state
interface UIState {
  showMarketplace: boolean;
  // Add other UI state properties as needed
}

// Create initial state
const initialState: UIState = {
  showMarketplace: false,
};

// Create the store
const createUIStore = () => {
  const { subscribe, update, set } = writable<UIState>(initialState);

  return {
    subscribe,
    
    // Make state properties directly accessible
    get showMarketplace(): boolean {
      let value = false;
      subscribe(state => {
        value = state.showMarketplace;
      })();
      return value;
    },
    
    // Toggle marketplace visibility
    toggleMarketplace: () => update(state => ({ 
      ...state, 
      showMarketplace: !state.showMarketplace 
    })),
    
    // Set marketplace visibility
    setShowMarketplace: (value: boolean) => update(state => ({ 
      ...state, 
      showMarketplace: value 
    })),
    
    // Reset to initial state
    reset: () => set(initialState)
  };
};

// Export a singleton instance
export const uiStore = createUIStore(); 