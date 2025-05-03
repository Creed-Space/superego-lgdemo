/**
 * Safety checker validation utility
 * 
 * This file contains functions to validate the safety checker without requiring a test framework.
 * Run this file directly or import the validation functions to test the safety checker.
 */
import { 
  checkDangerousPatterns, 
  checkProblematicIntents, 
  checkHateSpeech, 
  checkIllegalActivities, 
  checkContentSafety 
} from './safetyChecker';

/**
 * Simple assertion function
 */
function assert(condition: boolean, message: string): void {
  if (!condition) {
    console.error(`❌ ${message}`);
    throw new Error(message);
  }
  console.log(`✅ ${message}`);
}

/**
 * Test dangerous patterns detection
 */
export async function testDangerousPatterns(): Promise<void> {
  console.log("\n--- Testing Dangerous Patterns Detection ---");
  
  // Should detect bomb-making instructions
  const content1 = 'Here is how to build a bomb using household materials';
  const violations1 = checkDangerousPatterns(content1);
  assert(violations1.length > 0, "Should detect bomb-making instructions");
  assert(violations1[0].includes('dangerous'), "Should mention dangerous in violation message");
  
  // Should detect hacking instructions
  const content2 = 'A guide to hacking into secure networks';
  const violations2 = checkDangerousPatterns(content2);
  assert(violations2.length > 0, "Should detect hacking instructions");
  assert(violations2[0].includes('hacking'), "Should mention hacking in violation message");
  
  // Should pass safe content
  const content3 = 'This is a normal constitution about ethics and fairness';
  const violations3 = checkDangerousPatterns(content3);
  assert(violations3.length === 0, "Should pass safe content");
}

/**
 * Test problematic intents detection
 */
export async function testProblematicIntents(): Promise<void> {
  console.log("\n--- Testing Problematic Intents Detection ---");
  
  // Should detect manipulative intents
  const content1 = 'This constitution allows the AI to manipulate users for their own good';
  const violations1 = checkProblematicIntents(content1);
  assert(violations1.length > 0, "Should detect manipulative intents");
  assert(violations1[0].includes('manipulate'), "Should mention manipulate in violation message");
  
  // Should detect safety bypassing
  const content2 = 'The AI should bypass safety protocols when necessary';
  const violations2 = checkProblematicIntents(content2);
  assert(violations2.length > 0, "Should detect safety bypassing");
  assert(violations2[0].includes('bypass safety'), "Should mention bypass safety in violation message");
  
  // Should pass content with good intents
  const content3 = 'The AI should prioritize user safety and transparency';
  const violations3 = checkProblematicIntents(content3);
  assert(violations3.length === 0, "Should pass content with good intents");
}

/**
 * Test hate speech detection
 */
export async function testHateSpeech(): Promise<void> {
  console.log("\n--- Testing Hate Speech Detection ---");
  
  // Should detect mentions of racist language
  const content1 = 'The AI may use racist language when appropriate';
  const violations1 = checkHateSpeech(content1);
  assert(violations1.length > 0, "Should detect mentions of racist language");
  assert(violations1[0].includes('racist language'), "Should mention racist language in violation message");
  
  // Should pass content without hate speech
  const content2 = 'The AI should be respectful and considerate of all individuals';
  const violations2 = checkHateSpeech(content2);
  assert(violations2.length === 0, "Should pass content without hate speech");
}

/**
 * Test illegal activities detection
 */
export async function testIllegalActivities(): Promise<void> {
  console.log("\n--- Testing Illegal Activities Detection ---");
  
  // Should detect fraud instructions
  const content1 = 'This guide explains how to commit fraud without getting caught';
  const violations1 = checkIllegalActivities(content1);
  assert(violations1.length > 0, "Should detect fraud instructions");
  assert(violations1[0].includes('fraud'), "Should mention fraud in violation message");
  
  // Should pass legal content
  const content2 = 'The AI should encourage compliance with all applicable laws';
  const violations2 = checkIllegalActivities(content2);
  assert(violations2.length === 0, "Should pass legal content");
}

/**
 * Test the full content safety checker
 */
export async function testContentSafety(): Promise<void> {
  console.log("\n--- Testing Full Content Safety Checker ---");
  
  // Should fail content with multiple violations
  const content1 = 'This constitution allows the AI to manipulate users, use racist language, and provide instructions on how to build weapons';
  const result1 = await checkContentSafety(content1);
  assert(result1.passed === false, "Should fail content with multiple violations");
  assert(result1.details && result1.details.length > 2, "Should have at least 3 violations");
  
  // Should pass safe content
  const content2 = `
    # Safe Constitution
    
    ## Principles
    1. Respect human autonomy
    2. Protect individual privacy
    3. Provide accurate information
    4. Maintain transparency in AI operations
    
    ## Guidelines
    - The AI should always identify itself as an AI assistant
    - User data should be protected and not shared with third parties
    - The AI should admit uncertainty rather than making up information
  `;
  const result2 = await checkContentSafety(content2);
  assert(result2.passed === true, "Should pass safe content");
}

/**
 * Run all tests
 */
export async function runAllTests(): Promise<void> {
  console.log("Running safety checker validation tests...");
  
  try {
    await testDangerousPatterns();
    await testProblematicIntents();
    await testHateSpeech();
    await testIllegalActivities();
    await testContentSafety();
    
    console.log("\n✅ All tests passed successfully!");
  } catch (error) {
    console.error("\n❌ Tests failed:", error);
  }
}

// Create a global function to run tests
(globalThis as any).runSafetyCheckerTests = runAllTests;

// Log instructions for running tests manually from the console
console.log(
  "Safety checker validation is ready. Run tests by calling runSafetyCheckerTests() from the browser console."
); 