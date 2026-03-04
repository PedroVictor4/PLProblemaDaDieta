from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os
import urllib.parse

def scrape_first_product(page, full_desc):
    # Using the exact URL format provided by user
    encoded = urllib.parse.quote(full_desc)
    url = f"https://www.extramercado.com.br/busca?terms={encoded}&t={encoded}"
    print(f"Searching: {full_desc}...", end="", flush=True)
    
    try:
        # Increase timeout and use networkidle for reliability
        page.goto(url, wait_until="networkidle", timeout=60000)
        
        # Explicitly wait for article cards
        try:
            page.wait_for_selector("article", timeout=15000)
        except:
            pass
            
        time.sleep(2) # Buffer for hydration
        
        # Get all article elements (product cards)
        cards = page.query_selector_all("article")
        
        if cards:
            # Take the FIRST product as requested
            first_card = cards[0]
            text = first_card.inner_text()
            
            # Extract Name: usually the first non-empty line with enough length
            lines = [l.strip() for l in text.split('\n') if l.strip()]
            name_candidates = [l for l in lines if len(l) > 10 and not re.search(r'R\$|\d+%|OFF|ADICIONAR|VER DETALHES|ECONOMIA', l, re.I)]
            name = name_candidates[0] if name_candidates else "Unknown Product"
            
            # Extract Price: find the first occurrence of R$ value
            price = None
            price_match = re.search(r'R\$\s?(\d+[\d.,]*)', text)
            if price_match:
                try:
                    raw_price = price_match.group(1).replace('.', '').replace(',', '.')
                    price = float(raw_price)
                except:
                    pass
            
            if name and price:
                print(f" Found: {name} - R$ {price}")
                return name, price
            else:
                print(" Could not parse name or price from first card.")
                return None, None
        else:
            print(" No article cards found.")
            return None, None
            
    except Exception as e:
        print(f" Error: {type(e).__name__}")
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

    # Process head to verify fix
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
            # User wants full description used in URL
            prod_name, price = scrape_first_product(page, desc)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            # Short delay between items
            time.sleep(2)

        browser.close()

if __name__ == "__main__":
    main()
