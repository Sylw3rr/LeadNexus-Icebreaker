from playwright.sync_api import sync_playwright
import requests
from bs4 import BeautifulSoup
import time
import sys

def scrape_website(url: str) -> str:
    """
    Scrapes the given URL using Playwright (Headless Browser) to handle JS-heavy sites.
    Falls back to Requests if Playwright fails.
    Returns the visible text content.
    If fails, returns a neutral placeholder for the AI to handle gracefully.
    """
    # Ensure URL has schema
    if not url.startswith('http'):
        url = 'https://' + url

    text_content = ""

    # 1. Try Playwright (Best for JS)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--disable-blink-features=AutomationControlled"])
            try:
                # Context with realistic UA and Viewport (Stealth Mode)
                context = browser.new_context(
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    viewport={'width': 1920, 'height': 1080},
                    locale='pl-PL',
                    # extra_http_headers={'Referer': 'https://www.google.com/'}
                )
                page = context.new_page()
                page.set_default_timeout(20000) # 20s timeout (increased)

                page.goto(url, wait_until="domcontentloaded")
                
                # Smart wait for SPAs (try to wait for network idle, but don't crash if it times out)
                try:
                    page.wait_for_load_state("networkidle", timeout=5000)
                except:
                    pass # Just proceed if network never settles

                # Remove noise directly in DOM (Execution is faster than transferring text)
                page.evaluate("""
                    () => {
                        const elements = document.querySelectorAll('nav, footer, header, script, style, noscript, iframe, .cookie-banner, .popup');
                        elements.forEach(el => el.remove());
                    }
                """)

                text_content = page.inner_text("body")
                
            except Exception as e:
                # Log internally but silently
                # print(f"PW Error: {e}")
                raise e # Trigger fallback
            finally:
                browser.close()

    except Exception:
        # 2. Fallback to Requests
        try:
            # Suppress SSL warnings
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers, timeout=15, verify=False)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove junk
            for script in soup(["script", "style", "nav", "footer", "header", "aside", "iform", "noscript", "iframe"]):
                script.decompose()
            
            text_content = soup.get_text(separator=' ', strip=True)
            
        except Exception:
             # Both failed. Return neutral signal.
             return "SYSTEM_MSG: Content unavailable or blocked. Please generate a generic professional icebreaker."

    # Final cleanup
    if text_content:
        # Normalize whitespace
        lines = (line.strip() for line in text_content.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        cleaned_text = ' '.join(chunk for chunk in chunks if chunk)
        
        # If content is suspiciously short (captcha or empty body), likely failed
        if len(cleaned_text) < 200:
             return "SYSTEM_MSG: Content too short. Please generate a generic professional icebreaker."

        return cleaned_text[:12000] # Increased limit slightly
    
    return "SYSTEM_MSG: Empty content. Please generate a generic professional icebreaker."
