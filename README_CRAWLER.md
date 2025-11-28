# Website Crawler

A Python script to crawl websites and save HTML files locally.

## Installation

Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Crawl a single website:
```bash
python crawl_websites.py https://example.com
```

Crawl multiple websites:
```bash
python crawl_websites.py https://example.com https://another-site.com
```

### Options

- `-o, --output DIR`: Specify output directory (default: `crawled_pages`)
- `-d, --delay SECONDS`: Delay between requests in seconds (default: 1)
- `-t, --timeout SECONDS`: Request timeout in seconds (default: 10)
- `-m, --max-pages NUMBER`: Maximum pages to crawl per website (default: 50)
- `--follow-links`: Follow links on pages to crawl more pages (stays within same domain)

### Examples

Crawl with link following (up to 20 pages per site):
```bash
python crawl_websites.py --follow-links --max-pages 20 https://example.com
```

Custom output directory and delay:
```bash
python crawl_websites.py -o my_pages --delay 2 https://example.com
```

Crawl multiple sites with custom settings:
```bash
python crawl_websites.py --follow-links --max-pages 100 -d 0.5 https://site1.com https://site2.com
```

## Output

HTML files are saved in the specified output directory (default: `crawled_pages/`). Files are named based on the domain and path of the URL.

## Notes

- The script respects rate limiting with configurable delays
- It includes retry logic for failed requests
- When using `--follow-links`, it only follows links within the same domain
- BeautifulSoup4 is optional but recommended for link following functionality

