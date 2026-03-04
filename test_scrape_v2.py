from playwright.sync_api import sync_playwright
import time

def scrape_prices(search_query):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        # Use a real user-agent
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        url = f"https://www.extramercado.com.br/s?q={search_query}"
        print(f"Searching for: {search_query} at {url}")
        
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            # Wait for any of these common product containers to appear
            try:
                page.wait_for_selector("[class*='product-summary'], [class*='vtex-product-summary'], .vtex-search-result-3-x-galleryItem, div[class*='item']", timeout=15000)
            except:
                print("Wait for selector timed out")
            
            time.sleep(2) # Extra buffer
            
            results = []
            
            # Select by common classes and tags
            # Try to get all product cards
            cards = page.query_selector_all("article, [class*='product-summary'], [class*='vtex-product-summary'], .vtex-search-result-3-x-galleryItem")
            print(f"Found {len(cards)} cards")
            
            for card in cards:
                text = card.inner_text()
                if "R$" in text:
                    lines = [l.strip() for l in text.split('\n') if l.strip()]
                    name = ""
                    price = 0.0
                    
                    # VTEX structure usually: name is in a h3 or span, price follows
                    # But simpler: find name line and price line
                    for i, line in enumerate(lines):
                        if "R$" in line:
                            try:
                                # Price can be in various formats: "R$ 10,90", "a partir de R$ 10,90"
                                parts = line.split("R$")
                                if len(parts) > 1:
                                    # Clean up common garbage like "R$ 10,90/un"
                                    raw_price = parts[-1].split('/')[0].strip().replace('.', '').replace(',', '.')
                                    price = float(''.join(c for c in raw_price if c.isdigit() or c == '.'))
                                    # If name not found yet, it's probably one of the preceding lines
                                    if not name and i > 0:
                                        name = lines[i-1]
                                    break
                            except:
                                continue
                        elif not name and len(line) > 5: # Name should be long enough
                             name = line

                    if name and price:
                        results.append({"name": name, "price": price})
            
            return results
            
        except Exception as e:
            print(f"Error scraping {search_query}: {e}")
            return []
        finally:
            browser.close()

if __name__ == "__main__":
    items = scrape_prices("arroz integral")
    if items:
        for item in items[:5]:
            print(f"Found: {item['name']} - R$ {item['price']}")
    else:
        print("No items found.")
