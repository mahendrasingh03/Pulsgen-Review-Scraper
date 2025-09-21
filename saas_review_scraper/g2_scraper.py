"""
G2 review scraper implementation.
"""

import logging
import re
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from base_scraper import BaseScraper


class G2Scraper(BaseScraper):
    """Scraper for G2 reviews."""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        """Initialize G2 scraper."""
        super().__init__(company_name, start_date, end_date)
        self.base_url = "https://www.g2.com"
        self.search_url = "https://www.g2.com/search"
    
    def search_company(self) -> Optional[str]:
        """
        Search for company on G2 and return product URL.
        
        Returns:
            Product review URL or None if not found
        """
        try:
            # Try common product URL patterns first (fallback approach)
            common_patterns = [
                f"https://www.g2.com/products/{self.company_name.lower().replace(' ', '-')}/reviews",
                f"https://www.g2.com/products/{self.company_name.lower()}/reviews",
                f"https://www.g2.com/products/{self.company_name.lower().replace(' ', '')}/reviews"
            ]
            
            for url in common_patterns:
                response = self.request_utils.make_request(url)
                if response and response.status_code == 200:
                    logging.info(f"Found direct URL: {url}")
                    return url
            
            # Fallback to search if direct URLs don't work
            search_params = {
                'query': self.company_name,
                'filters[product_category][]': '',
                'utf8': '✓'
            }
            
            search_url = f"{self.search_url}?{urllib.parse.urlencode(search_params)}"
            response = self.request_utils.make_request(search_url)
            
            if not response:
                return None
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for product links in search results
            product_links = soup.find_all('a', {'data-track-event-name': 'product_search_result_clicked'})
            
            if not product_links:
                # Try alternative selectors
                product_links = soup.find_all('a', href=re.compile(r'/products/[^/]+$'))
            
            for link in product_links:
                product_name = link.get_text(strip=True).lower()
                if self.company_name.lower() in product_name:
                    product_url = link.get('href')
                    if not product_url.startswith('http'):
                        product_url = f"{self.base_url}{product_url}"
                    
                    # Convert to reviews URL
                    if '/products/' in product_url and not '/reviews' in product_url:
                        reviews_url = f"{product_url}/reviews"
                        return reviews_url
                    
                    return product_url
            
            # If no exact match, try the first result
            if product_links:
                first_link = product_links[0]
                product_url = first_link.get('href')
                if not product_url.startswith('http'):
                    product_url = f"{self.base_url}{product_url}"
                
                if '/products/' in product_url and not '/reviews' in product_url:
                    reviews_url = f"{product_url}/reviews"
                    return reviews_url
                
                return product_url
            
        except Exception as e:
            logging.error(f"Error searching for company on G2: {e}")
        
        return None
    
    def scrape_reviews_page(self, page_url: str) -> List[Dict[str, Any]]:
        """
        Scrape reviews from a G2 page.
        
        Args:
            page_url: URL of the reviews page
            
        Returns:
            List of review dictionaries
        """
        try:
            response = self.request_utils.make_request(page_url)
            if not response:
                return []
            
            soup = BeautifulSoup(response.text, 'html.parser')
            reviews = []
            
            # Find review containers
            review_containers = soup.find_all('div', {'data-review-id': True})
            
            if not review_containers:
                # Try alternative selectors
                review_containers = soup.find_all('div', class_=re.compile(r'paper paper--white paper--box'))
            
            for container in review_containers:
                review_data = self.extract_review_data(container)
                if review_data:
                    reviews.append(self.normalize_review_data(review_data))
            
            return reviews
            
        except Exception as e:
            logging.error(f"Error scraping G2 page {page_url}: {e}")
            return []
    
    def extract_review_data(self, review_element) -> Optional[Dict[str, Any]]:
        """
        Extract review data from G2 review element.
        
        Args:
            review_element: BeautifulSoup element containing review
            
        Returns:
            Review dictionary or None if extraction fails
        """
        try:
            review_data = {'source': 'g2'}
            
            # Extract title
            title_elem = review_element.find('h3') or review_element.find('h4')
            if title_elem:
                # Remove quotes if present
                title = title_elem.get_text(strip=True)
                title = re.sub(r'^["\']|["\']$', '', title)
                review_data['title'] = title
            
            # Extract review content
            content_selectors = [
                '[data-content="review-body"]',
                '.review-body',
                '.review-text',
                '[itemprop="reviewBody"]'
            ]
            
            content = ''
            for selector in content_selectors:
                content_elem = review_element.select_one(selector)
                if content_elem:
                    content = content_elem.get_text(strip=True)
                    break
            
            if not content:
                # Try to find any div with substantial text
                text_divs = review_element.find_all('div')
                for div in text_divs:
                    text = div.get_text(strip=True)
                    if len(text) > 50 and not any(word in text.lower() for word in ['verified', 'reviewed', 'ago']):
                        content = text
                        break
            
            review_data['description'] = content
            
            # Extract date
            date_selectors = [
                'time',
                '[data-content="review-date"]',
                '.review-date',
                '.date'
            ]
            
            for selector in date_selectors:
                date_elem = review_element.select_one(selector)
                if date_elem:
                    date_text = date_elem.get('datetime') or date_elem.get_text(strip=True)
                    if date_text:
                        review_data['date'] = date_text
                        break
            
            # Extract rating
            rating_elem = review_element.find('div', class_=re.compile(r'stars|rating'))
            if rating_elem:
                # Look for star rating indicators
                stars = rating_elem.find_all('span', class_=re.compile(r'star'))
                filled_stars = len([s for s in stars if 'filled' in str(s) or 'active' in str(s)])
                if filled_stars > 0:
                    review_data['rating'] = filled_stars
            
            # Extract reviewer information
            reviewer_elem = review_element.find('div', class_=re.compile(r'reviewer|author'))
            if reviewer_elem:
                reviewer_name = reviewer_elem.find('span') or reviewer_elem.find('strong')
                if reviewer_name:
                    review_data['reviewer_name'] = reviewer_name.get_text(strip=True)
            
            # Extract company size or industry if available
            meta_info = review_element.find('div', class_=re.compile(r'meta|info'))
            if meta_info:
                meta_text = meta_info.get_text(strip=True)
                if meta_text:
                    review_data['reviewer_info'] = meta_text
            
            # Only return if we have meaningful content
            if review_data.get('title') or review_data.get('description'):
                return review_data
            
        except Exception as e:
            logging.error(f"Error extracting review data: {e}")
        
        return None
    
    def get_next_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Get URL for next page of G2 reviews.
        
        Args:
            current_url: Current page URL
            page_num: Next page number
            
        Returns:
            Next page URL or None if no more pages
        """
        try:
            # G2 uses page parameter for pagination
            if '?' in current_url:
                base_url, params = current_url.split('?', 1)
                # Remove existing page parameter if present
                param_dict = dict(urllib.parse.parse_qsl(params))
                param_dict['page'] = str(page_num)
                next_url = f"{base_url}?{urllib.parse.urlencode(param_dict)}"
            else:
                next_url = f"{current_url}?page={page_num}"
            
            # Check if next page exists
            response = self.request_utils.make_request(next_url)
            if response:
                soup = BeautifulSoup(response.text, 'html.parser')
                # Check if page has reviews
                reviews = soup.find_all('div', {'data-review-id': True})
                if reviews:
                    return next_url
            
        except Exception as e:
            logging.error(f"Error getting next G2 page: {e}")
        
        return None
