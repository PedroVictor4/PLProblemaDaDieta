from playwright.sync_api import sync_playwright
import time

def test_clube_extra(query):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        # Try Clube Extra search which is very similar
        url = f"https://www.clubeextra.com.br/secoes/C12001/alimentos?ftr=facetSubShelf_ss%3A{query}"
        # Or even simpler search
        url2 = f"https://www.clubeextra.com.br/busca?s={query}"
        
        print(f"Opening: {url2}")
        page.goto(url2, wait_until="networkidle")
        time.sleep(5)
        
        page.screenshot(path=f"debug_clube_{query}.png")
        print("Title:", page.title())
        
        # Check for products
        # Clube Extra uses 'product-card' usually
        cards = page.query_selector_all("[class*='product-card'], article, [class*='Item']")
        print(f"Found {len(cards)} cards")
        
        if cards:
            for i, card in enumerate(cards[:3]):
                print(f"Card {i} text: {card.inner_text()[:100]}...")
        
        browser.close()

if __name__ == "__main__":
    test_clube_extra("arroz")
