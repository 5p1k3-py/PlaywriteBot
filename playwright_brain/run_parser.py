import os
import django
import time
from playwright.sync_api import sync_playwright

# --- 1.  DJANGO ---
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"
django.setup()

from scraper.models import Product


def scrape_and_save():
    with sync_playwright() as p:
        
        browser = p.chromium.launch(headless=False, slow_mo=2000)
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        page = context.new_page()

        try:
            print("🚀 Step 1: Open adress")
            page.goto("https://brain.com.ua/", wait_until="domcontentloaded", timeout=60000)

            print("⌨️ Step 2: print (iPhone 15)...")
            search_input = page.locator("input.quick-search-input:visible").first
            search_input.click()

            
            search_query = "Apple iPhone 15 128GB Black"
            page.keyboard.type(search_query, delay=100)
            time.sleep(1)
            page.keyboard.press("Enter")

            print("⏳ Step 3: waiting...")
            page.wait_for_selector(".product-wrapper", state="visible", timeout=20000)

            # --- search ---
            print("🔍 search iphone in list")
            all_products = page.locator(".product-wrapper")
            count = all_products.count()

            target_link = None
            for i in range(count):
                product_text = all_products.nth(i).inner_text()
                if "iPhone" in product_text:
                    target_link = all_products.nth(i).locator("a").first
                    print(f"✅ Знайдено цільовий товар: {product_text.splitlines()[0]}")
                    break

            if target_link:
                target_link.click()
            else:
                print("⚠️ if not iphone, click first")
                page.locator(".product-wrapper a").first.click()

            print("⏳ Step 4: Download product card")
            page.wait_for_load_state("domcontentloaded")
            time.sleep(5)

            print("🔘 Step 5: open char")
            # scroll
            page.evaluate("window.scrollBy(0, 500)")
            time.sleep(2)

            try:

                show_more_btn = page.locator("button.br-prs-button, .br-pr-chr-more, text='Всі характеристики'").first
                if show_more_btn.is_visible(timeout=5000):
                    show_more_btn.click()

                    time.sleep(3)
            except:
                print("⚠️ btn not found or open")

            print("📊 Step 6: add full data")

            wrapper = page.locator(".product-content-wrapper").first
            full_name = page.locator("h1:visible").first.inner_text().strip()
            brand = wrapper.get_attribute("data-vendor") or "Apple"
            code = wrapper.get_attribute("data-code")

            #price
            price_clean = wrapper.get_attribute("data-price")
            if not price_clean or price_clean == "0":
                price_text = page.locator(".br-pr-info-price-main:visible").first.inner_text()
                price_clean = "".join(filter(str.isdigit, price_text))

            # specs
            specs = page.evaluate("""() => {
                let res = {};
                document.querySelectorAll('.br-pr-chr-item div > div').forEach(el => {
                    let spans = el.querySelectorAll('span');
                    if(spans.length >= 2) {
                        let key = spans[0].innerText.trim().replace(':', '');
                        let val = spans[1].innerText.trim();
                        res[key] = val;
                    }
                });
                return res;
            }""")

            # Photo
            images = []
            for img in page.locator(".br-image-links img").all():
                src = img.get_attribute("data-src") or img.get_attribute("src")
                if src: images.append("https://brain.com.ua" + src if src.startswith('/') else src)

            print("\n" + "=" * 50)
            print(f"📦 Product: {full_name}")
            print(f"💰 Price: {price_clean} грн")
            print(f"⚙️ specs: {len(specs)}")
            print("=" * 50 + "\n")

            save_to_database(code, full_name, brand, price_clean, specs, list(set(images)))

        except Exception as e:
            print(f"❌ ERROR: {e}")
            page.screenshot(path="error_debug.png")
        finally:
            print("🔌 Close fo 2 sec")
            time.sleep(2)
            browser.close()


def save_to_database(code, name, brand, price, specs, images):
    try:
        obj, created = Product.objects.update_or_create(
            code=code,
            defaults={
                'name': name,
                'brand': brand,
                'price': float(price) if price and price != "0" else 0,
                'specifications': specs,
                'images': images
            }
        )
        print(f"💾 {'Success' if created else 'refresh data'} in DB.")
    except Exception as e:
        print(f"❌ ERROR DB: {e}")


if __name__ == "__main__":
    scrape_and_save()