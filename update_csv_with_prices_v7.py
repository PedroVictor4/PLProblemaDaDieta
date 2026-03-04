from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os

def scrape_cheapest_product(page, search_query):
    url = f"https://www.extramercado.com.br/s?q={search_query}"
    print(f"Searching: {search_query}...", end="", flush=True)
    
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        time.sleep(5) # Let content load
        
        # Try to find elements that contain R$ and are likely product cards
        # We'll use a very broad search for elements containing R$
        potential_cards = page.query_selector_all("div:has-text('R$')")
        
        # Filter: we want the smallest containers that have both a price and likely a name
        # Often these are cards with a specific class or structure
        found_products = []
        
        # Another approach: find all articles or divs that look like cards
        cards = page.query_selector_all("article, [class*='product'], [class*='Item']")
        
        for card in cards:
            text = card.inner_text()
            if "R$" in text:
                # Name is usually the first few lines
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                # Skip short lines or lines with price info
                name_candidates = [l for l in lines if len(l) > 10 and "R$" not in l and "%" not in l and "OFF" not in l]
                name = name_candidates[0] if name_candidates else "Unknown Product"
                
                # Prices
                price_matches = re.findall(r'R\$\s?(\d+[\d.,]*)', text)
                for pm in price_matches:
                    try:
                        price = float(pm.replace('.', '').replace(',', '.'))
                        if price > 0.5:
                            found_products.append({"name": name, "price": price})
                    except: continue

        if found_products:
            cheapest = min(found_products, key=lambda x: x['price'])
            print(f" Found: {cheapest['name']} - R$ {cheapest['price']}")
            return cheapest['name'], cheapest['price']
        else:
            print(" No products found.")
            return None, None
            
    except Exception as e:
        print(f" Error: {e}")
        return None, None

def main():
    csv_path = "alimentos_400.csv"
    output_path = "alimentos_400_with_prices.csv"
    
    if os.path.exists(output_path):
        df = pd.read_csv(output_path)
    else:
        df = pd.read_csv(csv_path)
    
    if 'price' not in df.columns: df['price'] = None
    if 'product' not in df.columns: df['product'] = None

    # Restart from scratch or continue if some are missing
    to_do = df[df['price'].isna()].head(10)
    
    if to_do.empty:
        print("Done.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        for index, row in to_do.iterrows():
            desc = row['Descrição dos alimentos']
            search_query = desc.replace(',', '').strip()
            
            prod_name, price = scrape_cheapest_product(page, search_query)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(2)

        browser.close()

if __name__ == "__main__":
    main()
