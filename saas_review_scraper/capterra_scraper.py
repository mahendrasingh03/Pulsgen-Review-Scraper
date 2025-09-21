"""
Capterra review scraper implementation.
"""

import logging
import re
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from base_scraper import BaseScraper


class CapterraScraper(BaseScraper):
    """Scraper for Capterra reviews."""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        """Initialize Capterra scraper."""
        super().__init__(company_name, start_date, end_date)
        self.base_url = "https://www.capterra.com"
        self.search_url = "https://www.capterra.com/search/"
    
    def search_company(self) -> Optional[str]:
        """
        Search for company on Capterra and return product URL.
        
        Returns:
            Product review URL or None if not found
        """
        try:
            # Search for the company
            search_params = {
                'query': self.company_name
            }
            
            search_url = f"{self.search_url}?{urllib.parse.urlencode(search_params)}"
            response = self.request_utils.make_request(search_url)
            
            if not response:
                return None
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for product links in search results
            product_links = soup.find_all('a', href=re.compile(r'/p/\d+/'))
            
            if not product_links:
                # Try alternative selectors
                product_links = soup.find_all('a', class_=re.compile(r'product-card'))
            
            for link in product_links:
                product_name = link.get_text(strip=True).lower()
                if self.company_name.lower() in product_name:
                    product_url = link.get('href')
                    if not product_url.startswith('http'):
                        product_url = f"{self.base_url}{product_url}"
                    
                    # Convert to reviews URL
                    if '/p/' in product_url:
                        # Extract product ID
                        match = re.search(r'/p/(\d+)/', product_url)
                        if match:
                            product_id = match.group(1)
                            reviews_url = f"{self.base_url}/reviews/{product_id}/"
                            return reviews_url
                    
                    return product_url
            
            # If no exact match, try the first result
            if product_links:
                first_link = product_links[0]
                product_url = first_link.get('href')
                if not product_url.startswith('http'):
                    product_url = f"{self.base_url}{product_url}"
                
                if '/p/' in product_url:
                    match = re.search(r'/p/(\d+)/', product_url)
                    if match:
                        product_id = match.group(1)
                        reviews_url = f"{self.base_url}/reviews/{product_id}/"
                        return reviews_url
                
                return product_url
            
        except Exception as e:
            logging.error(f"Error searching for company on Capterra: {e}")
        
        return None
    
    def scrape_reviews_page(self, page_url: str) -> List[Dict[str, Any]]:
        """
        Scrape reviews from a Capterra page.
        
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
                review_containers = soup.find_all('div', class_=re.compile(r'review-card|review-item'))
            
            if not review_containers:
                # Try more general selectors
                review_containers = soup.find_all('article') or soup.find_all('div', class_=re.compile(r'review'))
            
            for container in review_containers:
                review_data = self.extract_review_data(container)
                if review_data:
                    reviews.append(self.normalize_review_data(review_data))
            
            return reviews
            
        except Exception as e:
            logging.error(f"Error scraping Capterra page {page_url}: {e}")
            return []
    
    def extract_review_data(self, review_element) -> Optional[Dict[str, Any]]:
        """
        Extract review data from Capterra review element.
        
        Args:
            review_element: BeautifulSoup element containing review
            
        Returns:
            Review dictionary or None if extraction fails
        """
        try:
            review_data = {'source': 'capterra'}
            
            # Extract title
            title_selectors = ['h3', 'h4', '.review-title', '[data-review-title]']
            for selector in title_selectors:
                title_elem = review_element.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    # Remove quotes if present
                    title = re.sub(r'^["\']|["\']$', '', title)
                    review_data['title'] = title
                    break
            
            # Extract review content
            content_selectors = [
                '.review-content',
                '.review-text',
                '.review-body',
                '[data-review-content]',
                '.user-review-text'
            ]
            
            content = ''
            for selector in content_selectors:
                content_elem = review_element.select_one(selector)
                if content_elem:
                    content = content_elem.get_text(strip=True)
                    break
            
            if not content:
                # Try to find paragraphs with substantial text
                paragraphs = review_element.find_all('p')
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if len(text) > 30:
                        content = text
                        break
            
            if not content:
                # Try to find any div with substantial text
                text_divs = review_element.find_all('div')
                for div in text_divs:
                    text = div.get_text(strip=True)
                    if len(text) > 50 and not any(word in text.lower() for word in ['verified', 'reviewed', 'ago', 'helpful']):
                        content = text
                        break
            
            review_data['description'] = content
            
            # Extract date
            date_selectors = [
                'time',
                '.review-date',
                '.date',
                '[data-review-date]'
            ]
            
            for selector in date_selectors:
                date_elem = review_element.select_one(selector)
                if date_elem:
                    date_text = date_elem.get('datetime') or date_elem.get_text(strip=True)
                    if date_text:
                        # Clean up date text
                        date_text = re.sub(r'(Reviewed|on|:)', '', date_text, flags=re.IGNORECASE).strip()
                        review_data['date'] = date_text
                        break
            
            # Extract rating
            rating_selectors = [
                '.star-rating',
                '.rating',
                '[data-rating]',
                '.stars'
            ]
            
            for selector in rating_selectors:
                rating_elem = review_element.select_one(selector)
                if rating_elem:
                    # Look for star rating indicators
                    stars = rating_elem.find_all(['span', 'i'], class_=re.compile(r'star'))
                    if stars:
                        filled_stars = len([s for s in stars if 'filled' in str(s) or 'active' in str(s) or 'fa-star' in str(s)])
                        if filled_stars > 0:
                            review_data['rating'] = filled_stars
                            break
                    
                    # Try to extract rating from text
                    rating_text = rating_elem.get_text(strip=True)
                    rating_match = re.search(r'(\d+(?:\.\d+)?)\s*(?:out of|/)\s*(\d+)', rating_text)
                    if rating_match:
                        review_data['rating'] = float(rating_match.group(1))
                        break
            
            # Extract reviewer information
            reviewer_selectors = [
                '.reviewer-name',
                '.author-name',
                '.user-name',
                '[data-reviewer-name]'
            ]
            
            for selector in reviewer_selectors:
                reviewer_elem = review_element.select_one(selector)
                if reviewer_elem:
                    reviewer_name = reviewer_elem.get_text(strip=True)
                    if reviewer_name:
                        review_data['reviewer_name'] = reviewer_name
                        break
            
            # Extract company info
            company_selectors = [
                '.company-info',
                '.reviewer-company',
                '.user-company'
            ]
            
            for selector in company_selectors:
                company_elem = review_element.select_one(selector)
                if company_elem:
                    company_info = company_elem.get_text(strip=True)
                    if company_info:
                        review_data['reviewer_company'] = company_info
                        break
            
            # Extract pros and cons if available
            pros_elem = review_element.find(text=re.compile(r'Pros?:', re.IGNORECASE))
            if pros_elem:
                pros_parent = pros_elem.parent
                if pros_parent:
                    pros_text = pros_parent.get_text(strip=True)
                    pros_text = re.sub(r'^Pros?:\s*', '', pros_text, flags=re.IGNORECASE)
                    review_data['pros'] = pros_text
            
            cons_elem = review_element.find(text=re.compile(r'Cons?:', re.IGNORECASE))
            if cons_elem:
                cons_parent = cons_elem.parent
                if cons_parent:
                    cons_text = cons_parent.get_text(strip=True)
                    cons_text = re.sub(r'^Cons?:\s*', '', cons_text, flags=re.IGNORECASE)
                    review_data['cons'] = cons_text
            
            # Only return if we have meaningful content
            if review_data.get('title') or review_data.get('description'):
                return review_data
            
        except Exception as e:
            logging.error(f"Error extracting review data: {e}")
        
        return None
    
    def get_next_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Get URL for next page of Capterra reviews.
        
        Args:
            current_url: Current page URL
            page_num: Next page number
            
        Returns:
            Next page URL or None if no more pages
        """
        try:
            # Capterra uses page parameter for pagination
            if '?' in current_url:
                base_url, params = current_url.split('?', 1)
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
                reviews = soup.find_all('div', class_=re.compile(r'review'))
                if reviews:
                    return next_url
            
        except Exception as e:
            logging.error(f"Error getting next Capterra page: {e}")
        
        return None
