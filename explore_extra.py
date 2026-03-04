from playwright.sync_api import sync_playwright
import time

def explore_extra():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Go to a search result page
        search_query = "arroz integral"
        url = f"https://www.extramercado.com.br/s?q={search_query}"
        print(f"Navigating to {url}...")
        
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
            
            # Wait a bit for extra JS if needed
            time.sleep(5)
            
            # Take a screenshot to see what's happening (for debugging)
            # page.screenshot(path="debug_extra.png")
            
            # Try to find products and prices
            # Based on common patterns or searching for "R$"
            content = page.content()
            print("Page content length:", len(content))
            
            # Look for price patterns in the HTML
            # Common classes in VTEX (Extra uses VTEX often)
            products = page.query_selector_all("[class*='product'], [class*='item']")
            print(f"Found {len(products)} potential product elements")
            
            for i, prod in enumerate(products[:5]):
                text = prod.inner_text()
                if "R$" in text:
                    print(f"--- Product {i} ---")
                    print(text[:200]) # Print first 200 chars of text
            
        except Exception as e:
            print(f"An error occurred: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    explore_extra()
