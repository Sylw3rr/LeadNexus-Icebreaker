from playwright.sync_api import sync_playwright
import time
import sys
import io

# Fix encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

url = "https://cyberstudio.pl"

print(f"--- Deep Debug: {url} ---")

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--disable-blink-features=AutomationControlled"])
    context = browser.new_context(
        user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        viewport={'width': 1920, 'height': 1080},
        locale='pl-PL'
    )
    page = context.new_page()
    
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=20000)
        print(f"Status Code: {response.status}")
        print(f"Page Title: {page.title()}")
        
        content = page.content()
        print(f"HTML Preview: {content[:500]}")
        
        text = page.inner_text("body")
        print(f"Body Text Length: {len(text)}")
        print(f"Body Text Preview: {text[:200]}")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        browser.close()
