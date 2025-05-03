# Constitutional Marketplace (MCP)

A platform for sharing, discovering, and using AI constitutions for safer and more aligned AI interactions.

## Overview

The Constitutional Marketplace allows users to:

1. Browse community-created constitutions
2. Search and filter by various criteria
3. Submit their own constitutions
4. Test constitutions in a demo environment
5. Use constitutions with the MCP server
6. Interact through starring, downloading, and forking

## Technical Implementation

### Backend Components

1. **API Endpoints**:
   - Constitution browsing, filtering, and searching
   - Constitution submission and vetting
   - Social features (starring, downloading, forking)
   - Similarity matching for discovery

2. **Content Safety System**:
   - Implementation of a Constitutional Classifier approach
   - Detection of potentially harmful content
   - Pattern matching for dangerous instructions
   - Content vetting during submission

3. **MCP Server Integration**:
   - Resources for listing available constitutions
   - Resources for retrieving specific constitutions
   - Resources for combining multiple constitutions

### Frontend Components

1. **MarketplacePage**:
   - Main browsing interface
   - Search and filtering controls
   - Tag-based exploration

2. **MarketplaceItemDetail**:
   - Detailed view of a constitution
   - Interactive features (star, download, fork)
   - Display of content and metadata

3. **ContentSafetyChecker**:
   - Real-time content safety validation
   - Safety guidelines display
   - User feedback on potential issues
   - Integration with safety checking utilities

4. **DemoEnvironment**:
   - Testing area for constitutions
   - Simulation of constitution-based interactions
   - Safety checking and validation

## Safety Features

The marketplace implements multiple layers of safety:

1. **Content Vetting**:
   - All submitted constitutions are checked against safety guidelines
   - Pattern matching for dangerous instructions
   - Detection of problematic intents

2. **Privacy Controls**:
   - Users can set constitutions as private, public, or unlisted
   - Public constitutions are displayed in the marketplace
   - Unlisted constitutions are accessible via direct link

3. **Constitutional Classifier Approach**:
   - Based on the approach described in the PRD
   - Rules that define disallowed content
   - Regular expressions for pattern detection
   - Intent analysis

4. **Enhanced Safety Utilities**:
   - Client-side safety checking before submission
   - Detection of dangerous patterns via regular expressions
   - Identification of problematic intents and language
   - Modular design for easy extension and maintenance

## Getting Started

### Using the Marketplace

1. Browse constitutions from the main marketplace page
2. Use search and filters to find specific constitutions
3. Click on a constitution to view details
4. Star, download, or fork constitutions you like
5. Test constitutions in the demo environment
6. Use constitutions in your MCP server

### Submitting Constitutions

1. Click "Submit Constitution" on the marketplace page
2. Fill in the required information:
   - Title and description
   - Constitution content
   - Tags (optional)
   - Author name
   - Privacy level
3. The content will be vetted for safety issues
4. If approved, the constitution will be added to the marketplace

### Using with MCP Server

The MCP Server provides several resources for working with marketplace constitutions:

```python
# List marketplace constitutions
client.get("marketplace://list")

# Get a specific constitution
client.get("marketplace://12345")
```

## Development & Testing

### Backend Testing

Run the backend test suite to validate the implementation:

```bash
python -m tests.content_safety_test
```

### Frontend Testing

The frontend safety system can be tested directly in the browser:

1. Open your browser console
2. Execute the safety checker tests:

```javascript
runSafetyCheckerTests()
```

This will run a series of tests against the safety checker utility, validating its detection capabilities for:
- Dangerous patterns
- Problematic intents
- Hate speech
- Illegal activities

### TypeScript Configuration

The project uses TypeScript with the following configuration:

- Svelte-aware module resolution
- Path aliases for easy imports
- Strong type checking for all components
- Support for ESM modules

## References

- Product Requirements Document (PRD) for Constitutional Marketplace v1.02
- Anthropic's Constitutional Classifiers approach (2025)
- Superego agent architecture for AI alignment 