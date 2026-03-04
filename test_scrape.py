from playwright.sync_api import sync_playwright
import time

def scrape_prices(search_query):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        url = f"https://www.extramercado.com.br/s?q={search_query}"
        print(f"Searching for: {search_query}")
        
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
            time.sleep(3) # Wait for results
            
            # Common selectors in VTEX based on research and observation
            # Let's try to find elements that contain both a name and a price
            results = []
            
            # Try a broad selector first
            product_cards = page.query_selector_all("[class*='product-summary'], [class*='vtex-product-summary'], .vtex-search-result-3-x-galleryItem")
            
            if not product_cards:
                # Fallback if the above doesn't work
                product_cards = page.query_selector_all("div[class*='item']")

            for card in product_cards:
                text = card.inner_text()
                if "R$" in text:
                    # Try to separate name and price
                    lines = [l.strip() for l in text.split('\n') if l.strip()]
                    
                    # Usually name is one of the first lines, price is after R$
                    name = ""
                    price = 0.0
                    
                    # Heuristic: name is likely before the price
                    for line in lines:
                        if "R$" in line:
                            try:
                                # Extract numbers from "R$ 10,90"
                                price_str = line.split("R$")[-1].strip().replace(',', '.')
                                # Clean up price (e.g., "10.90")
                                price = float(''.join(c for c in price_str if c.isdigit() or c == '.'))
                                break
                            except:
                                continue
                        else:
                            if not name:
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
    for item in items:
        print(f"Found: {item['name']} - R$ {item['price']}")
