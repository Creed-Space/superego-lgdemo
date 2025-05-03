<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { scale } from "svelte/transition";

  import IconLoading from "~icons/fluent/arrow-sync-circle-24-regular";
  import IconSend from "~icons/fluent/send-24-regular";

  // --- Component State ---
  let userInput = $state("");
  let inputHeight = $state("50px"); // Default height, also using $state
  let inputElement: HTMLTextAreaElement | null = $state(null);
  let isExpanded = $state(false);

  // --- Props (using $props for Svelte 5 runes mode) ---
  let { 
    isWaiting = false, 
    disabled = false, 
    placeholder = "Type a message..."
  } = $props<{ 
    isWaiting?: boolean; // Keep isWaiting for the loading icon
    disabled?: boolean; 
    placeholder?: string;
  }>();

  // Event dispatcher for the message event
  const dispatch = createEventDispatcher<{
    send: { content: string };
  }>();

  // --- Dispatcher ---

  // --- Event Handlers & Logic ---
  function adjustTextareaHeight() {
    if (!inputElement) return;
    
    // Reset height to get correct scrollHeight
    inputElement.style.height = "auto";
    
    // Set new height (with 20px padding to avoid scrollbar flash)
    const newHeight = Math.min(Math.max(inputElement.scrollHeight, 50), 150);
    inputHeight = `${newHeight}px`;
    inputElement.style.height = inputHeight;
  }

  function handleInput() {
    adjustTextareaHeight();
  }

  function handleKeydown(event: KeyboardEvent) {
    console.log('[ChatInput] handleKeydown called', event.key);
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  }

  function sendMessage() {
    const message = userInput.trim();
    console.log('[ChatInput] sendMessage called with:', message);
    
    // Use isWaiting for the button's loading state/disabled status
    if (message && !isWaiting && !disabled) { 
      console.log('[ChatInput] Dispatching send event');
      // Dispatch the 'send' event
      dispatch('send', { content: message });
      
      userInput = "";
      // Reset height after clearing
      setTimeout(() => {
        adjustTextareaHeight();
      }, 0);
    } else {
      console.log('[ChatInput] Not dispatching - conditions not met:', { 
        hasMessage: !!message, 
        isWaiting, 
        disabled 
      });
    }
  }

  function handleFocus() {
    isExpanded = true;
  }

  function handleBlur() {
    // Use a small delay to allow the send button click to register before blur collapses the input
    setTimeout(() => {
      if (!userInput.trim()) {
        isExpanded = false;
      }
    }, 150); 
  }
</script>

<form
  class="chat-input-form"
  class:expanded={isExpanded}
  onsubmit={(e) => {
    e.preventDefault();
    sendMessage(); // Call original sendMessage
  }}
>
  <!-- Text Input Area -->
  <div class="textarea-container">
    <textarea
      bind:this={inputElement}
      bind:value={userInput}
      placeholder={placeholder}
      rows={isExpanded ? 3 : 1}
      {disabled}
      onfocus={handleFocus}
      onblur={handleBlur}
      oninput={handleInput}
      onkeydown={handleKeydown}
    ></textarea>
  </div>

  <!-- Submit Button (Shows Loading/Send Icon) -->
  <button
    type="submit"
    disabled={!userInput.trim() || disabled || isWaiting}
    class:loading={isWaiting}
    title={isWaiting ? "Waiting for response..." : "Send message"}
    in:scale|local={{ duration: 150, start: 0.8 }}
  >
    {#if isWaiting}
      <IconLoading class="loading-icon-animate" />
    {:else}
      <IconSend />
    {/if}
  </button>
</form>

<style lang="scss">
  @use "../styles/mixins" as *;

  .chat-input-form {
    width: 100%;
    margin: 0px;
    padding: 0px;
    display: flex;
    gap: var(--space-md);
    transition: all 0.2s ease;
    align-items: space-between;
    justify-content: center;
  }
  .chat-input-form.expanded {
    padding: 0px;
  }
  .textarea-container {
    flex-grow: 1;
    position: relative;
    box-shadow: var(--shadow-sm);
    border-radius: var(--radius-lg);
    transition: all 0.3s ease;
    border: 1px solid var(--input-border);
    background-color: var(--input-bg);
  }
  .expanded .textarea-container {
    box-shadow: var(--shadow-md);
  }
  textarea {
    width: 100%;
    padding: var(--space-md) var(--space-lg);
    padding-right: calc(var(--space-lg) + 10px);
    border: none;
    background-color: transparent;
    color: var(--text-primary);
    border-radius: var(--radius-lg);
    resize: none;
    font-family: inherit;
    font-size: 1em;
    line-height: 1.4;
    max-height: 150px;
    transition: all 0.2s ease;
    overflow-y: auto;
    @include custom-scrollbar(
      $track-bg: transparent,
      $thumb-bg: var(--primary-light),
      $width: 6px
    ); // Use mixin
  }

  // Style the container when the textarea inside it is focused
  .textarea-container:has(:global(textarea:focus)) {
    border-color: var(--input-focus);
    outline: none;
    box-shadow:
      var(--shadow-md),
      0 0 0 2px rgba(157, 70, 255, 0.2);
  }
  textarea:focus {
    outline: none;
  }
  textarea:disabled {
    background-color: var(--bg-surface);
    cursor: not-allowed;
    opacity: 0.7;
  }

  button {
    padding: 0;
    height: 44px;
    width: 44px;
    cursor: pointer;
    align-self: flex-end;
    margin-bottom: var(--space-sm);
    background-color: var(--button-bg, #eee);
    border: 1px solid var(--button-border, #ccc);
    border-radius: var(--radius-pill);
    color: var(--button-text, #333);
    display: flex;
    align-items: center;
    justify-content: center;
    line-height: 1;
    transition:
      background-color 0.2s ease,
      opacity 0.2s ease,
      color 0.2s ease;
  }
  button:disabled {
    cursor: not-allowed;
    opacity: var(--button-disabled-opacity, 0.6);
    background-color: var(--button-disabled-bg, #f5f5f5);
    color: var(--button-disabled-text, #999);
  }
  button:not(:disabled) {
    background-color: var(--success);
    color: #ffffff; /* White text for contrast on green */
    border-color: transparent; /* Remove border when active */
  }
</style>
