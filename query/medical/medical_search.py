"""Web search, crawling, and FAISS-based retrieval fallback for medical queries."""

import logging
from typing import Dict, List

from bs4 import BeautifulSoup
from ddgs import DDGS
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from ..config import get_env, load_env
from ..core import AnswerQuery, get_llm
from ..prompt_templates import MEDICAL_ANSWER_PROMPT, MEDICAL_SYSTEM_PROMPT

logger = logging.getLogger(__name__)
load_env()


def web_search(query: str, max_results: int = 5) -> List[str]:
    """Search DuckDuckGo and return result URLs."""
    with DDGS() as ddgs:
        results = ddgs.text(query, max_results=max_results)
    return [r.get("href") for r in results if r.get("href")]


def clean_text(soup: BeautifulSoup) -> str:
    """Extract readable text from BeautifulSoup document, removing scripts and styles."""
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    raw_text = soup.get_text(separator="\n")
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    return "\n".join(lines)


def crawl_page(url: str, timeout: int = 10000) -> str:
    """Crawl a web page with headless Chromium and return cleaned text."""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page()
                page.goto(url, timeout=timeout)
                content = page.content()
            finally:
                browser.close()

        soup = BeautifulSoup(content, "html.parser")
        return clean_text(soup)
    except (PlaywrightError, PlaywrightTimeoutError) as exc:
        logger.warning("Không thể truy cập %s: %s", url, exc)
        return ""
    except Exception as exc:
        logger.warning("Lỗi khi crawl %s: %s", url, exc)
        return ""


class WebSearchCrawler:
    """Search the web and crawl the top result pages."""

    def __init__(self, max_results: int = 5):
        self.max_results = max_results

    def search(self, query: str) -> List[str]:
        return web_search(query, self.max_results)

    def crawl(self, urls: List[str]) -> Dict[str, str]:
        return {url: crawl_page(url) for url in urls}

    def search_and_crawl(self, query: str) -> Dict[str, str]:
        urls = self.search(query)
        if not urls:
            logger.info("No search results found for query: %s", query)
            return {}
        return self.crawl(urls)


class WebInfoRetriever:
    """Split crawled web pages into chunks and retrieve relevant passages with FAISS."""

    def __init__(self, top_k: int = 5, threshold: float = 0.1):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=50,
        )
        self.embedder = GoogleGenerativeAIEmbeddings(
            model="models/text-embedding-004",
            google_api_key=get_env("GOOGLE_API_KEY", required=True),
        )
        self.top_k = top_k
        self.threshold = threshold

    def chunk_text(self, text: str) -> List[str]:
        return self.splitter.split_text(text)

    def retrieve(self, contexts: Dict[str, str]):
        relevant_chunks: List[Document] = []
        for url, text in contexts.items():
            if not text:
                continue
            for i, chunk in enumerate(self.chunk_text(text)):
                relevant_chunks.append(
                    Document(
                        page_content=chunk,
                        metadata={"source": url, "chunk_id": i},
                    )
                )
        if not relevant_chunks:
            logger.info("No relevant chunks extracted from crawled pages.")
            return None

        vectorstore = FAISS.from_documents(relevant_chunks, self.embedder)
        return vectorstore.as_retriever(search_kwargs={"k": self.top_k})


class MedicalSearch:
    """End-to-end web search + retrieval + answer generation for medical queries."""

    def __init__(self, max_results: int = 3):
        self.llm = get_llm()
        self.prompt = self._create_prompt()
        self.structured_llm = self.llm.with_structured_output(AnswerQuery)
        self.max_results = max_results
        self.web_crawler = WebSearchCrawler(max_results=self.max_results)
        self.info_retriever = WebInfoRetriever()
        self.search_chain = self.prompt | self.structured_llm

    def _create_prompt(self) -> ChatPromptTemplate:
        return ChatPromptTemplate.from_messages([
            ("system", MEDICAL_SYSTEM_PROMPT),
            ("human", MEDICAL_ANSWER_PROMPT),
        ])

    def answer_query(self, query: str, context: str) -> AnswerQuery:
        return self.search_chain.invoke({"query": query, "context": context})

    def answer(self, query: str) -> AnswerQuery:
        web_infos = self.web_crawler.search_and_crawl(query)
        retriever = self.info_retriever.retrieve(web_infos)
        if not retriever:
            return AnswerQuery(
                answer="Xin lỗi, tôi không tìm thấy thông tin phù hợp để trả lời câu hỏi của bạn.",
                source="Không có nguồn.",
            )

        relevant_docs = retriever.invoke(query)
        logger.info("Found %d relevant web documents.", len(relevant_docs))
        combined_context = "\n\n".join(
            f"[Nguồn: {doc.metadata.get('source', 'unknown')}] {doc.page_content}"
            for doc in relevant_docs
        )
        return self.answer_query(query, combined_context)