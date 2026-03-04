from playwright.sync_api import sync_playwright
import time
import pandas as pd
import json
import os
import urllib.parse

def find_products_in_json(obj):
    """Deep search for productList in JSON object."""
    if isinstance(obj, dict):
        if 'productList' in obj and isinstance(obj['productList'], list) and len(obj['productList']) > 0:
            return obj['productList']
        for v in obj.values():
            res = find_products_in_json(v)
            if res: return res
    elif isinstance(obj, list):
        for item in obj:
            res = find_products_in_json(item)
            if res: return res
    return None

def scrape_cheapest_product(page, full_desc):
    parts = [p.strip() for p in full_desc.split(',')]
    queries = [full_desc]
    if len(parts) > 1:
        queries.append(f"{parts[0]} {parts[1]}")
    queries.append(parts[0])

    for search_query in queries:
        encoded = urllib.parse.quote(search_query)
        url = f"https://www.extramercado.com.br/busca?terms={encoded}&t={encoded}"
        print(f"Searching: {search_query}...", end="", flush=True)
        
        try:
            # Use domcontentloaded for speed
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            time.sleep(3) # Wait for initial JS
            
            # Try to extract the JSON data
            data_str = page.evaluate("() => JSON.stringify(window.__NEXT_DATA__)")
            if not data_str:
                print(" No JSON found.", end=" ")
                continue
                
            data = json.loads(data_str)
            productList = find_products_in_json(data)
            
            products = []
            if productList:
                for p in productList:
                    name = p.get('name')
                    # Find price in nested structure
                    try:
                        sell_info = p.get('sellInfos', [{}])[0]
                        price = sell_info.get('sellPrice')
                        if name and price:
                            products.append({"name": name, "price": float(price)})
                    except: continue

            if products:
                cheapest = min(products, key=lambda x: x['price'])
                print(f" Found: {cheapest['name']} - R$ {cheapest['price']}")
                return cheapest['name'], cheapest['price']
            else:
                # Last fallback: if JSON fails, try visual cards again but more simply
                cards = page.query_selector_all("article")
                for card in cards:
                    t = card.inner_text()
                    if "R$" in t:
                        p_match = re.search(r'R\$\s?(\d+[\d.,]*)', t)
                        if p_match:
                            val = float(p_match.group(1).replace('.', '').replace(',', '.'))
                            # Try to get name from the first non-empty line
                            n = [l.strip() for l in t.split('\n') if l.strip() and len(l) > 10][0]
                            products.append({"name": n, "price": val})
                
                if products:
                    cheapest = min(products, key=lambda x: x['price'])
                    print(f" Found (card): {cheapest['name']} - R$ {cheapest['price']}")
                    return cheapest['name'], cheapest['price']

                print(" Not found.", end=" ")
                
        except Exception as e:
            print(f" Error: {type(e).__name__}", end=" ")
            
    return None, None

import re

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
            prod_name, price = scrape_cheapest_product(page, desc)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(1)

        browser.close()

if __name__ == "__main__":
    main()
