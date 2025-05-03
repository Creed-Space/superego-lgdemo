<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { marketplaceStore } from '$lib/state/marketplace';
  import type { ConstitutionSubmission } from '$lib/api/marketplace';
  import ContentSafetyChecker from './ContentSafetyChecker.svelte';
  
  // Event dispatcher
  const dispatch = createEventDispatcher();
  
  // Form state
  let title = '';
  let description = '';
  let content = '';
  let tags = '';
  let author = '';
  let isPrivate = false;
  let isSubmitting = false;
  let errors = {
    title: '',
    description: '',
    content: '',
    tags: '',
    author: ''
  };
  let showSuccessMessage = false;
  let showErrorMessage = false;
  let errorMessage = '';
  let safetyCheck = {
    isPassing: true,
    isLoading: false,
    violations: []
  };
  
  // Handle safety check completion
  function handleVettingComplete(passed: boolean, message: string) {
    safetyCheck.isPassing = passed;
    safetyCheck.violations = message.split(',').map(v => v.trim());
  }
  
  // Validate form
  function validateInputs(): boolean {
    let valid = true;
    errors = {
      title: '',
      description: '',
      content: '',
      tags: '',
      author: ''
    };

    if (!title.trim()) {
      errors.title = 'Title is required';
      valid = false;
    } else if (title.length > 100) {
      errors.title = 'Title must be less than 100 characters';
      valid = false;
    }

    if (!description.trim()) {
      errors.description = 'Description is required';
      valid = false;
    } else if (description.length > 500) {
      errors.description = 'Description must be less than 500 characters';
      valid = false;
    }

    if (!content.trim()) {
      errors.content = 'Content is required';
      valid = false;
    } else if (content.length > 10000) {
      errors.content = 'Content must be less than 10,000 characters';
      valid = false;
    }

    if (!author.trim()) {
      errors.author = 'Author is required';
      valid = false;
    } else if (author.length > 100) {
      errors.author = 'Author must be less than 100 characters';
      valid = false;
    }

    if (tags && tags.split(',').filter(tag => tag.trim()).length > 10) {
      errors.tags = 'Maximum 10 tags allowed';
      valid = false;
    }

    return valid;
  }
  
  // Handle form submission
  async function handleSubmit() {
    try {
      if (!validateInputs()) {
        return;
      }

      if (!safetyCheck.isPassing) {
        errorMessage = 'Content does not pass safety checks. Please revise your content.';
        showErrorMessage = true;
        return;
      }

      isSubmitting = true;
      showErrorMessage = false;
      
      // Sanitize tag input
      const sanitizedTags = tags
        .split(',')
        .map(tag => tag.trim())
        .filter(tag => tag.length > 0)
        .map(tag => tag.slice(0, 30)) // Limit tag length
        .join(',');

      const formData = new FormData();
      formData.append('title', title.trim());
      formData.append('description', description.trim());
      formData.append('content', content.trim());
      formData.append('tags', sanitizedTags);
      formData.append('author', author.trim());
      formData.append('isPrivate', isPrivate ? 'true' : 'false');

      const response = await marketplaceStore.submitConstitution(formData);
      
      showSuccessMessage = true;
      setTimeout(() => {
        dispatch('close');
      }, 2000);
    } catch (error) {
      console.error('Error submitting constitution:', error);
      errorMessage = error instanceof Error ? error.message : 'An unknown error occurred';
      showErrorMessage = true;
    } finally {
      isSubmitting = false;
    }
  }
  
  // Cancel submission
  function handleCancel() {
    dispatch('close');
  }

  function handleSafetyCheckComplete(event) {
    safetyCheck = event.detail;
  }
</script>

<div class="submission-form-container">
  <h2>Submit a New Constitution</h2>
  
  {#if showSuccessMessage}
    <div class="success-message">
      <p>Your constitution has been submitted successfully!</p>
    </div>
  {:else if showErrorMessage}
    <div class="error-message">
      <p>{errorMessage}</p>
    </div>
  {/if}
  
  <form on:submit={handleSubmit}>
    <div class="form-group">
      <label for="title">Title <span class="required">*</span></label>
      <input 
        id="title" 
        type="text" 
        bind:value={title}
        class:error={errors.title}
        disabled={isSubmitting}
        placeholder="A descriptive title for your constitution"
      />
      {#if errors.title}
        <div class="validation-error">{errors.title}</div>
      {/if}
    </div>
    
    <div class="form-group">
      <label for="description">Description <span class="required">*</span></label>
      <textarea 
        id="description" 
        bind:value={description}
        class:error={errors.description}
        disabled={isSubmitting}
        placeholder="Provide a brief description of your constitution"
        rows="3"
      ></textarea>
      {#if errors.description}
        <div class="validation-error">{errors.description}</div>
      {/if}
    </div>
    
    <div class="form-group">
      <label for="content">Content <span class="required">*</span></label>
      <textarea 
        id="content" 
        bind:value={content}
        class:error={errors.content}
        disabled={isSubmitting}
        placeholder="Enter the full text of your constitution here"
        rows="10"
      ></textarea>
      {#if errors.content}
        <div class="validation-error">{errors.content}</div>
      {/if}
      
      <!-- Content Safety Checker -->
      {#if content.length > 0}
        <ContentSafetyChecker 
          {content} 
          onVettingComplete={handleVettingComplete} 
        />
      {/if}
    </div>
    
    <div class="form-group">
      <label for="tags">Tags</label>
      <input 
        id="tags" 
        type="text" 
        bind:value={tags}
        disabled={isSubmitting}
        placeholder="Enter tags (comma separated)"
      />
      <div class="form-hint">Separate tags with commas (e.g., ethics, philosophy, medical)</div>
      {#if errors.tags}
        <div class="validation-error">{errors.tags}</div>
      {/if}
    </div>
    
    <div class="form-group">
      <label for="author">Author <span class="required">*</span></label>
      <input 
        id="author" 
        type="text" 
        bind:value={author}
        class:error={errors.author}
        disabled={isSubmitting}
        placeholder="Your name or organization"
      />
      {#if errors.author}
        <div class="validation-error">{errors.author}</div>
      {/if}
    </div>
    
    <div class="form-group">
      <label for="privacy">Privacy Level <span class="required">*</span></label>
      <select 
        id="privacy" 
        bind:value={isPrivate}
        disabled={isSubmitting}
      >
        <option value="false">Private (only you can see it)</option>
        <option value="true">Public (listed in the marketplace)</option>
      </select>
    </div>
    
    <div class="form-actions">
      <button 
        type="button" 
        class="cancel-button" 
        on:click={handleCancel}
        disabled={isSubmitting}
      >
        Cancel
      </button>
      <button 
        type="submit" 
        class="submit-button" 
        disabled={isSubmitting || (content.length > 0 && !safetyCheck.isPassing)}
      >
        {isSubmitting ? 'Submitting...' : 'Submit Constitution'}
      </button>
    </div>
  </form>
</div>

<style>
  .submission-form-container {
    background-color: var(--bg-elevated);
    border-radius: 8px;
    padding: 1.5rem;
    max-width: 800px;
    margin: 0 auto 2rem;
  }
  
  h2 {
    margin-top: 0;
    margin-bottom: 1.5rem;
    color: var(--text-primary);
    font-size: 1.5rem;
    border-bottom: 1px solid var(--input-border);
    padding-bottom: 0.5rem;
  }
  
  .form-group {
    margin-bottom: 1.25rem;
  }
  
  label {
    display: block;
    margin-bottom: 0.5rem;
    font-weight: 500;
    color: var(--text-primary);
  }
  
  .required {
    color: var(--error-text);
  }
  
  input, textarea, select {
    width: 100%;
    padding: 0.75rem;
    border: 1px solid var(--input-border);
    border-radius: 4px;
    background-color: var(--bg-primary);
    color: var(--text-primary);
    font-family: inherit;
    font-size: 1rem;
  }
  
  input.error, textarea.error, select.error {
    border-color: var(--error-text);
  }
  
  .validation-error {
    color: var(--error-text);
    font-size: 0.8rem;
    margin-top: 0.25rem;
  }
  
  .form-hint {
    font-size: 0.8rem;
    color: var(--text-secondary);
    margin-top: 0.25rem;
  }
  
  .form-actions {
    display: flex;
    justify-content: flex-end;
    gap: 1rem;
    margin-top: 2rem;
  }
  
  .cancel-button {
    padding: 0.75rem 1.5rem;
    background-color: transparent;
    color: var(--text-secondary);
    border: 1px solid var(--input-border);
    border-radius: 4px;
    cursor: pointer;
    font-size: 1rem;
  }
  
  .submit-button {
    padding: 0.75rem 1.5rem;
    background-color: var(--primary);
    color: white;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-size: 1rem;
    font-weight: 500;
  }
  
  .submit-button:disabled {
    opacity: 0.7;
    cursor: not-allowed;
  }
  
  .success-message {
    background-color: rgba(0, 128, 0, 0.1);
    border: 1px solid rgba(0, 128, 0, 0.3);
    color: var(--success-text, green);
    padding: 1rem;
    border-radius: 4px;
    margin-bottom: 1.5rem;
  }
  
  .error-message {
    background-color: rgba(255, 0, 0, 0.1);
    border: 1px solid rgba(255, 0, 0, 0.3);
    color: var(--error-text);
    padding: 1rem;
    border-radius: 4px;
    margin-bottom: 1.5rem;
  }
  
  @media (max-width: 768px) {
    .submission-form-container {
      padding: 1rem;
    }
    
    .form-actions {
      flex-direction: column-reverse;
      gap: 0.5rem;
    }
    
    .submit-button, .cancel-button {
      width: 100%;
    }
  }
</style> 