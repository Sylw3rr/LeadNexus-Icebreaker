from utils.scraper import scrape_website
import time
import sys
import io

# Fix encoding issues for console output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

urls = [
    "https://fireart.studio",
    "https://oakfusion.com",
    "https://tts.com.pl",
    "https://cyberstudio.pl",
    "https://solidstudio.io",
    "https://geckodynamics.com"
]

print("--- Testing Scraper on Problematic URLs (FIXED VERSION) ---")
for url in urls:
    print(f"\nScraping: {url}...")
    try:
        start_time = time.time()
        content = scrape_website(url)
        duration = time.time() - start_time
        
        # Check against the new protocol (SYSTEM_MSG is allowed, ERROR is not)
        status = "OK"
        if "SYSTEM_MSG" in content:
            status = "FALLBACK_TRIGGERED (Expected for blocked sites)"
        
        print(f"Status: {status}")
        print(f"Length: {len(content)} chars")
        print(f"Time: {duration:.2f}s")
        # Print a safe snippet
        snippet = content[:100].replace("\n", " ")
        print(f"Preview: {snippet}...")
        
    except Exception as e:
        print(f"CRITICAL FAILURE (Should not happen): {e}")
