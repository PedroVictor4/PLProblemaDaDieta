from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os
import urllib.parse

def scrape_first_product(page, full_desc):
    # Try different search query levels
    parts = [p.strip() for p in full_desc.split(',')]
    queries = []
    # 1. Exact as in user's example
    queries.append(full_desc)
    # 2. Simplified: first two parts space separated
    if len(parts) > 1:
        queries.append(f"{parts[0]} {parts[1]}")
    # 3. First part only
    queries.append(parts[0])

    for q in queries:
        encoded = urllib.parse.quote(q)
        url = f"https://www.extramercado.com.br/busca?terms={encoded}&t={encoded}"
        print(f"Searching: {q}...", end="", flush=True)
        
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
            
            # Wait for content
            try:
                page.wait_for_selector("article, [class*='product-card']", timeout=15000)
            except:
                pass
                
            time.sleep(3)
            
            # Try to find cards with several selectors
            cards = page.query_selector_all("article, [class*='product-card'], .vtex-search-result-3-x-galleryItem")
            
            if cards:
                first_card = cards[0]
                text = first_card.inner_text()
                
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                name_candidates = [l for l in lines if len(l) > 10 and not re.search(r'R\$|\d+%|OFF|ADICIONAR|VER DETALHES', l, re.I)]
                name = name_candidates[0] if name_candidates else "Product"
                
                price_match = re.search(r'R\$\s?(\d+[\d.,]*)', text)
                if price_match:
                    try:
                        price = float(price_match.group(1).replace('.', '').replace(',', '.'))
                        print(f" Found: {name} - R$ {price}")
                        return name, price
                    except: pass
            
            print(" No results.", end=" ")
            
        except Exception as e:
            print(f" Error: {type(e).__name__}", end=" ")
            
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
            prod_name, price = scrape_first_product(page, desc)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(2)

        browser.close()

if __name__ == "__main__":
    main()
