from bs4 import BeautifulSoup
import re
from typing import Optional

class StoryParser:
    @staticmethod
    def clean_text(text: str) -> str:
        if not text:
            return ""
        
        ads_patterns = [
            r"Truyện được cập nhật nhanh nhất tại.*",
            r"Chúc bạn đọc truyện vui vẻ.*",
            r"Đọc truyện tại trang web.*",
            r"Sưu tầm bởi.*"
        ]
        for pattern in ads_patterns:
            text = re.sub(pattern, "", text, flags=re.IGNORECASE)

        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n\s*\n+', '\n\n', text)
        
        return text.strip()

    @staticmethod
    def parse_chapter(html_content: str, selector: str) -> Optional[str]:
        if not html_content:
            return None
        soup = BeautifulSoup(html_content, 'html.parser')
        
        for tag in soup(['script', 'style', 'iframe', 'ins', 'ads', 'nav', 'header', 'footer']):
            tag.decompose()
        content_div = soup.select_one(selector)
        
        if not content_div:
            return None
        raw_text = content_div.get_text(separator='\n')
        
        return StoryParser.clean_text(raw_text)

    @staticmethod
    def parse_list_chapters(html_content: str, chapter_link_selector: str) -> list[str]:
        soup = BeautifulSoup(html_content, 'html.parser')
        links = soup.select(chapter_link_selector)
        # Trả về danh sách URL tuyệt đối
        return [link.get('href') for link in links if link.get('href')]

    @staticmethod
    def get_total_pages(html_content: str, selector: str) -> int:
        if not html_content:
            return 1
        soup = BeautifulSoup(html_content, 'html.parser')
        last_page_element = soup.select_one(selector)
        
        if last_page_element:
            text = last_page_element.get_text(strip=True)
            href = last_page_element.get('href', '')
            
            numbers = re.findall(r'\d+', text + href)
            if numbers:
                return int(numbers[-1]) 
        return 1