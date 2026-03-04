from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os

def scrape_cheapest_product(page, search_query):
    url = f"https://www.clubeextra.com.br/busca?s={search_query}"
    print(f"Searching: {search_query}...", end="", flush=True)
    
    try:
        # Increase timeout and wait for network idle to ensure cards load
        page.goto(url, wait_until="networkidle", timeout=90000)
        
        # Additional wait for dynamic content
        time.sleep(5)
        
        # Robust card selection
        cards = page.query_selector_all("[class*='product-card'], article, [class*='Item'], [class*='ProductCard']")
        
        found_products = []
        for card in cards:
            text = card.inner_text()
            if "R$" in text:
                lines = [l.strip() for l in text.split('\n') if l.strip()]
                # Heuristic for product name
                name_candidates = [l for l in lines if not re.search(r'R\$|\d+%|OFF|ECONOMIA|ADICIONAR|VER DETALHES|COMPRAR|ITEM|UNIDADE', l, re.I) and len(l) > 5]
                name = name_candidates[0] if name_candidates else "Product"
                
                # Extract all prices and find the cheapest
                price_matches = re.findall(r'R\$\s?(\d+[\d.,]*)', text)
                for pm in price_matches:
                    raw_price = pm.replace('.', '').replace(',', '.')
                    try:
                        price = float(raw_price)
                        if price > 0.5:
                            found_products.append({"name": name, "price": price})
                    except: continue
        
        if found_products:
            cheapest_item = min(found_products, key=lambda x: x['price'])
            print(f" Found: {cheapest_item['name']} - R$ {cheapest_item['price']}")
            return cheapest_item['name'], cheapest_item['price']
        else:
            # Check if there's a "no results" message on the page
            if "Nenhum resultado encontrado" in page.content():
                print(" No results found on site.")
            else:
                print(" Could not parse results.")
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

    # Process next 10 items starting from where we left off (where price is NaN)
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
            # Use full description removing only commas as requested
            search_query = desc.replace(',', '').strip()
            
            prod_name, price = scrape_cheapest_product(page, search_query)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            # Save progress after each item
            df.to_csv(output_path, index=False)
            time.sleep(3) # Respectful delay

        browser.close()
    print("Batch finished.")

if __name__ == "__main__":
    main()
