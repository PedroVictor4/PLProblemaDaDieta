from playwright.sync_api import sync_playwright
import time
import urllib.parse

def debug_final(query):
    encoded = urllib.parse.quote(query)
    url = f"https://www.extramercado.com.br/busca?terms={encoded}&t={encoded}"
    print(f"Opening: {url}")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        page.goto(url, wait_until="networkidle")
        time.sleep(10)
        
        page.screenshot(path="debug_final.png")
        with open("debug_final.html", "w") as f:
            f.write(page.content())
            
        print("Title:", page.title())
        cards = page.query_selector_all("article, [class*='product'], [class*='Item']")
        print(f"Cards found: {len(cards)}")
        
        browser.close()

if __name__ == "__main__":
    debug_final("Bolo pronto chocolate")
