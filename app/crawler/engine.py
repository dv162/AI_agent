import httpx
import asyncio
from typing import List, Optional
from app.crawler.parser import StoryParser

class CrawlerEngine:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        }

    async def fetch_page_with_client(self, url: str) -> Optional[str]:
        async with httpx.AsyncClient(headers=self.headers, follow_redirects=True, timeout=20.0) as client:
            try:
                response = await client.get(url)
                if response.status_code == 200:
                    return response.text
                print(f"Lỗi HTTP {response.status_code} tại URL: {url}")
                return None
            except Exception as e:
                print(f"Lỗi kết nối khi fetch {url}: {str(e)}")
                return None

    async def fetch_page_batch(self, client: httpx.AsyncClient, url: str) -> Optional[str]:
        try:
            response = await client.get(url)
            return response.text if response.status_code == 200 else None
        except Exception:
            return None

    async def crawl_batch_urls(self, urls: List[str]) -> List[Optional[str]]:
        async with httpx.AsyncClient(headers=self.headers, follow_redirects=True, timeout=30.0) as client:
            tasks = [self.fetch_page_batch(client, url) for url in urls]
            return await asyncio.gather(*tasks)

    async def process_full_chapter(self, url: str, selector: str) -> Optional[str]:
        html = await self.fetch_page_with_client(url)
        if html:
            return StoryParser.parse_chapter(html, selector)
        return None