from playwright.sync_api import sync_playwright
import time
import pandas as pd
import os

def scrape_cheapest_price(page, search_query):
    url = f"https://www.extramercado.com.br/s?q={search_query}"
    print(f"Searching for: {search_query}...", end="", flush=True)
    
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        # Wait for price elements
        try:
            page.wait_for_selector("[class*='Price'], [class*='LabelPrice']", timeout=10000)
        except:
            pass # Continue and check what's there
        
        time.sleep(2) # Buffer for JS
        
        # Heuristic: find all elements that look like price containers
        # Or look for any element containing R$
        prices_found = []
        
        # Find all divs that might be product cards
        # Often they have a common parent
        cards = page.query_selector_all("article, [class*='Product'], [class*='Item']")
        
        for card in cards:
            text = card.inner_text()
            if "R$" in text:
                try:
                    # Clean the text to find the price
                    # Usually "R$ 10,90"
                    lines = [l.strip() for l in text.split('\n') if 'R$' in l]
                    for line in lines:
                        # Extract "10,90" from "R$ 10,90"
                        raw_price = line.split("R$")[-1].strip().split()[0].replace('.', '').replace(',', '.')
                        price = float(''.join(c for c in raw_price if c.isdigit() or c == '.'))
                        if price > 0:
                            prices_found.append(price)
                except:
                    continue
        
        if not prices_found:
            # Fallback: search for any element with the identified classes
            price_elements = page.query_selector_all("[class*='Price'], [class*='LabelPrice']")
            for el in price_elements:
                try:
                    text = el.inner_text()
                    if "R$" in text:
                        raw_price = text.split("R$")[-1].strip().split()[0].replace('.', '').replace(',', '.')
                        price = float(''.join(c for c in raw_price if c.isdigit() or c == '.'))
                        if price > 0:
                            prices_found.append(price)
                except:
                    continue

        if prices_found:
            cheapest = min(prices_found)
            print(f" Found: R$ {cheapest}")
            return cheapest
        else:
            print(" Not found")
            return None
            
    except Exception as e:
        print(f" Error: {e}")
        return None

def main():
    csv_path = "alimentos_400.csv"
    output_path = "alimentos_400_with_prices.csv"
    
    df = pd.read_csv(csv_path)
    
    # Initialize price column if not exists
    if 'price' not in df.columns:
        df['price'] = None

    # We will only process a few items for demonstration or resume
    # To avoid long runs and potential blocks
    items_to_process = df[df['price'].isna()].head(10)
    
    if items_to_process.empty:
        print("No items to process.")
        return

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        for index, row in items_to_process.iterrows():
            desc = row['Descrição dos alimentos']
            # Clean description for better search (take first part before comma)
            search_query = desc.split(',')[0].strip()
            
            price = scrape_cheapest_price(page, search_query)
            df.at[index, 'price'] = price
            
            # Save progress every time
            df.to_csv(output_path, index=False)
            time.sleep(1) # Delay between searches

        browser.close()
    
    print(f"Processed {len(items_to_process)} items. Saved to {output_path}")

if __name__ == "__main__":
    main()
