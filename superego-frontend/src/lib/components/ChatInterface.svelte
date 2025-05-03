<script lang="ts">
  // Import stores and actions
  import { globalError, running, activeStoreActions } from "$lib/state/active.svelte";
  import { uiSessions, activeSessionId, threadIdsWithBackendHistory, sessionStoreActions } from "../state/session.svelte";
  import { threadCacheStore, threadStoreActions } from "../state/threads.svelte"; 
  import { uiStore } from "../state/ui.svelte"; // Assuming this follows the new pattern too

  import Icon from '@iconify/svelte'; 
  const ICON_CHAT = 'fluent:chat-24-regular';
  import { sendUserMessage } from "../services/chat.svelte";
  import { getLatestHistory } from "../api/rest/api";
  import ChatInput from "./ChatInput.svelte";
  import ChatView from "./ChatView.svelte";
  import Paginator from "./Paginator.svelte";
  import { MarketplacePage } from "./marketplace";
  import { get } from 'svelte/store'; 
  import type { UIMessage } from '../../global.d.ts'; 
  import { messageStore } from '$lib/state/messages.svelte'; 
  import { apiKeyStore } from '$lib/state/apiKey.svelte';
  import { onMount } from 'svelte';

  // --- Constants ---
  const MIN_CHAT_VIEW_WIDTH = 400;

  // Use $state for reactive variables with proper types
  let currentSessionId = $state<string | null>(null);
  let currentUiSessions = $state<Record<string, any>>({});
  let isRunning = $state<boolean>(false);
  let knownHistory = $state<string[]>([]);
  let showMarketplace = $state<boolean>(false);
  
  // Effect to update state from stores
  $effect(() => {
    currentSessionId = get(activeSessionId);
    currentUiSessions = get(uiSessions);
    isRunning = get(running);
    knownHistory = get(threadIdsWithBackendHistory);
    showMarketplace = get(uiStore).showMarketplace;
  });

  // --- Reactive State Derivations ---
  let currentSessionState = $derived(currentSessionId ? currentUiSessions[currentSessionId] : null);
  let activeThreadIds = $derived(currentSessionState?.threads ? Object.keys(currentSessionState.threads).filter(id => currentSessionState!.threads[id].isEnabled) : []);
  let activeThreadId = $derived(activeThreadIds.length > 0 ? activeThreadIds[0] : null);
  
  // Derive messages based on the active thread
  let threadCache = $state<Record<string, any>>({});
  $effect(() => {
    threadCache = get(threadCacheStore);
  });
  
  let activeThreadMessages = $derived(activeThreadId ? threadCache[activeThreadId]?.history?.values?.messages ?? [] : []);
  let noMessages = $derived(activeThreadMessages.length === 0);

  onMount(() => {
    // Subscribe to the API key store
    const unsubscribeApiKey = apiKeyStore.subscribe((value) => {
      // currentApiKey = value.apiKey || ''; // Likely not needed directly here
    });
    
    // Clean up subscriptions when the component is destroyed
    return () => {
      if (unsubscribeApiKey) unsubscribeApiKey();
    };
  });

  // --- Event Handlers ---
  async function handleSend(event: CustomEvent<{ content: string }>) {
    const userInput = event.detail.content.trim();
    if (!userInput || isRunning) return; 

    if (!currentSessionId) {
      console.error("[ChatInterface] Cannot send: No active session ID.");
      activeStoreActions.setGlobalError("No active session selected."); 
      return;
    }

    try {
      console.log("[ChatInterface] Sending message:", userInput);
      activeStoreActions.setRunning(true); 
      await sendUserMessage(userInput);
    } catch (error) {
      console.error('[ChatInterface] Error sending message:', error);
      const errorMsg = error instanceof Error ? error.message : String(error);
      activeStoreActions.setGlobalError(`Failed to send message: ${errorMsg}`); 
    } finally {
      activeStoreActions.setRunning(false);
    }
  }
  
  // History loading effect
  $effect(() => {
    const threads = activeThreadIds; 
    if (!threads || threads.length === 0) return;

    for (const threadId of threads) {
        const threadCache = get(threadCacheStore); // Use get() for store value inside async
        const currentEntry = threadCache[threadId];
        const isKnown = knownHistory.includes(threadId);

        if (isKnown && (!currentEntry || (!currentEntry.history && currentEntry.status !== 'fetchingHistory' && currentEntry.status !== 'streaming'))) {
            (async () => {
                try {
                    threadStoreActions.updateEntry(threadId, { status: 'fetchingHistory', error: null }); // Use action
                    const historyResult = await getLatestHistory(threadId);
                    threadStoreActions.updateEntry(threadId, { history: historyResult, status: 'idle' }); // Use action
                } catch (error: any) {
                    console.error(`Error loading history for thread ${threadId}:`, error);
                    threadStoreActions.updateEntry(threadId, { error: `Failed history load: ${error.message}`, status: 'error' }); // Use action
                }
            })(); 
        }
    }
  });

</script>

{#if showMarketplace}
  <div class="marketplace-container">
    <MarketplacePage />
  </div>
{:else}
  <div class="chat-container" class:running={isRunning}>
    <!-- Empty State -->
    {#if noMessages /* && Check if config selected if needed */}
      <div class="empty-chat">
        <div class="empty-chat-icon">
          <Icon icon={ICON_CHAT} />
        </div>
        <h2>Start a new conversation</h2>
        <p>Start typing below.</p>
      </div>
    {/if}

    <!-- Messages Display -->
    {#if activeThreadId}
      <ChatView threadId={activeThreadId} /> 
    {:else}
      <!-- Optional: Show a message if no thread is active -->
      <div class="empty-chat">
        <p>No active thread selected in this session.</p>
      </div>
    {/if}
    <Paginator />
    <ChatInput on:send={handleSend} disabled={isRunning} />
  </div>
{/if}

<style lang="scss">
  @use "../styles/mixins" as *;

  .chat-container {
    flex: 1;
    display: flex;
    flex-direction: column;
    height: 100%;
    position: relative;
    background-color: var(--bg-primary);
    border-radius: 0;
    overflow: hidden;
  }

  .marketplace-container {
    flex: 1;
    height: 100%;
    overflow-y: auto;
    background-color: var(--bg-primary);
    @include custom-scrollbar(
      $track-bg: var(--bg-primary),
      $thumb-bg: var(--primary-light),
      $width: 6px
    );
  }

  .empty-chat {
    text-align: center;
    color: var(--text-secondary);
    margin: auto; /* Center vertically and horizontally */
    padding: var(--space-xl);
    font-style: italic;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: var(--space-sm);
  }
</style>
