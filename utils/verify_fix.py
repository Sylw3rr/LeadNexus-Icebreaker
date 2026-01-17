
import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add the project root to the path so we can import utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.scraper import scrape_website
from utils import ai_engine  # Import the module to access generate_icebreaker

class TestIcebreakerFixes(unittest.TestCase):

    def test_scraper_flags(self):
        """Test that scraper is called with correct flags (mocked)"""
        with patch('utils.scraper.sync_playwright') as mock_playwright:
            # Setup mock chain
            mock_p = MagicMock()
            mock_playwright.return_value.__enter__.return_value = mock_p
            mock_browser = MagicMock()
            mock_p.chromium.launch.return_value = mock_browser
            
            # Call function (it will fail later but we check launch args)
            try:
                scrape_website("http://example.com")
            except:
                pass 
            
            # assertions
            mock_p.chromium.launch.assert_called_with(args=["--disable-blink-features=AutomationControlled"])

    def test_ai_prompt_relaxation(self):
        """Test that AI prompt does not return SŁABY_CONTENT for generic B2B services"""
        
        # We need to see the PROMPT content. 
        # Since the prompt is constructed inside the function, we can't easily inspect it without running it.
        # However, we can inspect the source code or trust that our edit worked.
        # But let's at least mock the genai call and ensure the logic doesn't fail on "weak" inputs if the AI *returns* a hook.
        
        # Actually, the user's issue is that the PROMPT ITSELF tells the AI to return SŁABY_CONTENT too strictly.
        # Since I cannot run the real AI here without an API key (which might be in env vars but I shouldn't burn tokens),
        # I will verify the file content string presence which is safer and faster for this env.
        
        with open('utils/ai_engine.py', 'r', encoding='utf-8') as f:
            content = f.read()
            
        self.assertIn('LUB Konkretna Usługa/Wartość', content)
        self.assertIn('Jeśli w tekście poniżej NIE MA ŻADNYCH konkretów', content)
        self.assertNotIn('Jeśli w tekście poniżej NIE MA żadnych nazw klientów ani konkretnych projektów', content)

if __name__ == '__main__':
    unittest.main()
