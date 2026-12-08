<script lang="ts">
  import { activeStore } from '$lib/state/active.svelte'; // Use $lib alias, remove .ts extension
  import { fade } from 'svelte/transition';

  let isLight = $derived(activeStore.theme === 'light');
  let label = $derived(isLight ? 'Switch to dark mode' : 'Switch to light mode');
</script>

<button 
  type="button"
  class="theme-toggle" 
  onclick={() => activeStore.toggleTheme()}
  title={label} 
  aria-label={label}
>
  <span class="toggle-icon" in:fade={{ duration: 200 }}>
    {#if isLight}
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
      </svg>
    {:else}
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <circle cx="12" cy="12" r="4" />
        <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
      </svg>
    {/if}
  </span>
</button>

<style lang="scss">
  @use '../styles/mixins' as *;

  .theme-toggle {
    @include icon-button($padding: var(--space-sm), $hover-bg: var(--bg-elevated), $hover-color: var(--text-primary)); // Use mixin with specific hover colors
    font-size: 1.2rem; // Keep specific font size
    color: var(--text-primary); // Keep specific initial color

    &:hover {
      // Override mixin hover transform if needed, or add specific ones
      transform: scale(1.06);
    }
  }

  .toggle-icon {
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
</style>
