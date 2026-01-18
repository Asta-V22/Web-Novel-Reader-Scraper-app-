import asyncio
import json
import random
import re
from typing import List, Dict, Optional
from datetime import datetime
from playwright.async_api import async_playwright, Browser, Page
from bs4 import BeautifulSoup
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class NovelScraper:
    """Generic web novel scraper using Playwright and BeautifulSoup."""
    
    # Common keywords to remove from content
    AD_KEYWORDS = [
        'advertisement', 'sponsored', 'subscribe', 'patreon',
        'donation', 'support us', 'read more at', 'visit our website',
        'previous chapter', 'next chapter', 'table of contents',
        'chapter list', 'bookmark', 'share this', 'rate this',
        'comment below', 'leave a review', 'follow us', 'discord'
    ]
    
    def __init__(
        self,
        min_delay: float = 2.0,
        max_delay: float = 5.0,
        timeout: int = 30000,
        headless: bool = True
    ):
        """
        Initialize the scraper.
        
        Args:
            min_delay: Minimum delay between requests (seconds)
            max_delay: Maximum delay between requests (seconds)
            timeout: Page load timeout (milliseconds)
            headless: Whether to run browser in headless mode
        """
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.timeout = timeout
        self.headless = headless
        self.browser: Optional[Browser] = None
        
    async def _init_browser(self):
        """Initialize the Playwright browser with anti-detection measures."""
        playwright = await async_playwright().start()
        
        # Launch browser with realistic settings
        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            args=[
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
            ]
        )
        
        logger.info("Browser initialized successfully")
    
    async def _create_page(self) -> Page:
        """Create a new page with realistic browser fingerprint."""
        if not self.browser:
            await self._init_browser()
        
        # Create context with realistic user agent and viewport
        context = await self.browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York',
        )
        
        page = await context.new_page()
        
        # Add extra headers to appear more human-like
        await page.set_extra_http_headers({
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Override navigator.webdriver to avoid detection
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        return page
    
    async def _random_delay(self):
        """Wait for a random duration to mimic human behavior."""
        delay = random.uniform(self.min_delay, self.max_delay)
        logger.info(f"Waiting {delay:.2f} seconds...")
        await asyncio.sleep(delay)
    
    def _clean_text(self, text: str) -> str:
        """
        Clean extracted text by removing ads and unwanted content.
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Split into lines for filtering
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if line contains ad keywords
            line_lower = line.lower()
            if any(keyword in line_lower for keyword in self.AD_KEYWORDS):
                logger.debug(f"Filtered out line: {line[:50]}...")
                continue
            
            # Filter out very short lines (likely navigation)
            if len(line) < 10 and not line.endswith(('.', '!', '?', '"')):
                continue
            
            cleaned_lines.append(line)
        
        # Join lines back together
        cleaned_text = '\n\n'.join(cleaned_lines)
        
        # Remove multiple consecutive newlines
        cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
        
        return cleaned_text.strip()
    
    def _extract_metadata(self, soup: BeautifulSoup, url: str) -> Dict:
        """
        Extract metadata from the page.
        
        Args:
            soup: BeautifulSoup object of the page
            url: URL of the page
            
        Returns:
            Dictionary containing metadata
        """
        metadata = {
            'url': url,
            'scraped_at': datetime.now().isoformat()
        }
        
        # Try to extract title
        title_tag = soup.find('title')
        if title_tag:
            metadata['page_title'] = title_tag.get_text().strip()
        
        # Try to find h1 (often chapter title)
        h1_tag = soup.find('h1')
        if h1_tag:
            metadata['chapter_title'] = h1_tag.get_text().strip()
        
        # Try to find author meta tag
        author_meta = soup.find('meta', attrs={'name': 'author'})
        if author_meta and author_meta.get('content'):
            metadata['author'] = author_meta['content']
        
        return metadata
    
    async def scrape_url(
        self,
        url: str,
        content_selector: str,
        exclude_selectors: Optional[List[str]] = None
    ) -> Dict:
        """
        Scrape a single URL.
        
        Args:
            url: URL to scrape
            content_selector: CSS selector for main content
            exclude_selectors: Optional list of selectors to exclude
            
        Returns:
            Dictionary containing scraped content and metadata
        """
        logger.info(f"Scraping: {url}")
        
        page = await self._create_page()
        
        try:
            # Navigate to the page
            await page.goto(url, wait_until='domcontentloaded', timeout=self.timeout)
            
            # Wait for content to load
            await page.wait_for_selector(content_selector, timeout=self.timeout)
            
            # Additional wait to ensure dynamic content is loaded
            await asyncio.sleep(1)
            
            # Get the page HTML
            html = await page.content()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Extract metadata
            metadata = self._extract_metadata(soup, url)
            
            # Find the main content
            content_element = soup.select_one(content_selector)
            
            if not content_element:
                logger.error(f"Content selector '{content_selector}' not found on {url}")
                return {
                    'success': False,
                    'url': url,
                    'error': 'Content selector not found'
                }
            
            # Remove excluded elements
            if exclude_selectors:
                for selector in exclude_selectors:
                    for element in content_element.select(selector):
                        element.decompose()
            
            # Extract text
            raw_text = content_element.get_text(separator='\n')
            cleaned_text = self._clean_text(raw_text)
            
            # Count words
            word_count = len(cleaned_text.split())
            
            logger.info(f"Successfully scraped {url} ({word_count} words)")
            
            return {
                'success': True,
                'url': url,
                'metadata': metadata,
                'content': cleaned_text,
                'word_count': word_count,
            }
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return {
                'success': False,
                'url': url,
                'error': str(e)
            }
        
        finally:
            await page.close()
    
    async def scrape_multiple(
        self,
        urls: List[str],
        content_selector: str,
        exclude_selectors: Optional[List[str]] = None,
        output_file: str = 'scraped_novel.json'
    ) -> List[Dict]:
        """
        Scrape multiple URLs with random delays between requests.
        
        Args:
            urls: List of URLs to scrape
            content_selector: CSS selector for main content
            exclude_selectors: Optional list of selectors to exclude
            output_file: Path to save JSON output
            
        Returns:
            List of dictionaries containing scraped content
        """
        results = []
        
        logger.info(f"Starting to scrape {len(urls)} URLs...")
        
        for i, url in enumerate(urls, 1):
            logger.info(f"Progress: {i}/{len(urls)}")
            
            # Scrape the URL
            result = await self.scrape_url(url, content_selector, exclude_selectors)
            results.append(result)
            
            # Add delay between requests (except for last one)
            if i < len(urls):
                await self._random_delay()
        
        # Save results to JSON file
        self._save_results(results, output_file)
        
        # Log summary
        successful = sum(1 for r in results if r.get('success', False))
        total_words = sum(r.get('word_count', 0) for r in results if r.get('success', False))
        
        logger.info(f"Scraping complete! {successful}/{len(urls)} successful")
        logger.info(f"Total words scraped: {total_words:,}")
        logger.info(f"Results saved to: {output_file}")
        
        return results
    
    def _save_results(self, results: List[Dict], output_file: str):
        """Save results to a JSON file."""
        output = {
            'scraped_at': datetime.now().isoformat(),
            'total_chapters': len(results),
            'successful': sum(1 for r in results if r.get('success', False)),
            'chapters': results
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Results saved to {output_file}")
    
    async def close(self):
        """Close the browser."""
        if self.browser:
            await self.browser.close()
            logger.info("Browser closed")


async def main():
    """Example usage of the NovelScraper."""
    
    # Example: Scraping a few chapters from a public domain novel site
    # Replace these with your actual URLs and selectors
    
    urls = [
        'https://novelbin.com/b/the-glorious-evolution/chapter-1-levi-larson-a-blind-child-in-a-world-ruled-by-darkness',
        'https://novelbin.com/b/the-glorious-evolution/chapter-2-ashkral',
        'https://novelbin.com/b/the-glorious-evolution/chapter-3-the-sun-disk-towers',
    ]
    
    # CSS selector for the main content (adjust for your target site)
    content_selector = '#chr-content'  # Change this!
    
    # Optional: selectors for elements to exclude (ads, navigation, etc.)
    exclude_selectors = [
        'script',             # Removes the PubFuture ad scripts
        'div[id^="pf-"]',     # Removes any div starting with "pf-" (the ads)
        'div.ads-holder',     # Removes common ad containers
    ]
    
    # Initialize scraper
    scraper = NovelScraper(
        min_delay=2.0,
        max_delay=5.0,
        headless=True
    )
    
    try:
        # Scrape multiple URLs
        results = await scraper.scrape_multiple(
            urls=urls,
            content_selector=content_selector,
            exclude_selectors=exclude_selectors,
            output_file='novel_chapters.json'
        )
        
        # Display summary
        print("\n" + "="*50)
        print("SCRAPING SUMMARY")
        print("="*50)
        for result in results:
            if result['success']:
                print(f"✓ {result['url']}")
                print(f"  Words: {result['word_count']:,}")
            else:
                print(f"✗ {result['url']}")
                print(f"  Error: {result.get('error', 'Unknown error')}")
        print("="*50)
        
    finally:
        await scraper.close()


if __name__ == '__main__':
    # Run the scraper
    asyncio.run(main())