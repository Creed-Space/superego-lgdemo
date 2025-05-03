import { writable } from 'svelte/store';
import type { ThreadCacheData } from '../../global.d.ts'; // Use updated path

// State specifically related to managing thread data and cache
class ThreadStateStore {
	/**
	 * Central cache holding the latest known state and status for each thread.
	 * Keyed by threadId. NOT persisted.
	 */
	threadCacheStore = $state<Record<string, ThreadCacheData>>({});

	/**
	 * Replaces the entire thread cache with the result of the updater function.
	 * Use with caution, prefer updateEntry for targeted changes.
	 */
	update(updater: (currentCache: Record<string, ThreadCacheData>) => Record<string, ThreadCacheData>) {
		this.threadCacheStore = updater(this.threadCacheStore);
	}

	/**
	 * Sets or replaces a specific entry in the thread cache.
	 */
	setEntry(threadId: string, entryData: ThreadCacheData) {
		this.threadCacheStore = { ...this.threadCacheStore, [threadId]: entryData };
	}

	/**
	 * Merges partial updates into an existing thread cache entry.
	 * If the entry doesn't exist, it logs a warning and initializes it.
	 */
	updateEntry(threadId: string, updates: Partial<ThreadCacheData>) {
		if (this.threadCacheStore[threadId]) {
			this.threadCacheStore[threadId] = { ...this.threadCacheStore[threadId], ...updates };
		} else {
			// It's possible to receive updates for threads not yet fully loaded (e.g., from history)
			// Initialize if missing, but log a warning as it might indicate an unexpected sequence.
			console.warn(`[ThreadStateStore] Initializing non-existent thread cache entry during update: ${threadId}`);
			// Assuming a minimal structure is needed; adjust if a default factory is more appropriate
			this.threadCacheStore[threadId] = { history: null, status: 'idle', error: null, ...updates } as ThreadCacheData;
		}
	}
}

// --- Internal Store ---
const _threadCacheStore = writable<Record<string, ThreadCacheData>>({});

// --- Exported Store (for $ syntax) ---
export const threadCacheStore = { subscribe: _threadCacheStore.subscribe };

// --- Exported Actions ---
export const threadStoreActions = {
	update(updater: (currentCache: Record<string, ThreadCacheData>) => Record<string, ThreadCacheData>) {
		_threadCacheStore.update(updater);
	},

	setEntry(threadId: string, entryData: ThreadCacheData) {
		_threadCacheStore.update(cache => ({ ...cache, [threadId]: entryData }));
	},

	updateEntry(threadId: string, updates: Partial<ThreadCacheData>) {
		_threadCacheStore.update(cache => {
			const currentEntry = cache[threadId];
			if (currentEntry) {
				cache[threadId] = { ...currentEntry, ...updates };
			} else {
				console.warn(`[threadStore] Initializing non-existent thread cache entry during update: ${threadId}`);
				// Initialize with defaults and merge updates
				cache[threadId] = { history: null, status: 'idle', error: null, ...updates } as ThreadCacheData;
			}
			return cache;
		});
	}
};

export const threadStore = new ThreadStateStore();