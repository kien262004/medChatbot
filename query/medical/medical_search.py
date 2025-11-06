from ddgs import DDGS
import requests
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup


def web_search(query: str, max_results: int = 5):
    with DDGS() as ddgs:
        results = ddgs.text(query, max_results=max_results)
    urls = [r.get("href") for r in results if r.get("href")]
    return urls

def clean_text(soup):
    # soup là list các <p> hoặc bs4 element
    raw_text = "\n".join([p.get_text() for p in soup])

    # tách từng dòng, loại bỏ các dòng trắng
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    # nối lại với 1 newline giữa các dòng
    clean = "\n".join(lines)
    return clean

def crawl_page(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(url, timeout=10000)  # timeout 10s
        content = page.content()
        browser.close()

    # Dùng BeautifulSoup để extract text
    soup = BeautifulSoup(content, "html.parser")
    text = clean_text(soup)
    return text

class WebSearchCrawler:
    def __init__(self, query: str, max_results: int = 5):
        self.query = query
        self.max_results = max_results
        self.results = []

    def search(self):
        self.results = web_search(self.query, self.max_results)

    def crawl(self):
        for url in self.results:
            text = crawl_page(url)
            print(text)


class MedicalSearch:
    def __init__(self, query: str, max_results: int = 5):
        self.query = query
        self.max_results = max_results
        self.results = []

    def search_and_crawl(self):
        urls = web_search(self.query, self.max_results)
        crawled_texts = []
        for url in urls:
            try:
                text = crawl_page(url)
                crawled_texts.append((url, text))
            except Exception as e:
                print(f"Error crawling {url}: {e}")
        self.results = crawled_texts
        return self.results