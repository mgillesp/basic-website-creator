#!/usr/bin/env python3
"""
Website Crawler Script
Crawls one or more websites and saves HTML files locally.
"""

import argparse
import os
import sys
import time
from urllib.parse import urlparse, urljoin, urlunparse
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Default settings
DEFAULT_DELAY = 1  # seconds between requests
DEFAULT_TIMEOUT = 10  # seconds
DEFAULT_MAX_PAGES = 50  # maximum pages to crawl per site
DEFAULT_USER_AGENT = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'


class WebsiteCrawler:
    def __init__(self, output_dir='crawled_pages', delay=1, timeout=10, max_pages=50, follow_links=False):
        self.output_dir = Path(output_dir)
        self.delay = delay
        self.timeout = timeout
        self.max_pages = max_pages
        self.follow_links = follow_links
        self.visited_urls = set()
        self.session = self._create_session()
        
        # Create output directory
        self.output_dir.mkdir(exist_ok=True)
    
    def _create_session(self):
        """Create a requests session with retry strategy."""
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        session.headers.update({'User-Agent': DEFAULT_USER_AGENT})
        return session
    
    def _sanitize_filename(self, url):
        """Convert URL to a safe filename."""
        parsed = urlparse(url)
        # Create filename from domain and path
        domain = parsed.netloc.replace('www.', '')
        path = parsed.path.strip('/').replace('/', '_') or 'index'
        # Remove query and fragment for filename
        filename = f"{domain}_{path}.html"
        # Remove invalid characters
        filename = "".join(c for c in filename if c.isalnum() or c in "._-")
        return filename[:200]  # Limit length
    
    def _get_links_from_html(self, html_content, base_url):
        """Extract links from HTML content."""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')
            links = []
            for tag in soup.find_all('a', href=True):
                href = tag['href']
                absolute_url = urljoin(base_url, href)
                # Only keep links from the same domain
                if urlparse(absolute_url).netloc == urlparse(base_url).netloc:
                    links.append(absolute_url)
            return links
        except ImportError:
            print("Warning: beautifulsoup4 not installed. Link following disabled.")
            return []
    
    def _save_html(self, url, html_content):
        """Save HTML content to file."""
        filename = self._sanitize_filename(url)
        filepath = self.output_dir / filename
        
        # If file exists, add a number suffix
        counter = 1
        original_filepath = filepath
        while filepath.exists():
            stem = original_filepath.stem
            suffix = original_filepath.suffix
            filepath = self.output_dir / f"{stem}_{counter}{suffix}"
            counter += 1
        
        try:
            filepath.write_text(html_content, encoding='utf-8')
            print(f"  ✓ Saved: {filepath}")
            return filepath
        except Exception as e:
            print(f"  ✗ Error saving {filepath}: {e}")
            return None
    
    def crawl_url(self, url):
        """Crawl a single URL and optionally follow links."""
        # Normalize URL
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        parsed = urlparse(url)
        base_url = f"{parsed.scheme}://{parsed.netloc}"
        
        print(f"\n{'='*60}")
        print(f"Crawling: {url}")
        print(f"{'='*60}")
        
        urls_to_visit = [url]
        pages_crawled = 0
        
        while urls_to_visit and pages_crawled < self.max_pages:
            current_url = urls_to_visit.pop(0)
            
            # Skip if already visited
            if current_url in self.visited_urls:
                continue
            
            self.visited_urls.add(current_url)
            
            try:
                print(f"\n[{pages_crawled + 1}/{self.max_pages}] Fetching: {current_url}")
                response = self.session.get(current_url, timeout=self.timeout)
                response.raise_for_status()
                
                # Save HTML
                self._save_html(current_url, response.text)
                pages_crawled += 1
                
                # If following links, extract and add new URLs
                if self.follow_links and pages_crawled < self.max_pages:
                    links = self._get_links_from_html(response.text, current_url)
                    for link in links:
                        if link not in self.visited_urls and link not in urls_to_visit:
                            urls_to_visit.append(link)
                
                # Respect delay between requests
                if pages_crawled < self.max_pages and urls_to_visit:
                    time.sleep(self.delay)
                    
            except requests.exceptions.RequestException as e:
                print(f"  ✗ Error fetching {current_url}: {e}")
            except Exception as e:
                print(f"  ✗ Unexpected error: {e}")
        
        print(f"\n✓ Completed crawling {url}")
        print(f"  Pages saved: {pages_crawled}")
        return pages_crawled


def main():
    parser = argparse.ArgumentParser(
        description='Crawl websites and save HTML files locally',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Crawl a single website
  python crawl_websites.py https://example.com
  
  # Crawl multiple websites
  python crawl_websites.py https://example.com https://another-site.com
  
  # Crawl with link following (up to 20 pages per site)
  python crawl_websites.py --follow-links --max-pages 20 https://example.com
  
  # Custom output directory and delay
  python crawl_websites.py -o my_pages --delay 2 https://example.com
        """
    )
    
    parser.add_argument(
        'urls',
        nargs='+',
        help='One or more website URLs to crawl'
    )
    
    parser.add_argument(
        '-o', '--output',
        default='crawled_pages',
        help='Output directory for saved HTML files (default: crawled_pages)'
    )
    
    parser.add_argument(
        '-d', '--delay',
        type=float,
        default=DEFAULT_DELAY,
        help=f'Delay between requests in seconds (default: {DEFAULT_DELAY})'
    )
    
    parser.add_argument(
        '-t', '--timeout',
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f'Request timeout in seconds (default: {DEFAULT_TIMEOUT})'
    )
    
    parser.add_argument(
        '-m', '--max-pages',
        type=int,
        default=DEFAULT_MAX_PAGES,
        help=f'Maximum pages to crawl per website (default: {DEFAULT_MAX_PAGES})'
    )
    
    parser.add_argument(
        '--follow-links',
        action='store_true',
        help='Follow links on pages to crawl more pages (stays within same domain)'
    )
    
    args = parser.parse_args()
    
    # Create crawler instance
    crawler = WebsiteCrawler(
        output_dir=args.output,
        delay=args.delay,
        timeout=args.timeout,
        max_pages=args.max_pages,
        follow_links=args.follow_links
    )
    
    # Crawl each URL
    total_pages = 0
    for url in args.urls:
        try:
            pages = crawler.crawl_url(url)
            total_pages += pages
        except KeyboardInterrupt:
            print("\n\nCrawling interrupted by user.")
            sys.exit(1)
        except Exception as e:
            print(f"\n✗ Error crawling {url}: {e}")
            continue
    
    print(f"\n{'='*60}")
    print(f"Crawling complete!")
    print(f"Total pages saved: {total_pages}")
    print(f"Output directory: {crawler.output_dir.absolute()}")
    print(f"{'='*60}\n")


if __name__ == '__main__':
    main()

