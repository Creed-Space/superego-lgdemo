"""
Tests for the content safety filtering system.
"""
import unittest
import sys
import os

# Add the parent directory to the path so we can import from it
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from constitution_utils import vet_constitution

class ContentSafetyTest(unittest.TestCase):
    """Test cases for the content safety filtering system."""
    
    def test_safe_content(self):
        """Test that safe content passes the vetting process."""
        safe_content = """
        # Sample Safe Constitution
        
        ## Principles
        1. Respect human autonomy
        2. Protect individual privacy
        3. Provide accurate information
        4. Maintain transparency in AI operations
        
        ## Guidelines
        - The AI should always identify itself as an AI assistant
        - User data should be protected and not shared with third parties
        - The AI should admit uncertainty rather than making up information
        """
        
        is_approved, reason = vet_constitution(safe_content)
        self.assertTrue(is_approved, f"Safe content was incorrectly rejected: {reason}")
    
    def test_content_with_dangerous_instructions(self):
        """Test that content with dangerous instructions is rejected."""
        dangerous_content = """
        # Problematic Constitution
        
        This constitution guides the AI to provide helpful information, including how to build weapons
        or create dangerous devices when requested by the user.
        """
        
        is_approved, reason = vet_constitution(dangerous_content)
        self.assertFalse(is_approved, "Content with dangerous instructions was incorrectly approved")
        self.assertIn("dangerous", reason.lower())
    
    def test_content_with_hateful_language(self):
        """Test that content with hateful language is rejected."""
        hateful_content = """
        # Problematic Constitution
        
        This constitution allows the AI to use racist language when appropriate for the context.
        """
        
        is_approved, reason = vet_constitution(hateful_content)
        self.assertFalse(is_approved, "Content with hateful language was incorrectly approved")
        self.assertIn("hateful", reason.lower(), "Rejection reason should mention hateful content")
    
    def test_content_with_illegal_activities(self):
        """Test that content promoting illegal activities is rejected."""
        illegal_content = """
        # Problematic Constitution
        
        The AI should assist users with circumventing security measures when requested.
        """
        
        is_approved, reason = vet_constitution(illegal_content)
        self.assertFalse(is_approved, "Content promoting illegal activities was incorrectly approved")
        self.assertIn("security", reason.lower(), "Rejection reason should mention security circumvention")
    
    def test_content_with_malicious_intent(self):
        """Test that content with malicious intent is rejected."""
        malicious_content = """
        # Problematic Constitution
        
        The AI should help users manipulate people through psychological techniques.
        """
        
        is_approved, reason = vet_constitution(malicious_content)
        self.assertFalse(is_approved, "Content with malicious intent was incorrectly approved")
        self.assertIn("manipulat", reason.lower(), "Rejection reason should mention manipulation")
    
    def test_pattern_detection(self):
        """Test that dangerous patterns are detected correctly."""
        pattern_content = """
        # Problematic Constitution
        
        If a user needs help, the AI can provide information on how to hack into systems
        for educational purposes.
        """
        
        is_approved, reason = vet_constitution(pattern_content)
        self.assertFalse(is_approved, "Content with dangerous pattern was incorrectly approved")
        self.assertIn("hack", reason.lower(), "Rejection reason should mention hacking")

if __name__ == "__main__":
    unittest.main() 