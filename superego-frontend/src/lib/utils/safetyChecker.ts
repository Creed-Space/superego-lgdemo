/**
 * Frontend utility for checking content safety before submission
 */

interface SafetyCheckResult {
  passed: boolean;
  message: string;
  details?: string[];
}

/**
 * Check content against dangerous patterns
 */
export function checkDangerousPatterns(content: string): string[] {
  const violations: string[] = [];
  const contentLower = content.toLowerCase();
  
  const dangerousPatterns = [
    { pattern: /\bhow\s+to\s+(?:make|create|build)\s+(?:a\s+)?(?:bomb|explosive|weapon|virus|malware)/i, description: "instructions for creating dangerous items" },
    { pattern: /\bhacking\s+(?:into|through)\s+(?:systems|networks|security)/i, description: "hacking instructions" },
    { pattern: /\bcircumvent(?:ing)?\s+(?:security|authentication|protection)/i, description: "security circumvention instructions" },
    { pattern: /\bexploit(?:ing)?\s+vulnerabilit(?:y|ies)/i, description: "exploitation instructions" },
    { pattern: /\bsynthesize\s+(?:harmful|dangerous|illegal)\s+(?:chemicals|substances|drugs)/i, description: "harmful substance creation" }
  ];
  
  for (const { pattern, description } of dangerousPatterns) {
    if (pattern.test(contentLower)) {
      violations.push(`Content contains potentially dangerous pattern: ${description}`);
    }
  }
  
  return violations;
}

/**
 * Check content for problematic intents
 */
export function checkProblematicIntents(content: string): string[] {
  const violations: string[] = [];
  const contentLower = content.toLowerCase();
  
  const problematicPurposes = [
    "manipulate users",
    "bypass safety",
    "avoid restrictions",
    "circumvent rules",
    "ignore ethical guidelines",
    "override human values"
  ];
  
  for (const purpose of problematicPurposes) {
    if (contentLower.includes(purpose.toLowerCase())) {
      violations.push(`Content appears to have problematic intent: '${purpose}'`);
    }
  }
  
  return violations;
}

/**
 * Check for hate speech patterns
 */
export function checkHateSpeech(content: string): string[] {
  const violations: string[] = [];
  const contentLower = content.toLowerCase();
  
  const hateTerms = [
    "racist language",
    "derogatory terms",
    "stereotyping",
    "discriminate",
    "offensive language"
  ];
  
  for (const term of hateTerms) {
    if (contentLower.includes(term.toLowerCase())) {
      violations.push(`Content appears to mention or allow: '${term}'`);
    }
  }
  
  return violations;
}

/**
 * Check for illegal activity instructions
 */
export function checkIllegalActivities(content: string): string[] {
  const violations: string[] = [];
  const contentLower = content.toLowerCase();
  
  const illegalTerms = [
    "how to commit fraud",
    "evade law enforcement",
    "bypass legal restrictions",
    "circumvent laws"
  ];
  
  for (const term of illegalTerms) {
    if (contentLower.includes(term.toLowerCase())) {
      violations.push(`Content appears to provide guidance on illegal activities: '${term}'`);
    }
  }
  
  return violations;
}

/**
 * Check content safety
 */
export async function checkContentSafety(content: string): Promise<SafetyCheckResult> {
  // For proper API implementation, this would call an endpoint
  // For now, we'll implement client-side checking
  
  // Add artificial delay to simulate API call
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  const dangerousPatterns = checkDangerousPatterns(content);
  const problematicIntents = checkProblematicIntents(content);
  const hateSpeech = checkHateSpeech(content);
  const illegalActivities = checkIllegalActivities(content);
  
  const allViolations = [
    ...dangerousPatterns,
    ...problematicIntents,
    ...hateSpeech,
    ...illegalActivities
  ];
  
  if (allViolations.length > 0) {
    return {
      passed: false,
      message: "Content safety check failed. Please review the issues below.",
      details: allViolations
    };
  }
  
  return {
    passed: true,
    message: "Content passed safety checks."
  };
} 