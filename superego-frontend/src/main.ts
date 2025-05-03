import { mount } from 'svelte'
import './reset.css'
import './app.css'
import App from './App.svelte'

console.log('main.ts: Starting app initialization - SIMPLIFIED VERSION');

try {
  const appElement = document.getElementById('app');
  console.log('main.ts: Found app element?', !!appElement);
  
  if (!appElement) {
    console.error('main.ts: ERROR - #app element not found in the DOM!');
    document.body.innerHTML = '<div style="color: red; padding: 20px;">Error: App container not found</div>';
  } else {
    console.log('main.ts: Attempting to mount App component...');
    
    // Most basic mounting possible
    const app = mount(App, {
      target: appElement,
    });
    
    console.log('main.ts: App mounted successfully', app);
  }
} catch (error) {
  console.error('main.ts: CRITICAL ERROR during app initialization:', error);
  document.body.innerHTML = '<div style="color: red; padding: 20px;">Critical Error: ' + String(error) + '</div>';
}

// This should still be exported for HMR
export default {};
