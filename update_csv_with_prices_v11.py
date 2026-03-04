from playwright.sync_api import sync_playwright
import time
import pandas as pd
import json
import os
import urllib.parse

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
            page.goto(url, wait_until="networkidle", timeout=60000)
            time.sleep(2)
            
            # Extract the JSON data from the script tag
            data_str = page.evaluate("() => JSON.stringify(window.__NEXT_DATA__)")
            if not data_str:
                print(" No JSON data found.", end=" ")
                continue
                
            data = json.loads(data_str)
            
            # Try to find products in the nested structure
            # Based on the debug output, it's likely in componentProps or initialState
            products = []
            
            # Path 1: componentProps (found in some versions of the site)
            try:
                # This is a deep search in the JSON for anything that looks like a product list
                # But let's try the most likely path first
                props = data.get('props', {}).get('pageProps', {}).get('initialState', {}).get('search', {})
                product_list = props.get('productList', [])
                
                for p in product_list:
                    name = p.get('name')
                    # Price is often in sellInfos or similar
                    sell_info = p.get('sellInfos', [{}])[0]
                    price = sell_info.get('sellPrice')
                    if name and price:
                        products.append({"name": name, "price": float(price)})
            except:
                pass
            
            if not products:
                # Path 2: Broad search for "productList" in the JSON
                def find_products_recursive(obj):
                    if isinstance(obj, dict):
                        if 'productList' in obj and isinstance(obj['productList'], list):
                            return obj['productList']
                        for v in obj.values():
                            res = find_products_recursive(v)
                            if res: return res
                    elif isinstance(obj, list):
                        for item in obj:
                            res = find_products_recursive(item)
                            if res: return res
                    return None
                
                productList = find_products_recursive(data)
                if productList:
                    for p in productList:
                        name = p.get('name')
                        sell_info = p.get('sellInfos', [{}])[0]
                        price = sell_info.get('sellPrice')
                        if name and price:
                            products.append({"name": name, "price": float(price)})

            if products:
                cheapest = min(products, key=lambda x: x['price'])
                print(f" Found: {cheapest['name']} - R$ {cheapest['price']}")
                return cheapest['name'], cheapest['price']
            else:
                print(" No products in JSON.", end=" ")
                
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
