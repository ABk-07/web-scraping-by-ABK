import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# 1) Function: Get and parse HTML content from a Wikipedia page
def get_html_content(url):
    """
    Fetches the HTML content of a Wikipedia page and returns a BeautifulSoup object.
    Returns None if the request fails.
    """
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Beginner Wikipedia Scraper)"
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")
    except requests.RequestException as e:
        print(f"[ERROR] Failed to fetch page: {e}")
        return None

# 2) Function: Extract article title
def get_title(soup):
    """
    Extracts the main article title from the <h1 id="firstHeading"> element.
    Returns 'Unknown Title' if not found.
    """
    if not soup:
        return "Unknown Title"
    h1 = soup.find("h1", id="firstHeading")
    return h1.get_text(strip=True) if h1 else "Unknown Title"

# 3) Function: Extract article text mapped to headings
def get_text_with_headings(soup):
    """
    Builds a dictionary where keys are section headings (e.g., 'History')
    and values are lists of paragraph texts under those headings.
    The introduction (before the first heading) is stored under 'Introduction'.
    """
    sections = {}
    if not soup:
        return sections

    content_root = soup.find("div", id="mw-content-text")
    if not content_root:
        return sections

    # Wikipedia uses <h2> for main sections; paragraphs are <p>
    current_heading = "Introduction"
    sections[current_heading] = []

    # Only iterate through direct content area to avoid sidebars/references
    for tag in content_root.find_all(["h2", "p"], recursive=True):
        if tag.name == "h2":
            # Extract clean heading text (remove [edit] and footnote anchors)
            span = tag.find("span", class_="mw-headline")
            heading_text = span.get_text(strip=True) if span else tag.get_text(strip=True)
            heading_text = heading_text.replace("[edit]", "").strip()
            current_heading = heading_text if heading_text else "Untitled Section"
            if current_heading not in sections:
                sections[current_heading] = []
        elif tag.name == "p":
            # Clean paragraph text; skip empty or citation-only paragraphs
            text = tag.get_text(" ", strip=True)
            if text:
                sections[current_heading].append(text)

    # Remove empty sections to keep output tidy
    sections = {h: ps for h, ps in sections.items() if ps}
    return sections

# 4) Function: Collect internal Wikipedia links
def get_internal_links(soup, base="https://en.wikipedia.org"):
    """
    Collects internal links that redirect to other Wikipedia pages.
    Excludes special pages (with ':'), files, and external links.
    Returns a de-duplicated list of absolute URLs.
    """
    if not soup:
        return []

    links = set()
    content_root = soup.find("div", id="mw-content-text")
    search_scope = content_root if content_root else soup

    for a in search_scope.find_all("a", href=True):
        href = a["href"]

        # Internal article links start with /wiki/
        if href.startswith("/wiki/"):
            # Exclude special namespaces like /wiki/Category:, /wiki/File:, etc.
            if ":" in href:
                continue
            # Exclude fragment-only links
            if href.startswith("/wiki/#"):
                continue
            full_url = urljoin(base, href)
            links.add(full_url)

    return sorted(links)

# 5) Wrapper: Single function that takes a Wikipedia URL
def scrape_wikipedia(url):
    """
    Orchestrates the scraping:
    - Fetches and parses HTML
    - Extracts title
    - Extracts text mapped to headings
    - Collects internal links
    Returns a dictionary with 'title', 'text', and 'links'.
    """
    soup = get_html_content(url)
    if not soup:
        return None

    data = {
        "title": get_title(soup),
        "text": get_text_with_headings(soup),
        "links": get_internal_links(soup),
    }
    return data

# 6) Test the function on a Wikipedia page of your choice
if __name__ == "__main__":
    # You can change this to any Wikipedia article URL
    test_url = "https://en.wikipedia.org/wiki/Web_scraping"

    print("[VERIFY] Starting scrape for:", test_url)
    result = scrape_wikipedia(test_url)

    if not result:
        print("[VERIFY] Scrape failed—no data returned.")
    else:
        # Verification prints to match checkpoint expectations
        print("\n[VERIFY] Title extracted:")
        print(" -", result["title"])

        print("\n[VERIFY] Headings mapped to paragraphs (showing up to 2 per section):")
        for heading, paragraphs in list(result["text"].items())[:5]:
            print(f" - {heading}:")
            for p in paragraphs[:2]:
                print("    •", p)

        print("\n[VERIFY] Internal links collected (first 10):")
        for link in result["links"][:10]:
            print(" -", link)

        # Optional: quick summary counts
        print("\n[VERIFY] Summary:")
        print(" - Total sections:", len(result["text"]))
        print(" - Total internal links:", len(result["links"]))