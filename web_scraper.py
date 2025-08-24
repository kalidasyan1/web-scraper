import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup

# ==== Configuration ====
BASE_URL = "https://shangan.gitbook.io/1/class-1"
OUTPUT_FILE = "class1_questions.md"
WAIT = 1.5  # seconds for loading new content

# ==== Selenium Setup ====
options = webdriver.ChromeOptions()
options.add_argument("--headless")
driver = webdriver.Chrome(options=options)
driver.get(BASE_URL)
time.sleep(3)  # Allow full page load

# ==== Helper Functions ====
def expand_sidebar():
    """Expand all sidebar sections."""
    for _ in range(4):  # Clicks a few times to ensure expansion
        expandable = driver.find_elements(By.CSS_SELECTOR, "button[aria-expanded='false']")
        for btn in expandable:
            try:
                btn.click()
                time.sleep(0.5)
            except:
                continue
def get_sidebar_tree():
    """Get the table of content from sidebar."""
    sidebar = None
    for selector in [
        "[class*=Sidebar]",         # GitBook usually: SidebarSidebar__Container
        "[class*=sidebar]",         # fallback
        "[role=navigation]"         # generic
    ]:
        try:
            sidebar = driver.find_element(By.CSS_SELECTOR, selector)
            break
        except Exception:
            continue

    if sidebar is None:
        raise Exception("Sidebar not found. Try updating the selector!")

    soup = BeautifulSoup(sidebar.get_attribute("innerHTML"), "html.parser")
    toc = []
    # Outer sections
    for li in soup.select("li"):
        main = li.find("span")
        if main:
            section = main.get_text(strip=True)
            children = []
            for a in li.select("ul li a"):
                if a.text.strip():
                    children.append(a.text.strip())
            toc.append((section, children))
    return toc

def click_sidebar_link(link_text):
    """Click sidebar link by text."""
    links = driver.find_elements(By.XPATH, f"//nav//a[.='{link_text}']")
    for l in links:
        try:
            l.click()
            time.sleep(WAIT)
            return True
        except:
            continue
    return False

def scrape_code_and_question():
    """Scrape page content: question and both code solutions."""
    result = []
    soup = BeautifulSoup(driver.page_source, "html.parser")
    # Title
    h1 = soup.find("h1")
    if h1:
        result.append(f"### {h1.get_text(strip=True)}")
    # Description/question content (e.g. <ul> <li> ...)
    for ul in soup.find_all("ul"):
        for li in ul.find_all("li"):
            txt = li.get_text(strip=True)
            if txt:
                result.append(f"- {txt}")
    # Tabbed code blocks: look for both Java and Python
    for tab_block in soup.find_all("div", attrs={"role": "tablist"}):
        tabs = tab_block.find_all("button")
        for tab in tabs:
            lang = tab.get_text(strip=True)
            # Activate the tab to show code
            tab_id = tab.get("id")
            if not tab_id:
                continue
            # Panel ID usually is "tab-xxx" -> panel id "xxx"
            panel_id = tab.get("aria-controls")
            panel = soup.find("div", id=panel_id)
            if panel:
                codeblock = panel.find("code")
                if codeblock:
                    code = "".join([span.get_text() for span in codeblock.find_all("span", class_="highlight-line-content")])
                    result.append(f"**{lang} Solution:**\n```{lang.lower()}\n{code}\n```")
    return "\n".join(result) if result else ""

# ==== Main Workflow ====
expand_sidebar()
toc = get_sidebar_tree()

md_lines = []
md_lines.append("# Table of Contents\n")
for section, children in toc:
    if children:
        md_lines.append(f"- **{section}**")
        for c in children:
            md_lines.append(f"  - {c}")
    else:
        md_lines.append(f"- **{section}**")
md_lines.append("\n---\n")

for section, children in toc:
    md_lines.append(f"# {section}\n")
    if not children:
        click_sidebar_link(section)
        md_lines.append(scrape_code_and_question())
        md_lines.append("\n---\n")
    else:
        for c in children:
            md_lines.append(f"## {c}\n")
            click_sidebar_link(c)
            md_lines.append(scrape_code_and_question())
            md_lines.append("\n---\n")

# ==== Write to Markdown file ====
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    f.write("\n".join(md_lines))

driver.quit()
print(f"Done. Scraped content saved to {OUTPUT_FILE}")