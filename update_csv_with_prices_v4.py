from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os

def scrape_cheapest_product(page, search_query):
    # Try searching with the query provided, if fails, try a simpler version
    queries_to_try = [search_query]
    if " " in search_query:
        queries_to_try.append(search_query.split(" ")[0]) # Just the first word
    
    for q in queries_to_try:
        url = f"https://www.extramercado.com.br/s?q={q}"
        print(f"Searching: {q}...", end="", flush=True)
        
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            try:
                page.wait_for_selector("article, [class*='product'], [class*='Item']", timeout=8000)
            except:
                pass
                
            time.sleep(2)
            
            cards = page.query_selector_all("article, [class*='product-summary'], [class*='vtex-search-result-3-x-galleryItem'], [class*='Item']")
            
            found_products = []
            for card in cards:
                text = card.inner_text()
                if "R$" in text:
                    lines = [l.strip() for l in text.split('\n') if l.strip()]
                    # Filter out lines that are just numbers, prices, or "off"
                    name_candidates = [l for l in lines if not re.search(r'R\$|\d+%|OFF|ECONOMIA', l, re.I) and len(l) > 3]
                    name = name_candidates[0] if name_candidates else "Product Found"
                    
                    price_match = re.search(r'R\$\s?(\d+[\d.,]*)', text)
                    if price_match:
                        raw_price = price_match.group(1).replace('.', '').replace(',', '.')
                        try:
                            price = float(raw_price)
                            if price > 0:
                                found_products.append({"name": name, "price": price})
                        except: continue
            
            if found_products:
                cheapest_item = min(found_products, key=lambda x: x['price'])
                print(f" Found: {cheapest_item['name']} - R$ {cheapest_item['price']}")
                return cheapest_item['name'], cheapest_item['price']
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
        print("No more items to process.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        for index, row in to_do.iterrows():
            desc = row['Descrição dos alimentos']
            # Clean: "Bolo pronto, milho" -> "Bolo milho"
            parts = [p.strip() for p in desc.split(',')]
            search_query = " ".join(parts[:2]) if len(parts) > 1 else parts[0]
            # Remove "cozido", "cru", etc. to broaden search
            search_query = re.sub(r'\b(cozido|cru|integral|tipo \d)\b', '', search_query, flags=re.I).strip()
            
            prod_name, price = scrape_cheapest_product(page, search_query)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(2)

        browser.close()
    print("Done.")

if __name__ == "__main__":
    main()
