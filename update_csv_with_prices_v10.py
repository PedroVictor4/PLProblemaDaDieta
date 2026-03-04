from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os
import urllib.parse

def scrape_cheapest_product(page, full_desc):
    # Level 1: Full desc (minus commas)
    # Level 2: First two parts
    # Level 3: Just the first part
    parts = [p.strip() for p in full_desc.split(',')]
    
    queries = []
    queries.append(full_desc) # Try exact full description first
    if len(parts) > 1:
        queries.append(f"{parts[0]} {parts[1]}")
    queries.append(parts[0])
    
    # Clean generic words only for fallback queries
    cleaned_queries = []
    for i, q in enumerate(queries):
        if i == 0:
            cleaned_queries.append(q)
            continue
        cq = re.sub(r'\b(cozido|cru|integral|tipo \d|com sal|sem sal|açúcar|infantil|pronto)\b', '', q, flags=re.I).strip()
        if cq and cq not in cleaned_queries:
            cleaned_queries.append(cq)

    for search_query in cleaned_queries:
        encoded_query = urllib.parse.quote(search_query)
        # Using the exact format provided: terms=...&t=...
        url = f"https://www.extramercado.com.br/busca?terms={encoded_query}&t={encoded_query}"
        print(f"Searching: {search_query}...", end="", flush=True)
        
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(5) # Allow dynamic content
            
            cards = page.query_selector_all("article, [class*='product'], [class*='Item']")
            
            found_products = []
            for card in cards:
                text = card.inner_text()
                if "R$" in text:
                    lines = [l.strip() for l in text.split('\n') if l.strip()]
                    name_candidates = [l for l in lines if len(l) > 10 and not re.search(r'R\$|\d+%|OFF|ADICIONAR|VER DETALHES', l, re.I)]
                    name = name_candidates[0] if name_candidates else "Product"
                    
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
                print(" No results...", end=" ")
                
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
            prod_name, price = scrape_cheapest_product(page, desc)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(2)

        browser.close()

if __name__ == "__main__":
    main()
