from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os

def scrape_cheapest_product(page, search_query):
    # Try searching on Clube Extra
    url = f"https://www.clubeextra.com.br/busca?s={search_query}"
    print(f"Searching: {search_query}...", end="", flush=True)
    
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        try:
            # Wait for any product card
            page.wait_for_selector("[class*='product-card'], article, [class*='Item']", timeout=10000)
        except:
            pass
            
        time.sleep(3)
        
        cards = page.query_selector_all("[class*='product-card'], article, [class*='Item']")
        
        found_products = []
        for card in cards:
            text = card.inner_text()
            if "R$" in text:
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                # Heuristic for name: longer text that doesn't contain R$, %, OFF
                name_candidates = [l for l in lines if not re.search(r'R\$|\d+%|OFF|ECONOMIA|ADICIONAR|VER DETALHES', l, re.I) and len(l) > 5]
                name = name_candidates[0] if name_candidates else "Product"
                
                # Prices: find all prices and pick the most likely one (not the discount one if possible)
                # Matches "R$ 10,90"
                price_matches = re.findall(r'R\$\s?(\d+[\d.,]*)', text)
                for pm in price_matches:
                    raw_price = pm.replace('.', '').replace(',', '.')
                    try:
                        price = float(raw_price)
                        if price > 0.5: # Filter out too small values
                            found_products.append({"name": name, "price": price})
                    except: continue
        
        if found_products:
            cheapest_item = min(found_products, key=lambda x: x['price'])
            print(f" Found: {cheapest_item['name']} - R$ {cheapest_item['price']}")
            return cheapest_item['name'], cheapest_item['price']
        else:
            print(" No results.")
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

    # Process next 10 items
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
            # Simple clean
            search_query = desc.split(',')[0].strip()
            # Remove generic words
            search_query = re.sub(r'\b(cozido|cru|integral|tipo \d)\b', '', search_query, flags=re.I).strip()
            
            prod_name, price = scrape_cheapest_product(page, search_query)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(2)

        browser.close()

if __name__ == "__main__":
    main()
