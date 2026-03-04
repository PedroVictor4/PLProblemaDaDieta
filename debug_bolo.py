from playwright.sync_api import sync_playwright
import time

def debug_search(query):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        url = f"https://www.extramercado.com.br/s?q={query}"
        print(f"Opening: {url}")
        
        page.goto(url, wait_until="networkidle")
        time.sleep(10)
        
        page.screenshot(path=f"debug_{query}.png")
        with open(f"debug_{query}.html", "w") as f:
            f.write(page.content())
        
        print(f"Saved debug_{query}.png and debug_{query}.html")
        print("Title:", page.title())
        
        # Check for products
        cards = page.query_selector_all("article, [class*='product'], [class*='Item']")
        print(f"Found {len(cards)} cards")
        
        browser.close()

if __name__ == "__main__":
    debug_search("bolo")
