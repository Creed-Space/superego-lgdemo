import { writable } from 'svelte/store';

// State related to the currently active elements, global status, and UI settings like theme
type Theme = 'light' | 'dark';

function initializeTheme(): Theme {
	let initialThemeValue: Theme = 'light'; // Default
	if (typeof window !== 'undefined') {
		const storedTheme = localStorage.getItem('theme');
		if (storedTheme === 'light' || storedTheme === 'dark') {
			initialThemeValue = storedTheme;
		}
		document.documentElement.setAttribute('data-theme', initialThemeValue);
	}
	return initialThemeValue;
}

// --- Internal Writable Stores ---
const _globalError = writable<string | null>(null);
const _activeConfigEditorId = writable<string | null>(null);
const _theme = writable<Theme>(initializeTheme());
const _running = writable<boolean>(false);

// --- Subscribe Side Effects (like theme persistence) ---
_theme.subscribe(value => {
	if (typeof window !== 'undefined') {
		localStorage.setItem('theme', value);
		document.documentElement.setAttribute('data-theme', value);
	}
});

// --- Exported Stores (for $ syntax) ---
export const globalError = { subscribe: _globalError.subscribe };
export const activeConfigEditorId = { subscribe: _activeConfigEditorId.subscribe };
export const theme = { subscribe: _theme.subscribe };
export const running = { subscribe: _running.subscribe };

// --- Exported Actions ---
export const activeStoreActions = {
	setGlobalError: (message: string | null) => _globalError.set(message),
	clearGlobalError: () => _globalError.set(null),
	setActiveConfigEditor: (id: string | null) => _activeConfigEditorId.set(id),
	toggleTheme: () => _theme.update(current => current === 'light' ? 'dark' : 'light'),
	setRunning: (value: boolean) => _running.set(value)
};

// --- Combined Store for Legacy Support ---
// Create an activeStore object that combines reads and actions
export const activeStore = {
	// Properties from readable stores
	get globalError() { return _globalError; },
	get activeConfigEditorId() { return _activeConfigEditorId; },
	get theme() { return _theme; },
	get running() { return _running; },
	
	// Methods from actions
	setGlobalError: activeStoreActions.setGlobalError,
	clearGlobalError: activeStoreActions.clearGlobalError,
	setActiveConfigEditor: activeStoreActions.setActiveConfigEditor,
	toggleTheme: activeStoreActions.toggleTheme,
	setRunning: activeStoreActions.setRunning
};