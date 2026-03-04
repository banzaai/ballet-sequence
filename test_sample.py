from playwright.sync_api import sync_playwright
import json
import re

BASE_URL = "https://www.city-academy.com/news/guide-to-ballet-glossary/"

def scrape_glossary():
    data = []

    # Define the three sections directly since we know them
    sections = [
        {"anchor": "#gloatod", "name": "Glossary: A – D"},
        {"anchor": "#gloetoo", "name": "Glossary: E – O"},
        {"anchor": "#gloptoz", "name": "Glossary: P – Z"}
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        for section in sections:
            anchor = section["anchor"]
            section_name = section["name"]
            
            print(f"Scraping {section_name}")
            
            # Navigate to the section using the anchor
            page.goto(BASE_URL + anchor)
            page.wait_for_selector(".textwidget", timeout=10000)
            
            # Get all <p> elements within .textwidget for this section
            paragraphs = page.locator(".textwidget p")
            count = paragraphs.count()
            
            for index in range(count):
                p_element = paragraphs.nth(index)
                full_text = p_element.inner_text().strip()
                
                # Skip empty paragraphs or headings
                if not full_text or full_text.startswith("Ballet Glossary"):
                    continue
                
                # Extract term from <strong> tag
                strong_locator = p_element.locator("strong")
                if strong_locator.count() == 0:
                    continue
                
                term = strong_locator.inner_text().strip()
                
                # Extract definition (everything after " - " or "-&nbsp;")
                definition = None
                # Use regex to split on dash with any surrounding whitespace (including &nbsp;)
                match = re.split(r'\s*-\s*', full_text, maxsplit=1)
                if len(match) == 2:
                    definition = match[1].strip()
                
                if term:
                    data.append({
                        "section": section_name,
                        "term": term,
                        "definition": definition
                    })

        browser.close()

    return data

if __name__ == "__main__":
    results = scrape_glossary()
    with open("city_academy.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)