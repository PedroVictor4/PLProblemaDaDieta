from playwright.sync_api import sync_playwright
import time

def debug_extra(search_query):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36")
        page = context.new_page()
        
        url = f"https://www.extramercado.com.br/s?q={search_query}"
        print(f"Opening: {url}")
        
        try:
            page.goto(url, wait_until="networkidle", timeout=60000)
            time.sleep(10) # Heavy wait
            
            # Print page title
            print(f"Title: {page.title()}")
            
            # Save HTML
            with open("debug_extra.html", "w") as f:
                f.write(page.content())
            
            # Take screenshot
            page.screenshot(path="debug_extra.png")
            print("Screenshot and HTML saved.")
            
            # Check for any "R$" in page text
            content = page.content()
            if "R$" in content:
                print("R$ found in raw content.")
            else:
                print("R$ NOT found in content.")
                
            # Try to list all tags and classes to find a container
            containers = page.query_selector_all("div")
            print(f"Found {len(containers)} div elements")
            
        except Exception as e:
            print(f"Error: {e}")
        finally:
            browser.close()

if __name__ == "__main__":
    debug_extra("arroz")
