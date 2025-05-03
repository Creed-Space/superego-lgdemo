import { writable, get } from 'svelte/store';
import type { UIMessage, MessagesStore } from '../../global.d.ts'; // Use updated path
import { v4 as uuidv4 } from 'uuid';

// MessagesStore might be better defined here or imported if defined globally
// Re-defining locally if not exported from global.d.ts
// export interface MessagesStore {
//   [sessionId: string]: {
//     [messageId: string]: UIMessage;
//   };
// }

const createMessagesStore = () => {
  const store = writable<MessagesStore>({});
  const { subscribe, update, set } = store;

  return {
    subscribe,
    
    addMessage: (sessionId: string, message: Partial<UIMessage>) => {
      const id = message.id || uuidv4();
      const timestamp = message.timestamp || new Date().toISOString();
      
      update((currentMessages: MessagesStore) => { // Ensure callback type is correct
        if (!currentMessages[sessionId]) {
          currentMessages[sessionId] = {};
        }
        currentMessages[sessionId][id] = {
          id,
          sessionId,
          content: message.content || '',
          role: message.role || 'user', // Provide default role
          timestamp,
          status: message.status || 'complete', // Provide default status
          metadata: message.metadata || {},
          // Ensure all required fields of UIMessage are present
          ...(message as UIMessage) // Cast might be needed if defaults aren't enough
        };
        return currentMessages;
      });
      return id;
    },
    
    updateMessage: (sessionId: string, messageId: string, updateData: Partial<UIMessage>) => {
      update((currentMessages: MessagesStore) => {
        if (currentMessages[sessionId]?.[messageId]) {
          currentMessages[sessionId][messageId] = {
            ...currentMessages[sessionId][messageId],
            ...updateData
          };
        }
        return currentMessages;
      });
    },
    
    deleteMessage: (sessionId: string, messageId: string) => {
      update((currentMessages: MessagesStore) => {
        if (currentMessages[sessionId]?.[messageId]) {
          const { [messageId]: _, ...rest } = currentMessages[sessionId];
          currentMessages[sessionId] = rest;
        }
        return currentMessages;
      });
    },
    
    getSessionMessages: (sessionId: string): { [messageId: string]: UIMessage } => {
      const state = get(store);
      return state[sessionId] || {};
    },
    
    clearSessionMessages: (sessionId: string) => {
      update((currentMessages: MessagesStore) => {
        currentMessages[sessionId] = {};
        return currentMessages;
      });
    },
    
    reset: () => {
      set({});
    }
  };
};

export const messageStore = createMessagesStore(); 