from playwright.sync_api import sync_playwright
import time
import pandas as pd
import re
import os
import urllib.parse

def scrape_first_product(page, full_desc):
    # Try different search query levels
    parts = [p.strip() for p in full_desc.split(',')]
    # Use simpler queries first to establish results
    queries = []
    queries.append(parts[0]) # Start with simplest for better chance
    if len(parts) > 1:
        queries.append(f"{parts[0]} {parts[1]}")
    queries.append(full_desc)

    for q in queries:
        encoded = urllib.parse.quote(q)
        url = f"https://www.extramercado.com.br/busca?terms={encoded}&t={encoded}"
        print(f"Searching: {q}...", end="", flush=True)
        
        try:
            # Navigate to home first if needed (already handled by main session if we do it once)
            page.goto(url, wait_until="networkidle", timeout=60000)
            time.sleep(5)
            
            # Extract names and prices from any element that looks like it has them
            # Some sites use h3 for names
            cards = page.query_selector_all("article, [class*='product-card'], .vtex-search-result-3-x-galleryItem")
            
            if not cards:
                # Fallback: find any div with R$
                cards = page.query_selector_all("div:has(span:has-text('R$'))")

            for card in cards:
                text = card.inner_text()
                if "R$" in text:
                    # Name candidate: find text without R$ or numbers mostly
                    lines = [l.strip() for l in text.split('\n') if len(l.strip()) > 5]
                    name = "Product"
                    for l in lines:
                        if "R$" not in l and not re.search(r'\d+%', l):
                            name = l
                            break
                    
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
        # Use a more complete context
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            viewport={'width': 1920, 'height': 1080}
        )
        page = context.new_page()
        
        # Go to home once to set cookies/session
        print("Establishing session...")
        try:
            page.goto("https://www.extramercado.com.br/", wait_until="networkidle", timeout=60000)
            time.sleep(5)
        except:
            pass

        for index, row in to_do.iterrows():
            desc = row['Descrição dos alimentos']
            prod_name, price = scrape_first_product(page, desc)
            df.at[index, 'price'] = price
            df.at[index, 'product'] = prod_name
            
            df.to_csv(output_path, index=False)
            time.sleep(3)

        browser.close()

if __name__ == "__main__":
    main()
