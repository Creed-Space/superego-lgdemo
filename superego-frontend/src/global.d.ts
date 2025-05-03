declare global {
    // Keep empty or remove if not using global augmentation
}

// --- Export ALL Interfaces and Types ---

export interface UISessionState {
    sessionId: string;
    name: string;
    createdAt: string;
    lastUpdatedAt: string;
    threads: Record<string, ThreadConfigState>;
}

export interface ThreadConfigState {
    name: string;
    runConfig: RunConfig; 
    isEnabled: boolean;
}

// Assuming RunConfig needs export too
export interface RunConfig {
    configuredModules: ConfiguredConstitutionModule[];
}

// Assuming ConfiguredConstitutionModule needs export
export type ConfiguredConstitutionModule = {
    title: string;
    adherence_level: number;
} & ({ relativePath: string; text?: never } | { text: string; relativePath?: never });


export interface HistoryEntry {
    checkpoint_id: string;
    thread_id: string;
    values: {
        messages: MessageType[]; // Assumes MessageType is exported
    };
    runConfig: RunConfig;
}

export type ThreadStatus = 'idle' | 'fetchingHistory' | 'streaming' | 'error';

export interface ThreadCacheData {
    history: HistoryEntry | null;
    status: ThreadStatus;
    error: string | null;
}

// Assuming MessageType and its constituents need export
export type MessageType = HumanApiMessage | AiApiMessage | SystemApiMessage | ToolApiMessage;
export interface BaseApiMessage { /* ... */ }
export interface HumanApiMessage extends BaseApiMessage { /* ... */ }
export interface AiApiMessage extends BaseApiMessage { /* ... */ }
export interface SystemApiMessage extends BaseApiMessage { /* ... */ }
export interface ToolApiMessage extends BaseApiMessage { /* ... */ }


export interface UIMessage {
    id: string;
    sessionId: string;
    content: string;
    role: 'user' | 'assistant' | 'system' | 'tool';
    timestamp: string;
    status: 'typing' | 'complete' | 'error' | 'streaming';
    metadata?: Record<string, any>;
}

export interface MessagesStore {
  [sessionId: string]: {
    [messageId: string]: UIMessage;
  };
}

// --- UI State Types (Assuming uiStore uses these) ---
export interface UIState {
    showMarketplace: boolean;
    // ... other UI state properties
}

// ... other potential exports ...

export { }; // Keep this
