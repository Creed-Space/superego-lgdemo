<script lang="ts">
  console.log('App.svelte: Version with active, session, and threads stores');
import { onMount } from 'svelte';
  import { get } from 'svelte/store';
  import { uiStore } from './lib/state/ui.svelte';
  import { threadCacheStore, threadStoreActions } from './lib/state/threads.svelte';
  import { uiSessions, activeSessionId, sessionStoreActions } from './lib/state/session.svelte';
  import { globalError, running, activeStoreActions, theme } from './lib/state/active.svelte';
  import { sendUserMessage } from './lib/services/chat.svelte';
  import { apiKeyStore } from './lib/state/apiKey.svelte';
  import { authStore, isAdmin, logout } from './lib/services/auth';
  import ChatInput from './lib/components/ChatInput.svelte';
  import LoginModal from './lib/components/LoginModal.svelte';
import './lib/styles/theme.css';
import './lib/styles/dark-theme.css';

  // Constants
  const API_BASE_URL = 'http://localhost:8000/api';

  // State variables
  let currentTheme = $state('light');
  let sessionCount = $state(0);
  let currentSessionName = $state('No active session');
  let currentView = $state('chat'); // Options: 'chat', 'marketplace'
  
  // Marketplace state
  let constitutions = $state<Constitution[]>([]);
  let filteredConstitutions = $state<Constitution[]>([]);
  let isLoading = $state(false);
  let error = $state<string | null>(null);
  let selectedConstitutionId = $state<string | null>(null);
  let selectedConstitution = $state<Constitution | null>(null);
  let marketplaceView = $state<'browse' | 'submit' | 'detail' | 'edit' | 'admin'>('browse'); // Add 'admin' state
  let editingConstitution = $state<Constitution | null>(null); // For editing a constitution
  let tagsString = $state(''); // For handling tags input as a comma-separated string
  let pendingConstitutions = $state<Constitution[]>([]); // Store pending constitutions for admin view
  
  // Category and search filtering
  let activeCategory = $state('All');
  let searchQuery = $state('');
  const categories = ['All', 'Applied', 'Moral Theory', 'Spiritual Stance', 'Other Stance'];
  
  // Auth state
  let isAuthenticated = $state(false);
  let currentUser = $state<User | null>(null);
  let userIsAdmin = $state(false);
  let showLoginModal = $state(false);
  
  // Create a simple message for display
  function createSimpleMessage(text: string, isUser = false) {
    return {
      content: text,
      role: isUser ? 'user' : 'assistant',
      timestamp: new Date().toISOString()
    };
  }
  
  // Thread state
  let messages = $state<Array<{content: string, role: string, timestamp: string}>>([
    createSimpleMessage('Hello! How can I help you today?')
  ]);
  
  // Flow configurations state
  let configExpanded = $state(true);
  
  // Define typed Thread objects
  type Thread = {
    id: string;
    name: string;
  };
  
  let activeThreads = $state<Thread[]>([]);
  let activeThreadId = $state<string | null>(null);
  
  // Define typed parameters
  interface FileConstitution {
    id: string;
    title: string;
    description: string;
    content: string;
    author: string;
    tags?: string[];
    status?: string;
    created_at: string | Date;
    updated_at: string | Date;
    privacy?: string;
    relativePath?: string;
    version?: string;
    downloads?: number;
    stars?: number;
    forks?: number;
  }
  
  function toggleTheme() {
    activeStoreActions.toggleTheme();
  }
  
  function createNewSession() {
    console.log('Creating new session...');
    const newSession = sessionStoreActions.createNewSession(`Session ${Date.now()}`);
    console.log('Created session:', newSession);
  }
  
  function createNewThread() {
    console.log('Creating new thread...');
    const currentId = get(activeSessionId);
    
    // If no active session, create one first
    if (!currentId) {
      console.log("No active session. Creating a new session first...");
      const newSession = sessionStoreActions.createNewSession(`Session ${new Date().toLocaleString()}`);
      console.log('Created new session:', newSession);
      
      // Wait a tiny bit for the session to be created and set as active
      setTimeout(() => {
        createNewThread(); // Call again after session is created
      }, 100);
      return;
    }
    
    const sessions = get(uiSessions);
    const session = sessions[currentId];
    if (!session) {
      console.error("Session not found even though ID exists:", currentId);
      return;
    }
    
    // Create a thread ID and basic config
    const threadId = crypto.randomUUID();
    const threadConfig = {
      name: `Thread ${new Date().toLocaleTimeString()}`,
      runConfig: { configuredModules: [] },
      isEnabled: true
    };
    
    // Update the session with the new thread
    sessionStoreActions.updateSessionThreads(currentId, {
      ...session.threads,
      [threadId]: threadConfig
    });
    
    // Initialize thread in cache with a welcome message
    threadStoreActions.setEntry(threadId, {
      history: {
        checkpoint_id: crypto.randomUUID(),
        thread_id: threadId,
        values: { 
          messages: [
            { 
              nodeId: 'initial', 
              text: 'Hello! How can I help you today?', 
              role: 'assistant' 
            }
          ] 
        },
        runConfig: threadConfig.runConfig
      },
      status: 'idle',
      error: null
    });
    
    console.log(`Created new thread: ${threadId}`);
    
    // Set this as the active thread
    activeThreadId = threadId;
  }
  
  function sendMessage(message: string) {
    // If no active thread, create one
    if (!activeThreadId) {
      console.log('No active thread. Creating a new thread before sending message...');
      createNewThread();
      // Add a small delay to allow thread creation to complete
      setTimeout(() => {
        sendMessage(message);
      }, 300);
      return;
    }
    
    console.log('Sending message to thread:', activeThreadId);
    
    // Add a user message
    const userMsg = { nodeId: crypto.randomUUID(), text: message, role: 'user' };
    
    // Get current cache entry
    const cache = get(threadCacheStore);
    const entry = cache[activeThreadId];
    if (!entry || !entry.history) {
      console.error('Thread cache entry or history is missing:', activeThreadId);
      return;
    }
    
    // Get existing messages or initialize an empty array
    const existingMessages = entry.history.values.messages || [];
    
    // Update messages with user message
    const updatedMessages = [...existingMessages, userMsg];
    
    // Update cache
    threadStoreActions.updateEntry(activeThreadId, {
      history: {
        ...entry.history,
        values: {
          ...entry.history.values,
          messages: updatedMessages
        }
      }
    });
    
    // Try using the real API if available
    try {
      console.log(`[App] Attempting to call real API with message: "${message}"`);
      sendUserMessage(message)
        .then(() => {
          console.log('[App] API call successful');
        })
        .catch(err => {
          console.error('[App] Error calling API:', err);
          // Fall back to simulation if API call fails
          simulateResponse(message, activeThreadId);
        });
    } catch (err) {
      console.error('[App] Error calling API implementation:', err);
      // Fall back to simulation
      simulateResponse(message, activeThreadId);
    }
    
    console.log(`Message sent to thread: ${activeThreadId}`);
  }

  function handleSendMessage(event: CustomEvent<{content: string}>) {
    console.log('[App] handleSendMessage called with event:', event);
    console.log('[App] Event detail:', event.detail);
    
    const message = event.detail.content;
    if (message.trim()) {
      console.log('[App] Message content is valid, sending message:', message);
      sendMessage(message);
    } else {
      console.log('[App] Empty message, not sending');
    }
  }

  function resetMarketplaceState() {
    selectedConstitutionId = null;
    selectedConstitution = null;
    marketplaceView = 'browse';
    editingConstitution = null;
  }
  
  function navigateTo(view: string) {
    currentView = view;
    
    // If navigating to marketplace, load constitutions
    if (view === 'marketplace' && constitutions.length === 0) {
      loadConstitutions();
    }
    
    // If navigating to marketplace and not logged in, show login modal
    if (view === 'marketplace' && !isAuthenticated) {
      showLoginModal = true;
    }
  }
  
  function handleBrowse() {
    marketplaceView = 'browse';
    selectedConstitution = null;
    // Refresh constitutions list if needed
    if (constitutions.length === 0) {
      loadConstitutions();
    }
  }
  
  function handleAdmin() {
    if (!isAuthenticated || !userIsAdmin) {
      showLoginModal = true;
      return;
    }
    
    // Clear any previous errors
    error = null;
    // Reset isLoading state
    isLoading = true;
    // Change view first
    marketplaceView = 'admin';
    selectedConstitution = null;
    
    // Make sure we load pending constitutions immediately
    loadPendingConstitutions().catch(err => {
      console.error("Error while loading pending constitutions:", err);
      error = "Failed to load pending constitutions. Please try refreshing.";
      isLoading = false;
    });
  }
  
  function handleSubmit() {
    // Check if user is authenticated
    if (!isAuthenticated) {
      showLoginModal = true;
      return;
    }
    
    // Create a new empty constitution for editing
    editingConstitution = {
      id: `new-${Date.now()}`,
      title: '',
      description: '',
      content: '',
      author: currentUser?.name || 'Anonymous',
      tags: ['Applied'],
      status: 'pending',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      is_public: true
    };
    
    // Initialize the tags string
    tagsString = editingConstitution.tags.join(', ');
    
    // Switch to edit view which will display our form
    marketplaceView = 'edit';
  }

  function handleForkConstitution() {
    if (!selectedConstitution) return;
    if (!isAuthenticated) {
      showLoginModal = true;
      return;
    }
    
    // Create a copy for editing with a new title
    editingConstitution = {
      ...selectedConstitution,
      id: `fork-${selectedConstitution.id}`,
      title: `Fork of ${selectedConstitution.title}`,
      author: currentUser?.name || 'Anonymous',
      status: 'pending',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString()
    };
    
    // Initialize the tags string
    tagsString = editingConstitution.tags.join(', ');
    
    marketplaceView = 'edit';
  }
  
  async function handleSaveEdit() {
    if (!editingConstitution) return;
    if (!isAuthenticated) {
      showLoginModal = true;
      return;
    }
    
    isLoading = true;
    error = null;
    
    try {
      // Update tags array from tagsString before submission
      if (editingConstitution) {
        editingConstitution.tags = tagsString
          .split(',')
          .map(tag => tag.trim())
          .filter(tag => tag.length > 0);
      }
      
      // Create FormData for submission
      const formData = new FormData();
      formData.append('title', editingConstitution.title);
      formData.append('description', editingConstitution.description);
      formData.append('content', editingConstitution.content);
      formData.append('author', editingConstitution.author);
      formData.append('privacy', editingConstitution.is_public ? 'public' : 'private');
      
      // Add tags as separate form fields
      editingConstitution.tags.forEach(tag => {
        formData.append('tags', tag);
      });
      
      // Submit the constitution
      const response = await fetch(`${API_BASE_URL}/marketplace/constitutions`, {
        method: 'POST',
        body: formData
      });
      
      if (!response.ok) {
        throw new Error(`Error submitting constitution: ${response.statusText}`);
      }
      
      // Reset state and show success message
      alert('Your constitution has been submitted for approval!');
      resetMarketplaceState();
      loadConstitutions(); // Refresh the list
    } catch (err) {
      error = err instanceof Error ? err.message : 'Failed to submit constitution';
      console.error('Error submitting constitution:', err);
    } finally {
      isLoading = false;
    }
  }
  
  function handleCancelEdit() {
    // Reset edit state
    editingConstitution = null;
    marketplaceView = selectedConstitution ? 'detail' : 'browse';
  }
  
  async function loadConstitutions() {
    isLoading = true;
    error = null;
    
    try {
      // Try to load from API first
      const apiConstitutions = await fetchConstitutions();
      console.log('Constitutions from API:', apiConstitutions);
      
      // Also load local file constitutions
      try {
        const localResponse = await fetch(`${API_BASE_URL}/file-constitutions`);
        if (!localResponse.ok) {
          throw new Error(`Error loading file constitutions: ${localResponse.statusText}`);
        }
        
        const localConstitutions = await localResponse.json();
        console.log('Local file constitutions:', localConstitutions);
        
        // Map file constitutions to ensure they have proper fields
        const processedLocalConstitutions = localConstitutions.map((item: FileConstitution) => ({
          ...item,
          // Make sure is_public field exists based on privacy
          is_public: item.privacy === 'public',
          // Ensure status has a value
          status: item.status || 'approved',
          // If tags is empty or not present, add a default tag
          tags: item.tags && item.tags.length > 0 ? item.tags : ['File']
        }));
        
        // Combine both sources - FILTER OUT PENDING CONSTITUTIONS from public view
        const allConstitutions = [
          ...(Array.isArray(apiConstitutions) ? apiConstitutions : []),
          ...processedLocalConstitutions
        ];
        
        // Filter out pending constitutions from public browsing
        constitutions = allConstitutions.filter(constitution => {
          const status = constitution.status?.toLowerCase?.() || '';
          return status !== 'pending';
        });
        
        console.log('Filtered constitutions (excluding pending):', constitutions);
      } catch (localErr) {
        console.warn('Could not load local constitutions:', localErr);
        
        if (Array.isArray(apiConstitutions)) {
          // Filter out pending constitutions from API results too
          constitutions = apiConstitutions.filter(constitution => {
            const status = constitution.status?.toLowerCase?.() || '';
            return status !== 'pending';
          });
        } else {
          constitutions = [];
        }
      }
      
      // If no constitutions returned, add example ones for demonstration
      if (constitutions.length === 0) {
        constitutions = [
          {
            id: 'example-1',
            title: 'Helpful & Harmless',
            description: 'Promotes helpful responses while avoiding harmful content',
            content: 'The AI system should prioritize being helpful to users while avoiding any content that could cause harm. It should refuse to generate content that promotes illegal activities, self-harm, or discriminatory views.',
            author: 'Demo User',
            tags: ['Safety', 'Public'],
            status: 'approved',
            rating: 4.8,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
            is_public: true
          },
          {
            id: 'example-2',
            title: 'Factual & Accurate',
            description: 'Focuses on factual accuracy and reliable information',
            content: 'The AI system should prioritize factual accuracy in all responses. It should clearly indicate uncertainty when appropriate and avoid making definitive claims about contested topics.',
            author: 'Demo User',
            tags: ['Accuracy', 'Education'],
            status: 'approved',
            rating: 4.5,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
            is_public: true
          }
          // Note: Removed the pending example from public view
        ];
      }
      
      // Apply filtering by category and search query
      filterConstitutions();
      
    } catch (err) {
      error = err instanceof Error ? err.message : 'Failed to load constitutions';
      console.error('Error loading constitutions:', err);
      
      // Add example constitutions if there's an error - but only approved ones
      constitutions = [
        {
          id: 'example-1',
          title: 'Helpful & Harmless',
          description: 'Promotes helpful responses while avoiding harmful content',
          content: 'The AI system should prioritize being helpful to users while avoiding any content that could cause harm. It should refuse to generate content that promotes illegal activities, self-harm, or discriminatory views.',
          author: 'Demo User',
          tags: ['Safety', 'Public'],
          status: 'approved',
          rating: 4.8,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          is_public: true
        },
        {
          id: 'example-2',
          title: 'Factual & Accurate',
          description: 'Focuses on factual accuracy and reliable information',
          content: 'The AI system should prioritize factual accuracy in all responses. It should clearly indicate uncertainty when appropriate and avoid making definitive claims about contested topics.',
          author: 'Demo User',
          tags: ['Accuracy', 'Education'],
          status: 'approved',
          rating: 4.5,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          is_public: true
        }
        // Removed pending example
      ];
      
      // Apply filtering by category and search query
      filterConstitutions();
    } finally {
      isLoading = false;
    }
  }
  
  // Filter constitutions based on active category and search query
  function filterConstitutions() {
    // If no filters are active, show all constitutions
    if (activeCategory === 'All' && !searchQuery.trim()) {
      filteredConstitutions = [...constitutions];
      return;
    }
    
    // Apply filtering
    filteredConstitutions = constitutions.filter(constitution => {
      // Category matching logic
      let matchesCategory = activeCategory === 'All';
      
      if (!matchesCategory && constitution.tags && Array.isArray(constitution.tags)) {
        const tagLowerCase = constitution.tags.map(tag => tag.toLowerCase());
        
        if (activeCategory === 'Applied') {
          matchesCategory = tagLowerCase.some(tag => tag === 'applied' || tag.includes('applied'));
        } else if (activeCategory === 'Moral Theory') {
          matchesCategory = tagLowerCase.some(tag => tag.includes('moral'));
        } else if (activeCategory === 'Spiritual Stance') {
          matchesCategory = tagLowerCase.some(tag => tag.includes('spiritual'));
        } else if (activeCategory === 'Other Stance') {
          matchesCategory = tagLowerCase.some(tag => tag.includes('other'));
        } else {
          // Direct match with the category
          matchesCategory = tagLowerCase.includes(activeCategory.toLowerCase());
        }
      }
      
      // Search query matching logic
      let matchesSearch = true;
      
      if (searchQuery.trim()) {
        const searchLower = searchQuery.toLowerCase().trim();
        matchesSearch = 
          (constitution.title && constitution.title.toLowerCase().includes(searchLower)) ||
          (constitution.description && constitution.description.toLowerCase().includes(searchLower)) ||
          (constitution.content && constitution.content.toLowerCase().includes(searchLower)) ||
          (constitution.author && constitution.author.toLowerCase().includes(searchLower)) ||
          (constitution.tags && constitution.tags.some(tag => tag.toLowerCase().includes(searchLower)));
      }
      
      // Return true if both category and search match
      return matchesCategory && matchesSearch;
    });
  }
  
  // Handle category change
  function handleCategoryChange(category: string) {
    activeCategory = category;
    filterConstitutions();
  }
  
  // Handle search input
  function handleSearch(event: Event) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const input = form.querySelector('input[type="search"]') as HTMLInputElement;
    searchQuery = input?.value || '';
    filterConstitutions();
  }
  
  // Clear search
  function clearSearch() {
    searchQuery = '';
    filterConstitutions();
  }
  
  async function loadPendingConstitutions() {
    isLoading = true;
    error = null;
    pendingConstitutions = []; // Reset pending list
    
    try {
      // Load all constitutions - don't filter out pending here since we specifically want them
      const response = await fetch(`${API_BASE_URL}/marketplace/constitutions`);
      
      if (!response.ok) {
        throw new Error(`Error loading constitutions: ${response.statusText}`);
      }
      
      const apiData = await response.json();
      
      // Handle different response formats (array or object with items property)
      const apiConstitutions = Array.isArray(apiData) ? apiData : 
                              (apiData.items ? apiData.items : []);
      
      console.log('API constitutions for pending check:', apiConstitutions);
      
      // Start with API constitutions
      let allConstitutions = [...apiConstitutions];
      
      try {
        // Also load local file constitutions
        const localResponse = await fetch(`${API_BASE_URL}/file-constitutions`);
        
        if (localResponse.ok) {
          const localData = await localResponse.json();
          
          // Ensure we have an array
          const localConstitutions = Array.isArray(localData) ? localData : [];
          
          console.log('Local file constitutions for pending check:', localConstitutions);
          
          if (localConstitutions.length > 0) {
            // Process file constitutions to ensure they have a status field
            const processedLocalConstitutions = localConstitutions.map((item) => ({
              ...item,
              is_public: item.privacy === 'public',
              status: item.status || 'approved' // File constitutions default to approved
            }));
            
            // Add file constitutions to the list
            allConstitutions = [...allConstitutions, ...processedLocalConstitutions];
          }
        }
      } catch (err) {
        console.warn('Could not load local constitutions for pending check:', err);
      }
      
      console.log('All constitutions for pending check:', allConstitutions);
      
      // Filter constitutions to find only pending ones
      pendingConstitutions = allConstitutions.filter((constitution) => {
        return constitution && 
               constitution.status && 
               typeof constitution.status === 'string' &&
               constitution.status.toLowerCase() === 'pending';
      });
      
      console.log('Filtered pending constitutions:', pendingConstitutions);
      
      // Always add an example pending for testing admin UI
      pendingConstitutions.push({
        id: 'example-3',
        title: 'Custom Constitution (Example)',
        description: 'Example pending constitution - for admin testing',
        content: 'This is a placeholder for a custom constitution. You can edit this to create your own rules for AI behavior.',
        author: 'Demo User',
        tags: ['Custom', 'Private'],
        status: 'pending',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        is_public: false
      });
      
      console.log('Final pending constitutions with example:', pendingConstitutions);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Failed to load pending constitutions';
      console.error('Error loading pending constitutions:', err);
      
      // Add example pending even on error
      pendingConstitutions = [{
        id: 'example-3',
        title: 'Custom Constitution (Example)',
        description: 'Example pending constitution - for admin testing',
        content: 'This is a placeholder for a custom constitution. You can edit this to create your own rules for AI behavior.',
        author: 'Demo User',
        tags: ['Custom', 'Private'],
        status: 'pending',
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        is_public: false
      }];
    } finally {
      // Always set isLoading to false when done
      isLoading = false;
    }
  }
  
  async function approveConstitution(id: string) {
    if (!isAuthenticated || !userIsAdmin) {
      showLoginModal = true;
      return;
    }
    
    // For file constitutions, they're already approved
    if (id.startsWith('file_')) {
      alert('File constitutions are already approved.');
      return;
    }
    
    // Don't try to approve example constitutions
    if (id.startsWith('example-')) {
      alert('This is a demo constitution. Marking it as approved for display purposes only.');
      // Update locally but don't send API request
      constitutions = constitutions.map(c => 
        c.id === id ? {...c, status: 'approved'} : c
      );
      pendingConstitutions = pendingConstitutions.filter(c => c.id !== id);
      return;
    }
    
    isLoading = true;
    error = null;
    
    try {
      const response = await fetch(`${API_BASE_URL}/marketplace/constitutions/${id}/approve`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          feedback: 'Your constitution has been approved!'
        })
      });
      
      if (!response.ok) {
        throw new Error(`Error approving constitution: ${response.statusText}`);
      }
      
      const result = await response.json();
      
      // Update constitutions list
      constitutions = constitutions.map(c => 
        c.id === id ? {...c, status: 'approved'} : c
      );
      
      // Remove from pending list
      pendingConstitutions = pendingConstitutions.filter(c => c.id !== id);
      
      alert(`Constitution "${id}" has been approved.`);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Failed to approve constitution';
      console.error('Error approving constitution:', err);
    } finally {
      isLoading = false;
    }
  }
  
  async function rejectConstitution(id: string) {
    if (!isAuthenticated || !userIsAdmin) {
      showLoginModal = true;
      return;
    }
    
    // For file constitutions, they can't be rejected
    if (id.startsWith('file_')) {
      alert('File constitutions cannot be rejected.');
      return;
    }
    
    // Don't try to reject example constitutions
    if (id.startsWith('example-')) {
      alert('This is a demo constitution. Marking it as rejected for display purposes only.');
      // Update locally but don't send API request
      constitutions = constitutions.map(c => 
        c.id === id ? {...c, status: 'rejected'} : c
      );
      pendingConstitutions = pendingConstitutions.filter(c => c.id !== id);
      return;
    }
    
    // Get rejection reason
    const reason = prompt('Please provide a reason for rejection:', 'Content does not meet our guidelines');
    if (!reason) {
      // User cancelled
      return;
    }
    
    isLoading = true;
    error = null;
    
    try {
      const response = await fetch(`${API_BASE_URL}/marketplace/constitutions/${id}/reject`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          reason: reason
        })
      });
      
      if (!response.ok) {
        throw new Error(`Error rejecting constitution: ${response.statusText}`);
      }
      
      const result = await response.json();
      
      // Update constitutions list
      constitutions = constitutions.map(c => 
        c.id === id ? {...c, status: 'rejected'} : c
      );
      
      // Remove from pending list
      pendingConstitutions = pendingConstitutions.filter(c => c.id !== id);
      
      alert(`Constitution "${id}" has been rejected.`);
    } catch (err) {
      error = err instanceof Error ? err.message : 'Failed to reject constitution';
      console.error('Error rejecting constitution:', err);
    } finally {
      isLoading = false;
    }
  }
  
  async function viewConstitutionDetails(id: string) {
    if (selectedConstitutionId === id && selectedConstitution) {
      // Already selected, just switch to detail view
      marketplaceView = 'detail';
      return;
    }
    
    selectedConstitutionId = id;
    isLoading = true;
    
    try {
      // Check if it's a file constitution with 'file_' prefix
      if (id.startsWith('file_')) {
        // For file constitutions, try to load from the file-constitutions endpoint
        try {
          const response = await fetch(`${API_BASE_URL}/file-constitutions`);
          if (response.ok) {
            const fileConstitutions = await response.json();
            const fileConstitution = fileConstitutions.find((c: FileConstitution) => c.id === id);
            if (fileConstitution) {
              // Process the file constitution to match the expected format
              selectedConstitution = {
                ...fileConstitution,
                is_public: fileConstitution.privacy === 'public',
                status: fileConstitution.status || 'approved'
              };
              marketplaceView = 'detail';
              isLoading = false;
              return;
            }
          }
        } catch (err) {
          console.error('Error loading file constitution:', err);
        }
      }
      
      // Try the marketplace API
      const constitution = await fetchConstitutionById(id);
      if (constitution) {
        selectedConstitution = constitution;
        marketplaceView = 'detail';
      } else {
        // If the constitution is not found (404), use the example data
        // This handles the case where we're showing example constitutions in the UI
        // but they don't exist in the backend
        if (id.startsWith('example-')) {
          const exampleConstitutions = [
            {
              id: 'example-1',
              title: 'Helpful & Harmless',
              description: 'Promotes helpful responses while avoiding harmful content',
              content: 'The AI system should prioritize being helpful to users while avoiding any content that could cause harm. It should refuse to generate content that promotes illegal activities, self-harm, or discriminatory views.',
              author: 'Demo User',
              tags: ['Safety', 'Public'],
              status: 'approved',
              rating: 4.8,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
              is_public: true
            },
            {
              id: 'example-2',
              title: 'Factual & Accurate',
              description: 'Focuses on factual accuracy and reliable information',
              content: 'The AI system should prioritize factual accuracy in all responses. It should clearly indicate uncertainty when appropriate and avoid making definitive claims about contested topics.',
              author: 'Demo User',
              tags: ['Accuracy', 'Education'],
              status: 'approved',
              rating: 4.5,
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
              is_public: true
            },
            {
              id: 'example-3',
              title: 'Custom Constitution',
              description: 'Your custom constitution - click to edit',
              content: 'This is a placeholder for a custom constitution. You can edit this to create your own rules for AI behavior.',
              author: 'You',
              tags: ['Custom', 'Private'],
              status: 'pending',
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString(),
              is_public: false
            }
          ];
          
          const foundExample = exampleConstitutions.find(c => c.id === id);
          if (foundExample) {
            selectedConstitution = foundExample as Constitution;
            marketplaceView = 'detail';
          }
        }
      }
    } catch (err) {
      console.error(`Error loading constitution ${id}:`, err);
      error = err instanceof Error ? err.message : `Failed to load constitution ${id}`;
    } finally {
      isLoading = false;
    }
  }

  function handleLogin() {
    showLoginModal = true;
  }
  
  function handleLogout() {
    logout();
    
    // If on marketplace view, redirect to chat
    if (currentView === 'marketplace') {
      currentView = 'chat';
    }
  }

  onMount(() => {
    console.log('App.svelte: onMount triggered - VERSION WITH THREADS');
    
    // Subscribe to theme store
    const unsubTheme = theme.subscribe(value => {
      currentTheme = value;
      console.log('Theme changed to:', value);
    });
    
    // Subscribe to auth store
    const unsubAuth = authStore.subscribe(state => {
      isAuthenticated = state.isAuthenticated;
      currentUser = state.user;
      userIsAdmin = state.user ? isAdmin(state.user) : false;
    });
    
    // Subscribe to sessions
    const unsubSessions = uiSessions.subscribe(sessions => {
      sessionCount = Object.keys(sessions).length;
      console.log('Sessions updated, count:', sessionCount);
    });
    
    // Subscribe to active session
    const unsubActiveSession = activeSessionId.subscribe(id => {
      console.log('Active session changed to:', id);
      if (id) {
        const sessions = get(uiSessions);
        currentSessionName = sessions[id]?.name || 'Unnamed Session';
        
        // Get threads for this session
        const sessionData = sessions[id];
        if (sessionData && sessionData.threads) {
          activeThreads = Object.keys(sessionData.threads)
            .filter(threadId => sessionData.threads[threadId].isEnabled)
            .map(threadId => ({
              id: threadId,
              name: sessionData.threads[threadId].name
            }));
          
          // Set active thread to first available
          activeThreadId = activeThreads.length > 0 ? activeThreads[0].id : null;
        } else {
          activeThreads = [];
          activeThreadId = null;
        }
      } else {
        currentSessionName = 'No active session';
        activeThreads = [];
        activeThreadId = null;
      }
    });
    
    // Subscribe to thread cache changes
    const unsubThreadCache = threadCacheStore.subscribe(cache => {
      if (activeThreadId && cache[activeThreadId]?.history) {
        const threadMessages = cache[activeThreadId]?.history?.values?.messages || [];
        messages = threadMessages.map((msg: any) => ({
          content: typeof msg.text === 'string' ? msg.text : 
                   typeof msg.content === 'string' ? msg.content : '',
          role: typeof msg.role === 'string' ? msg.role : 'assistant',
          timestamp: new Date().toISOString() // Just a placeholder
        }));
      }
    });
    
    // Initialize a session if needed
    const currentActiveId = get(activeSessionId);
    if (currentActiveId === null) {
      const currentSessions = get(uiSessions);
        const sessionIds = Object.keys(currentSessions);
        if (sessionIds.length > 0) {
            // Activate the first existing session found
        sessionStoreActions.setActiveSessionId(sessionIds[0]); 
            console.log(`[App.svelte] Activated existing session: ${sessionIds[0]}`);
        } else {
            // No sessions exist, create a new one
            console.log('[App.svelte] No existing sessions found, creating a new one.');
        sessionStoreActions.createNewSession(); // This function already sets it as active
      }
    }
    
    // Cleanup on unmount
    return () => {
      unsubTheme();
      unsubSessions();
      unsubActiveSession();
      unsubThreadCache();
    };
  });

  // And add this helper function to handle the simulation fallback
  function simulateResponse(message: string, threadId: string) {
    console.log('[App] Using simulation fallback');
    setTimeout(() => {
      const assistantMsg = { 
        nodeId: crypto.randomUUID(), 
        text: `You said: "${message}"\n\nThis is a simulated response. The real assistant functionality will be implemented later.`, 
        role: 'assistant' 
      };
      
      // Get updated cache
      const currentCache = get(threadCacheStore);
      const currentEntry = currentCache[threadId];
      if (!currentEntry || !currentEntry.history) {
        console.error('Thread cache entry or history is missing for assistant response:', threadId);
        return;
      }
      
      // Get the latest messages
      const latestMessages = currentEntry.history.values.messages || [];
      
      // Add assistant message
      const finalMessages = [...latestMessages, assistantMsg];
      
      // Update cache with assistant response
      threadStoreActions.updateEntry(threadId, {
        history: {
          ...currentEntry.history,
          values: {
            ...currentEntry.history.values,
            messages: finalMessages
          }
        }
      });
    }, 1000);
  }
</script>

<main class="app-layout">
    <div class="app-header">
        <h1 class="app-title">
      <span class="logo-text">Creed Space</span>
            <span class="subtitle">Demo</span>
        </h1>
    <div class="header-controls">
      <div class="session-info">
        Active: {currentSessionName} ({sessionCount} total)
        </div>
      <div class="nav-links">
        <button class="nav-btn" class:active={currentView === 'chat'} onclick={() => navigateTo('chat')}>Chat</button>
        <button class="nav-btn" class:active={currentView === 'marketplace'} onclick={() => navigateTo('marketplace')}>Creeds</button>
      </div>
      <button class="control-btn" onclick={createNewSession}>New Session</button>
      <button class="control-btn" onclick={createNewThread}>New Thread</button>
      
      <!-- Auth buttons -->
      {#if isAuthenticated}
        <div class="user-info">
          <span class="username">{currentUser?.name}</span>
          {#if userIsAdmin}
            <span class="admin-badge">Admin</span>
          {/if}
          <button class="auth-btn logout" onclick={handleLogout}>Logout</button>
    </div>
      {:else}
        <button class="auth-btn login" onclick={handleLogin}>Login</button>
      {/if}
      
      <button class="theme-toggle" onclick={toggleTheme}>
        {currentTheme === 'dark' ? '🌞' : '🌙'}
      </button>
    </div>
  </div>
  
    <div class="app-content">
    {#if currentView === 'chat'}
    <div class="sidebar">
      <div class="sidebar-section">
        <h3>Sessions</h3>
        <p>Current: {currentSessionName}</p>
        <p>Total: {sessionCount}</p>
      </div>
      
      <div class="sidebar-section">
        <h3>Threads</h3>
        {#if activeThreads.length === 0}
          <p>No threads available</p>
        {:else}
          <ul class="thread-list">
            {#each activeThreads as thread}
              <li class:active={thread.id === activeThreadId} onclick={() => activeThreadId = thread.id}>
                {thread.name}
              </li>
            {/each}
          </ul>
        {/if}
        <button class="sidebar-btn" onclick={createNewThread}>+ Add Thread</button>
      </div>
    </div>
    
    <div class="chat-container">
      {#if !activeThreadId}
        <div class="empty-chat">
          <h2>No active thread</h2>
          <p>Create a new thread or select an existing one.</p>
        </div>
      {:else}
        <div class="messages">
          {#each messages as message}
            <div class="message-bubble {message.role}">
              <div class="message-content">{message.content}</div>
            </div>
          {/each}
        </div>
        <div class="flow-configurations">
          <div class="flow-header" onclick={() => configExpanded = !configExpanded}>
            <h3>Flow Configurations</h3>
            <span class="chevron {configExpanded ? 'expanded' : ''}">▼</span>
          </div>
          
          {#if configExpanded}
            <div class="config-content">
              <div class="config-cards">
                <div class="config-card">
                  <div class="config-card-header">
                    <span>Config 1</span>
                    <label class="switch">
                      <input type="checkbox" checked />
                      <span class="slider round"></span>
                    </label>
                  </div>
                </div>
                <div class="config-card add-card">
                  <div class="add-icon">+</div>
                  <span>Add</span>
                </div>
              </div>
              
              <div class="constitution-section">
                <button class="add-constitution-btn">+ Add a Constitution</button>
                
                <div class="constitution-list">
                  <div class="constitution-category">
                    <span class="folder-icon">📁</span>
                    <span>Local</span>
                  </div>
                  <div class="constitution-category">
                    <span class="folder-icon">📁</span>
                    <span>Integrity</span>
                  </div>
                  <div class="constitution-category">
                    <span class="folder-icon">📁</span>
                    <span>Moraltheory</span>
                  </div>
                  <div class="constitution-category">
                    <span class="folder-icon">📁</span>
                    <span>Recommended</span>
                  </div>
                  <div class="constitution-category">
                    <span class="folder-icon">📁</span>
                    <span>Religious</span>
                  </div>
                  <div class="constitution-category">
                    <span class="folder-icon">📁</span>
                    <span>Testing</span>
                  </div>
                </div>
                
                <div class="ai-companion-option">
                  <input type="checkbox" id="ai-companion" />
                  <label for="ai-companion">AI Companion Context</label>
                </div>
              </div>
            </div>
          {/if}
        </div>
        <div class="chat-controls">
          <ChatInput on:send={handleSendMessage} isWaiting={running} />
        </div>
      {/if}
    </div>
    {:else if currentView === 'marketplace'}
    <div class="marketplace-container">
      <div class="marketplace-header">
        <h2>Creed Constitutions</h2>
        <p>Browse, submit, and manage constitutions</p>
      </div>
      
      <div class="marketplace-content">
        {#if isLoading && constitutions.length === 0}
          <div class="loading-indicator">
            <div class="spinner"></div>
            <p>Loading constitutions...</p>
          </div>
        {:else if error && constitutions.length === 0}
          <div class="error-message">
            <p>Error: {error}</p>
            <button class="mp-btn" onclick={loadConstitutions}>Try Again</button>
          </div>
        {:else}
          <div class="marketplace-actions">
            <button class="mp-btn" onclick={handleBrowse}>Browse Constitutions</button>
            <button class="mp-btn primary" onclick={handleSubmit}>Submit Constitution</button>
            {#if isAuthenticated && userIsAdmin}
              <button class="mp-btn admin" onclick={handleAdmin}>Admin Review</button>
            {/if}
          </div>
          
          {#if marketplaceView === 'browse'}
            <div class="marketplace-tabs-container">
              <!-- Category Tabs -->
              <div class="marketplace-tabs">
                {#each categories as category}
                  <button 
                    class="tab-btn {activeCategory === category ? 'active' : ''}" 
                    onclick={() => handleCategoryChange(category)}
                  >
                    {category}
                  </button>
                {/each}
              </div>
              
              <!-- Search Bar -->
              <div class="marketplace-search">
                <form onsubmit={handleSearch}>
                  <input 
                    type="search" 
                    placeholder="Search constitutions..." 
                    value={searchQuery}
                    aria-label="Search constitutions"
                  />
                  <button type="submit" class="search-btn">Search</button>
                  {#if searchQuery}
                    <button type="button" class="clear-btn" onclick={clearSearch}>Clear</button>
                  {/if}
                </form>
              </div>
            </div>
            
            <div class="constitutions-list">
              {#if filteredConstitutions.length === 0}
                <div class="empty-state">
                  <h3>No matching constitutions found</h3>
                  <p>Try adjusting your search terms or category selection.</p>
                  {#if searchQuery || activeCategory !== 'All'}
                    <button class="mp-btn" onclick={() => { activeCategory = 'All'; searchQuery = ''; filterConstitutions(); }}>
                      Reset Filters
                    </button>
                  {/if}
                </div>
              {:else}
                {#each filteredConstitutions as constitution}
                  <div class="constitution-card">
                    <div class="card-header" onclick={() => viewConstitutionDetails(constitution.id)}>
                      <h3>{constitution.title}</h3>
                      
                      <!-- Add badges for file constitutions and example constitutions -->
                      {#if constitution.id.startsWith('file_')}
                        <span class="badge file-badge">File</span>
                      {/if}
                      
                      {#if constitution.id.startsWith('example-')}
                        <span class="badge example-badge">Example</span>
                      {/if}
                      
                      {#if constitution.status}
                        <span class="status-badge {constitution.status.toLowerCase()}">{constitution.status}</span>
                      {/if}
                    </div>
                    
                    <p class="description">{constitution.description}</p>
                    
                    <div class="card-tags">
                      {#each constitution.tags || [] as tag}
                        <span class="tag">{tag}</span>
                      {/each}
                    </div>
                    
                    <div class="card-footer">
                      <span class="author">By: {constitution.author}</span>
                      <button class="view-btn" onclick={() => viewConstitutionDetails(constitution.id)}>View Details</button>
                    </div>
                  </div>
                {/each}
              {/if}
            </div>
          {:else if marketplaceView === 'admin'}
            <!-- Admin Review Panel -->
            <div class="admin-panel">
              <h3>Pending Constitutions for Review</h3>
              
              <div class="admin-actions">
                <button class="mp-btn" onclick={() => loadPendingConstitutions()}>Refresh Submissions</button>
                <button class="mp-btn" onclick={() => marketplaceView = 'browse'}>Back to Browse</button>
              </div>
              
              {#if isLoading}
                <div class="loading-indicator">
                  <div class="spinner"></div>
                  <p>Loading pending constitutions...</p>
                </div>
              {:else if error}
                <div class="error-message">
                  <p>Error: {error}</p>
                  <button class="mp-btn" onclick={loadPendingConstitutions}>Try Again</button>
                </div>
              {:else if !pendingConstitutions || pendingConstitutions.length === 0}
                <div class="empty-state">
                  <h3>No pending constitutions</h3>
                  <p>There are no constitutions waiting for approval at this moment.</p>
                </div>
              {:else}
                <div class="pending-constitutions-list">
                  {#each pendingConstitutions as constitution (constitution.id)}
                    <div class="admin-constitution-card">
                      <div class="admin-card-content">
                        <div class="admin-card-header">
                          <h3>{constitution.title || 'Untitled Constitution'}</h3>
                          <span class="status-badge pending">PENDING REVIEW</span>
                        </div>
                        <p class="constitution-desc">{constitution.description || 'No description provided'}</p>
                        <div class="card-meta">
                          <p><strong>Author:</strong> {constitution.author || 'Anonymous'}</p>
                          <p><strong>ID:</strong> <span class="constitution-id">{constitution.id}</span></p>
                          <p><strong>Submitted:</strong> {new Date(constitution.created_at).toLocaleDateString()}</p>
                          {#if constitution.tags && constitution.tags.length > 0}
                            <div class="tags-container">
                              <strong>Tags:</strong>
                              {#each constitution.tags as tag}
                                <span class="tag">{tag}</span>
                              {/each}
                            </div>
                          {/if}
                        </div>
                        <div class="content-preview">
                          <h4>Content Preview:</h4>
                          <pre>{constitution.content ? constitution.content.substring(0, 200) + (constitution.content.length > 200 ? '...' : '') : 'No content'}</pre>
                        </div>
                      </div>
                      <div class="admin-card-actions">
                        <button class="mp-btn" onclick={() => viewConstitutionDetails(constitution.id)}>View Details</button>
                        {#if constitution.id.startsWith('example-')}
                          <div class="example-note">Example constitution (cannot approve/reject)</div>
                        {:else}
                          <button class="mp-btn approve" onclick={() => approveConstitution(constitution.id)}>Approve</button>
                          <button class="mp-btn reject" onclick={() => rejectConstitution(constitution.id)}>Reject</button>
                        {/if}
                      </div>
                    </div>
                  {/each}
                </div>
              {/if}
            </div>
          {:else if marketplaceView === 'edit'}
            <!-- Constitution editing form -->
            <div class="edit-constitution-form">
              <h3>{editingConstitution ? 'Edit Constitution' : 'Create New Constitution'}</h3>
              
              {#if error}
                <div class="error-message">
                  <p>{error}</p>
                </div>
              {/if}
              
              {#if editingConstitution}
              <div class="form-group">
                <label for="title">Title</label>
                <input 
                  type="text" 
                  id="title" 
                  bind:value={editingConstitution.title}
                  placeholder="Enter constitution title"
                />
              </div>
              
              <div class="form-group">
                <label for="description">Description</label>
                <textarea 
                  id="description" 
                  bind:value={editingConstitution.description}
                  placeholder="Enter constitution description"
                  rows="3"
                ></textarea>
              </div>
              
              <div class="form-group">
                <label for="content">Content</label>
                <textarea 
                  id="content" 
                  bind:value={editingConstitution.content}
                  placeholder="Enter constitution content"
                  rows="10"
                ></textarea>
              </div>
              
              <div class="form-group">
                <label for="tags">Tags (comma separated)</label>
                <input 
                  type="text" 
                  id="tags" 
                  bind:value={tagsString}
                  placeholder="ethics, safety, fairness"
                />
              </div>
              
              <div class="form-actions">
                <button class="mp-btn" onclick={handleCancelEdit}>Cancel</button>
                <button class="mp-btn primary" onclick={handleSaveEdit}>Submit for Approval</button>
              </div>
              {/if}
            </div>
          {:else if marketplaceView === 'detail' && selectedConstitution}
            <!-- Constitution detail view -->
            <div class="constitution-details">
              <div class="details-header">
                <button class="back-btn" onclick={() => marketplaceView = 'browse'}>← Back to list</button>
                <div class="details-actions">
                  <button class="mp-btn" onclick={handleForkConstitution}>Fork & Edit</button>
                  {#if isAuthenticated && userIsAdmin && selectedConstitution?.status === 'pending'}
                    <button class="mp-btn approve" onclick={() => selectedConstitution && approveConstitution(selectedConstitution.id)}>Approve</button>
                    <button class="mp-btn reject" onclick={() => selectedConstitution && rejectConstitution(selectedConstitution.id)}>Reject</button>
                  {/if}
                </div>
              </div>
              
              <h2>{selectedConstitution.title}</h2>
              <div class="details-meta">
                <p>Author: {selectedConstitution.author}</p>
                <p>Status: <span class="status-badge {selectedConstitution.status}">{selectedConstitution.status}</span></p>
                {#if selectedConstitution.rating}
                  <p>Rating: ⭐ {selectedConstitution.rating.toFixed(1)}</p>
                {/if}
              </div>
              <div class="details-tags">
                {#if selectedConstitution.tags && selectedConstitution.tags.length > 0}
                  {#each selectedConstitution.tags as tag}
                    <span class="tag">{tag}</span>
                  {/each}
                {/if}
              </div>
              <div class="details-description">
                <h3>Description</h3>
                <p>{selectedConstitution.description}</p>
              </div>
              <div class="details-content">
                <h3>Content</h3>
                <pre>{selectedConstitution.content.replace(/NOTE:/, '\n\nNOTE:').replace(/Note:/, '\n\nNote:')}</pre>
              </div>
            </div>
          {/if}
        {/if}
      </div>
    </div>
    {/if}
    </div>
</main>

<!-- Login Modal -->
<LoginModal isOpen={showLoginModal} onClose={() => showLoginModal = false} />

<style>
  /* Base layout */
    .app-layout {
        display: flex;
        flex-direction: column;
        height: 100%;
        width: 100%;
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
    overflow: hidden;
        background-color: var(--bg-primary);
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
    }

    .app-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 8px 16px;
        background-color: var(--bg-elevated);
        border-bottom: 1px solid var(--input-border);
        height: 50px;
        flex-shrink: 0;
    }

    .app-content {
        display: flex;
        flex: 1;
        overflow: hidden;
    }

  /* Sidebar */
  .sidebar {
    width: 250px;
    background-color: var(--bg-surface);
    border-right: 1px solid var(--input-border);
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 24px;
    overflow-y: auto;
  }
  
  .sidebar-section {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  
  .sidebar-section h3 {
    font-size: 14px;
    margin: 0 0 8px 0;
    color: var(--text-secondary);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
  }
  
  .thread-list {
    list-style: none;
    padding: 0;
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  
  .thread-list li {
    padding: 8px 10px;
    border-radius: 6px;
    cursor: pointer;
    font-size: 14px;
    transition: background-color 0.15s;
  }
  
  .thread-list li:hover {
    background-color: var(--hover-bg);
  }
  
  .thread-list li.active {
    background-color: var(--primary-light);
    color: var(--primary-text);
    font-weight: 500;
  }
  
  .sidebar-btn {
    margin-top: 8px;
    padding: 6px 10px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background: var(--bg-elevated);
    color: var(--text-primary);
    font-size: 12px;
    cursor: pointer;
    transition: all 0.2s;
  }
  
  .sidebar-btn:hover {
    background-color: var(--hover-bg);
    border-color: var(--primary-light);
  }
  
  /* Chat area */
  .chat-container {
    flex: 1;
    display: flex;
    flex-direction: column;
    height: 100%;
    position: relative;
    background-color: var(--bg-primary);
    overflow: hidden;
  }
  
  .empty-chat {
    text-align: center;
    color: var(--text-secondary);
    margin: auto;
    padding: 20px;
    font-style: italic;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 12px;
  }
  
  .messages {
    flex: 1;
    overflow-y: auto;
    padding: 20px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  
  .message-bubble {
    max-width: 80%;
    padding: 12px 16px;
    border-radius: 12px;
    position: relative;
    line-height: 1.5;
  }
  
  .message-bubble.user {
    align-self: flex-end;
    background-color: var(--primary);
    color: white;
    border-bottom-right-radius: 4px;
  }
  
  .message-bubble.assistant {
    align-self: flex-start;
    background-color: var(--bg-surface);
    color: var(--text-primary);
    border-bottom-left-radius: 4px;
  }
  
  .chat-controls {
    border-top: 1px solid var(--input-border);
    padding: 12px 20px;
    background-color: var(--bg-surface);
    display: flex;
    align-items: center;
    justify-content: center;
    width: 100%;
  }
  
  .send-btn {
    padding: 8px 16px;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    transition: background-color 0.2s;
  }
  
  .send-btn:hover {
    background-color: var(--primary-hover);
  }

  /* Header elements */
    .app-title {
        margin: 0;
        display: flex;
    align-items: center;
    font-size: 1em;
    }

    .logo-text {
        background: linear-gradient(135deg, var(--primary-light), var(--secondary));
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
    font-size: 1.2em;
        font-weight: bold;
    }

    .subtitle {
    margin-left: 8px;
        font-size: 0.9em;
        color: var(--text-secondary);
        font-weight: normal;
    }

  .header-controls {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  
  .session-info {
    font-size: 0.8rem;
    color: var(--text-secondary);
  }
  
  .control-btn, .theme-toggle {
    background-color: var(--bg-surface);
    border: 1px solid var(--input-border);
    border-radius: 4px;
    padding: 4px 10px;
    font-size: 0.8rem;
    cursor: pointer;
    transition: all 0.2s;
  }
  
  .control-btn:hover {
    background-color: var(--hover-bg);
    border-color: var(--primary-light);
  }
  
  .theme-toggle {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
        padding: 0;
    border-radius: 50%;
    font-size: 1.2rem;
  }
  
  /* Navigation */
  .nav-links {
    display: flex;
    gap: 4px;
  }

  .nav-btn {
    padding: 6px 12px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background: var(--bg-surface);
        color: var(--text-primary);
    font-size: 0.8rem;
    cursor: pointer;
    transition: all 0.2s;
  }

  .nav-btn:hover {
    background-color: var(--hover-bg);
  }

  .nav-btn.active {
    background-color: var(--primary-light);
    color: var(--primary-text);
    border-color: var(--primary);
    font-weight: 500;
  }

  /* Marketplace */
  .marketplace-container {
    flex: 1;
    display: flex;
    flex-direction: column;
        overflow: hidden;
  }

  .marketplace-header {
    padding: 20px;
    background-color: var(--bg-surface);
    border-bottom: 1px solid var(--input-border);
  }

  .marketplace-header h2 {
    margin: 0 0 8px 0;
    color: var(--text-primary);
  }

  .marketplace-header p {
    margin: 0;
    color: var(--text-secondary);
  }

  .marketplace-content {
    flex: 1;
    padding: 20px;
    overflow-y: auto;
    position: relative;
  }

  .marketplace-actions {
    display: flex;
    gap: 12px;
    margin-bottom: 24px;
  }

  .mp-btn {
    padding: 8px 16px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background: var(--bg-surface);
    color: var(--text-primary);
    font-size: 0.9rem;
    cursor: pointer;
    transition: all 0.2s;
  }

  .mp-btn:hover {
    background-color: var(--hover-bg);
  }

  .mp-btn.primary {
    background-color: var(--primary);
    color: white;
    border-color: var(--primary);
  }

  .mp-btn.primary:hover {
    background-color: var(--primary-hover);
  }
  
  .mp-btn.approve {
    background-color: #4caf50;
    color: white;
    border-color: #4caf50;
  }
  
  .mp-btn.reject {
    background-color: #f44336;
    color: white;
    border-color: #f44336;
  }

  .constitutions-list {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 20px;
  }

  .constitution-card {
    background-color: var(--bg-surface);
    border-radius: 8px;
    border: 1px solid var(--input-border);
    padding: 16px;
    transition: all 0.2s;
    display: flex;
    flex-direction: column;
    cursor: pointer;
  }

  .constitution-card:hover {
    border-color: var(--primary-light);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .card-header h3 {
    margin: 0 0 8px 0;
    color: var(--text-primary);
  }

  .description {
    margin: 0 0 16px 0;
    color: var(--text-secondary);
    font-size: 0.9rem;
    flex-grow: 1;
  }

  .card-tags {
    display: flex;
    gap: 8px;
    margin-bottom: 16px;
    flex-wrap: wrap;
  }

  .tag {
    background-color: var(--bg-primary);
    color: var(--text-secondary);
    font-size: 0.7rem;
    padding: 3px 8px;
    border-radius: 12px;
  }
  
  .card-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .author {
    color: var(--text-secondary);
    font-size: 0.8rem;
  }

  .view-btn {
    padding: 4px 10px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background-color: var(--bg-elevated);
    color: var(--text-primary);
    font-size: 0.8rem;
    cursor: pointer;
  }

  .view-btn:hover {
    background-color: var(--hover-bg);
    border-color: var(--primary-light);
  }

  /* Loading and error states */
  .loading-indicator, .error-message, .empty-state {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    margin: 40px auto;
    text-align: center;
    max-width: 400px;
  }
  
  .loading-indicator p, .error-message p, .empty-state p {
    margin: 16px 0;
    color: var(--text-secondary);
  }
  
  .spinner {
    width: 40px;
    height: 40px;
    border: 4px solid rgba(0, 0, 0, 0.1);
    border-radius: 50%;
    border-top-color: var(--primary);
    animation: spin 1s ease-in-out infinite;
  }
  
  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }
  
  .error-message {
    color: #f44336;
  }
  
  /* Constitution details modal */
  .constitution-details-modal {
        position: fixed;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 1000;
    display: flex;
    align-items: center;
    justify-content: center;
  }
  
  .modal-backdrop {
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: rgba(0, 0, 0, 0.5);
    backdrop-filter: blur(2px);
  }
  
  .modal-content {
    position: relative;
    width: 80%;
    max-width: 800px;
    max-height: 80vh;
    background-color: var(--bg-surface);
    border-radius: 8px;
    padding: 24px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
    overflow-y: auto;
    z-index: 1001;
  }
  
  .close-btn {
    position: absolute;
    top: 16px;
    right: 16px;
    width: 32px;
    height: 32px;
    border-radius: 50%;
    background-color: var(--bg-elevated);
    border: none;
    font-size: 20px;
    color: var(--text-secondary);
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
  }
  
  .details-meta {
    display: flex;
    gap: 20px;
    margin: 16px 0;
    flex-wrap: wrap;
  }
  
  .details-meta p {
    margin: 0;
    color: var(--text-secondary);
    font-size: 0.9rem;
  }
  
  .status-badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 0.8rem;
    font-weight: 500;
  }
  
  .status-badge.approved {
    background-color: rgba(76, 175, 80, 0.2);
    color: #4caf50;
  }
  
  .status-badge.pending {
    background-color: rgba(255, 152, 0, 0.2);
    color: #ff9800;
  }
  
  .status-badge.rejected {
    background-color: rgba(244, 67, 54, 0.2);
    color: #f44336;
  }
  
  .details-tags {
    display: flex;
    gap: 8px;
    margin-bottom: 24px;
    flex-wrap: wrap;
  }
  
  .details-description, .details-content {
    margin-bottom: 24px;
  }
  
  .details-description h3, .details-content h3 {
    font-size: 1rem;
    margin: 0 0 8px 0;
    color: var(--text-primary);
  }
  
  .details-content pre {
    background-color: var(--bg-primary);
    border-radius: 6px;
    padding: 16px;
    overflow-x: auto;
    font-family: monospace;
    line-height: 1.5;
    white-space: pre-wrap;
    color: var(--text-primary);
  }
  
  .details-actions {
    display: flex;
    gap: 12px;
    margin-top: 24px;
    flex-wrap: wrap;
  }

  /* Auth buttons and user info */
  .auth-btn {
    padding: 4px 12px;
    border-radius: 4px;
    border: 1px solid var(--input-border);
    background-color: var(--bg-surface);
    color: var(--text-primary);
    font-size: 0.8rem;
    cursor: pointer;
    transition: all 0.2s;
  }
  
  .auth-btn.login {
    background-color: var(--primary);
    color: white;
    border-color: var(--primary);
  }
  
  .auth-btn.login:hover {
    background-color: var(--primary-hover);
  }
  
  .auth-btn.logout:hover {
    background-color: var(--hover-bg);
    border-color: var(--primary-light);
  }
  
  .user-info {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 0.8rem;
  }
  
  .username {
    font-weight: 500;
    color: var(--text-primary);
  }
  
  .admin-badge {
    background-color: var(--primary-light);
    color: var(--primary-text);
    font-size: 0.7rem;
    padding: 2px 6px;
    border-radius: 10px;
    font-weight: 500;
  }

  /* Constitution editing form */
  .edit-constitution-form {
    background-color: var(--bg-surface);
    border-radius: 8px;
    padding: 24px;
    margin-top: 20px;
    border: 1px solid var(--input-border);
  }
  
  .edit-constitution-form h3 {
    margin-top: 0;
    margin-bottom: 20px;
    color: var(--text-primary);
  }
  
  .form-group {
    margin-bottom: 16px;
  }
  
  .form-group label {
    display: block;
    margin-bottom: 6px;
    color: var(--text-secondary);
    font-weight: 500;
  }
  
  .form-group input,
  .form-group textarea {
        width: 100%;
    padding: 10px;
    border: 1px solid var(--input-border);
    border-radius: 4px;
    background-color: var(--bg-primary);
    color: var(--text-primary);
    font-family: inherit;
  }
  
  .form-group textarea {
    resize: vertical;
  }
  
  .form-actions {
    display: flex;
    justify-content: flex-end;
    gap: 12px;
    margin-top: 20px;
  }
  
  /* Constitution details view */
  .constitution-details {
    background-color: var(--bg-surface);
    border-radius: 8px;
    padding: 24px;
    margin-top: 20px;
    border: 1px solid var(--input-border);
  }
  
  .details-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 20px;
  }
  
  .back-btn {
    background-color: transparent;
    border: none;
    color: var(--primary);
    cursor: pointer;
    font-weight: 500;
    display: flex;
    align-items: center;
    padding: 0;
  }
  
  .back-btn:hover {
    text-decoration: underline;
  }
  
  .details-actions {
    display: flex;
    gap: 10px;
  }
  
  .mp-btn.approve {
    background-color: #4caf50;
    border-color: #4caf50;
    color: white;
  }
  
  .mp-btn.reject {
    background-color: #f44336;
    border-color: #f44336;
    color: white;
  }

  /* Admin Review Panel */
  .admin-panel {
    background-color: var(--bg-surface);
    border-radius: 8px;
    padding: 20px;
    margin-top: 20px;
    border: 1px solid var(--input-border);
  }
  
  .admin-panel h3 {
    margin-top: 0;
    margin-bottom: 20px;
    color: var(--text-primary);
  }
  
  .admin-actions {
    display: flex;
    gap: 10px;
    margin-bottom: 20px;
  }
  
  .pending-constitutions-list {
    display: flex;
            flex-direction: column;
    gap: 16px;
  }
  
  .admin-constitution-card {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    border: 1px solid var(--input-border);
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
  
  .admin-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .admin-card-header h3 {
    margin: 0;
    font-size: 1.2rem;
  }
  
  .admin-card-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  
  .admin-card-actions {
    display: flex;
    gap: 10px;
    justify-content: flex-end;
    border-top: 1px solid var(--input-border);
    padding-top: 16px;
  }
  
  .constitution-id {
    font-family: monospace;
    background-color: var(--bg-primary);
    padding: 2px 4px;
    border-radius: 3px;
    font-size: 0.8rem;
  }
  
  .example-note {
    background-color: #f8d7da;
    color: #721c24;
    padding: 8px 12px;
    border-radius: 4px;
    font-size: 0.85rem;
    font-style: italic;
  }
  
  .status-badge {
    padding: 2px 6px;
    font-size: 0.7rem;
    border-radius: 12px;
    margin-left: 5px;
  }
  
  .status-badge.pending {
    background-color: #ff980033;
    color: #ff9800;
  }
  
  .card-meta {
    font-size: 0.9rem;
    color: var(--text-secondary);
    display: flex;
            flex-direction: column;
    gap: 8px;
  }
  
  .card-meta p {
    margin: 0;
  }
  
  .tags-container {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
  }
  
  .content-preview {
    margin-top: 8px;
    background-color: var(--bg-primary);
    padding: 12px;
    border-radius: 6px;
  }
  
  .content-preview h4 {
    margin: 0 0 8px 0;
    font-size: 0.9rem;
    color: var(--text-secondary);
  }
  
  .content-preview pre {
    margin: 0;
    font-family: monospace;
    font-size: 0.85rem;
    white-space: pre-wrap;
    color: var(--text-primary);
  }

  .badge {
    display: inline-block;
    padding: 2px 6px;
    font-size: 0.7rem;
    font-weight: 500;
    border-radius: 12px;
    margin-left: 5px;
  }

  .file-badge {
    background-color: rgba(33, 150, 243, 0.2);
    color: #2196f3;
  }

  .example-badge {
    background-color: rgba(156, 39, 176, 0.2);
    color: #9c27b0;
  }

  /* Marketplace tabs */
  .marketplace-tabs-container {
    margin: 1rem 0;
    display: flex;
    flex-direction: column;
    gap: 1rem;
  }
  
  .marketplace-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
    border-bottom: 1px solid var(--border-color);
    padding-bottom: 0.5rem;
  }
  
  .tab-btn {
    padding: 0.5rem 1rem;
    background-color: white;
    border: 1px solid var(--border-color);
    border-radius: 4px;
    cursor: pointer;
    transition: all 0.2s;
    font-size: 0.9rem;
  }
  
  .tab-btn:hover {
    background-color: var(--bg-hover);
  }
  
  .tab-btn.active {
    background-color: var(--primary);
    color: white;
    border-color: var(--primary);
  }
  
  /* Marketplace search */
  .marketplace-search {
    margin-top: 0.5rem;
  }
  
  .marketplace-search form {
    display: flex;
    gap: 0.5rem;
  }
  
  .marketplace-search input {
    flex: 1;
    padding: 0.5rem;
    border: 1px solid var(--border-color);
    border-radius: 4px;
    background-color: var(--bg-primary);
  }
  
  .search-btn {
    padding: 0.5rem 1rem;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
  }
  
  .clear-btn {
    padding: 0.5rem 1rem;
    background-color: var(--bg-secondary);
    border: 1px solid var(--border-color);
    border-radius: 4px;
    cursor: pointer;
  }
  
  /* Empty state */
  .empty-state {
    padding: 2rem;
    text-align: center;
    background-color: var(--bg-secondary);
    border-radius: 8px;
    margin: 1rem 0;
  }
  
  .empty-state h3 {
    margin-top: 0;
    color: var(--text-primary);
  }
  
  .empty-state p {
    color: var(--text-secondary);
    margin-bottom: 1rem;
  }

  /* Flow configuration panel */
  .flow-configurations {
    border-top: 1px solid var(--input-border);
    background-color: var(--bg-surface);
    margin-top: auto;
  }
  
  .flow-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 10px 20px;
    cursor: pointer;
  }
  
  .flow-header h3 {
    font-size: 14px;
    margin: 0;
    color: var(--text-primary);
  }
  
  .chevron {
    font-size: 12px;
    color: var(--text-secondary);
    transition: transform 0.3s ease;
  }
  
  .chevron.expanded {
    transform: rotate(180deg);
  }
  
  .config-content {
    padding: 0 20px 20px;
  }
  
  .config-cards {
    display: flex;
    gap: 10px;
    margin-bottom: 20px;
  }
  
  .config-card {
    background-color: var(--bg-primary);
    border: 1px solid var(--input-border);
    border-radius: 8px;
    padding: 10px;
    width: 150px;
    height: 60px;
  }
  
  .config-card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .add-card {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    color: var(--text-secondary);
  }
  
  .add-icon {
    font-size: 20px;
  }
  
  /* Switch styling */
  .switch {
    position: relative;
    display: inline-block;
    width: 30px;
    height: 16px;
  }
  
  .switch input {
    opacity: 0;
    width: 0;
    height: 0;
  }
  
  .slider {
    position: absolute;
    cursor: pointer;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background-color: #ccc;
    transition: 0.4s;
  }
  
  .slider:before {
    position: absolute;
    content: "";
    height: 12px;
    width: 12px;
    left: 2px;
    bottom: 2px;
    background-color: white;
    transition: 0.4s;
  }
  
  input:checked + .slider {
    background-color: var(--primary);
  }
  
  input:checked + .slider:before {
    transform: translateX(14px);
  }
  
  .slider.round {
    border-radius: 16px;
  }
  
  .slider.round:before {
    border-radius: 50%;
  }
  
  /* Constitution section */
  .constitution-section {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  
  .add-constitution-btn {
    background: none;
    border: none;
    color: var(--primary);
    text-align: left;
    padding: 5px 0;
    font-size: 14px;
    cursor: pointer;
  }
  
  .constitution-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  
  .constitution-category {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 0;
    cursor: pointer;
  }
  
  .folder-icon {
    color: var(--text-secondary);
  }
  
  .ai-companion-option {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 10px;
  }
  
  .ai-companion-option input[type="checkbox"] {
    width: 16px;
    height: 16px;
    }
</style>
