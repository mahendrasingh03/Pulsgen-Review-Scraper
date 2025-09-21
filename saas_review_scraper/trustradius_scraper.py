"""
TrustRadius review scraper implementation.
"""

import logging
import re
import urllib.parse
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from base_scraper import BaseScraper


class TrustRadiusScraper(BaseScraper):
    """Scraper for TrustRadius reviews."""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        """Initialize TrustRadius scraper."""
        super().__init__(company_name, start_date, end_date)
        self.base_url = "https://www.trustradius.com"
        self.search_url = "https://www.trustradius.com/products"
    
    def search_company(self) -> Optional[str]:
        """
        Search for company on TrustRadius and return product URL.
        
        Returns:
            Product review URL or None if not found
        """
        try:
            # Search for the company
            search_params = {
                'q': self.company_name
            }
            
            search_url = f"{self.search_url}?{urllib.parse.urlencode(search_params)}"
            response = self.request_utils.make_request(search_url)
            
            if not response:
                return None
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for product links in search results
            product_links = soup.find_all('a', href=re.compile(r'/products/[^/]+/?$'))
            
            if not product_links:
                # Try alternative selectors
                product_links = soup.find_all('a', class_=re.compile(r'product-link|product-card'))
            
            for link in product_links:
                product_name = link.get_text(strip=True).lower()
                if self.company_name.lower() in product_name:
                    product_url = link.get('href')
                    if not product_url.startswith('http'):
                        product_url = f"{self.base_url}{product_url}"
                    
                    # Convert to reviews URL
                    if not product_url.endswith('/reviews'):
                        reviews_url = f"{product_url.rstrip('/')}/reviews"
                        return reviews_url
                    
                    return product_url
            
            # If no exact match, try the first result
            if product_links:
                first_link = product_links[0]
                product_url = first_link.get('href')
                if not product_url.startswith('http'):
                    product_url = f"{self.base_url}{product_url}"
                
                if not product_url.endswith('/reviews'):
                    reviews_url = f"{product_url.rstrip('/')}/reviews"
                    return reviews_url
                
                return product_url
            
        except Exception as e:
            logging.error(f"Error searching for company on TrustRadius: {e}")
        
        return None
    
    def scrape_reviews_page(self, page_url: str) -> List[Dict[str, Any]]:
        """
        Scrape reviews from a TrustRadius page.
        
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
                # Try alternative selectors for TrustRadius
                review_containers = soup.find_all('div', class_=re.compile(r'review-card|review-item|review-container'))
            
            if not review_containers:
                # Try more general selectors
                review_containers = soup.find_all('article', class_=re.compile(r'review')) or \
                                 soup.find_all('div', class_=re.compile(r'review'))
            
            for container in review_containers:
                review_data = self.extract_review_data(container)
                if review_data:
                    reviews.append(self.normalize_review_data(review_data))
            
            return reviews
            
        except Exception as e:
            logging.error(f"Error scraping TrustRadius page {page_url}: {e}")
            return []
    
    def extract_review_data(self, review_element) -> Optional[Dict[str, Any]]:
        """
        Extract review data from TrustRadius review element.
        
        Args:
            review_element: BeautifulSoup element containing review
            
        Returns:
            Review dictionary or None if extraction fails
        """
        try:
            review_data = {'source': 'trustradius'}
            
            # Extract title
            title_selectors = [
                'h3', 'h4', 'h5',
                '.review-title',
                '.review-headline',
                '[data-review-title]'
            ]
            
            for selector in title_selectors:
                title_elem = review_element.select_one(selector)
                if title_elem:
                    title = title_elem.get_text(strip=True)
                    # Remove quotes if present
                    title = re.sub(r'^["\']|["\']$', '', title)
                    if title and len(title) > 5:  # Ensure it's not just a short word
                        review_data['title'] = title
                        break
            
            # Extract review content
            content_selectors = [
                '.review-content',
                '.review-text',
                '.review-body',
                '.user-review-text',
                '[data-review-content]'
            ]
            
            content = ''
            for selector in content_selectors:
                content_elem = review_element.select_one(selector)
                if content_elem:
                    content = content_elem.get_text(strip=True)
                    break
            
            if not content:
                # Look for paragraphs with substantial text
                paragraphs = review_element.find_all('p')
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if len(text) > 50:
                        content = text
                        break
            
            if not content:
                # Try to find divs with review content
                text_divs = review_element.find_all('div')
                for div in text_divs:
                    text = div.get_text(strip=True)
                    # Filter out navigation and metadata text
                    if (len(text) > 100 and 
                        not any(word in text.lower() for word in 
                               ['verified', 'helpful', 'report', 'share', 'ago', 'read more'])):
                        content = text
                        break
            
            review_data['description'] = content
            
            # Extract date
            date_selectors = [
                'time',
                '.review-date',
                '.date',
                '.published-date',
                '[data-review-date]'
            ]
            
            for selector in date_selectors:
                date_elem = review_element.select_one(selector)
                if date_elem:
                    date_text = date_elem.get('datetime') or date_elem.get('title') or date_elem.get_text(strip=True)
                    if date_text:
                        # Clean up date text
                        date_text = re.sub(r'(Reviewed|Published|on|:)', '', date_text, flags=re.IGNORECASE).strip()
                        review_data['date'] = date_text
                        break
            
            # Extract rating
            rating_selectors = [
                '.star-rating',
                '.rating',
                '.stars',
                '[data-rating]'
            ]
            
            for selector in rating_selectors:
                rating_elem = review_element.select_one(selector)
                if rating_elem:
                    # Look for filled stars
                    stars = rating_elem.find_all(['span', 'i', 'div'], class_=re.compile(r'star'))
                    if stars:
                        filled_stars = len([s for s in stars if 'filled' in str(s) or 'active' in str(s)])
                        if filled_stars > 0:
                            review_data['rating'] = filled_stars
                            break
                    
                    # Try to extract numerical rating
                    rating_text = rating_elem.get_text(strip=True)
                    rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_text)
                    if rating_match:
                        rating_value = float(rating_match.group(1))
                        if 1 <= rating_value <= 5:
                            review_data['rating'] = rating_value
                            break
            
            # Extract reviewer information
            reviewer_selectors = [
                '.reviewer-name',
                '.author-name',
                '.user-name',
                '.reviewer-info .name'
            ]
            
            for selector in reviewer_selectors:
                reviewer_elem = review_element.select_one(selector)
                if reviewer_elem:
                    reviewer_name = reviewer_elem.get_text(strip=True)
                    if reviewer_name and not reviewer_name.lower() in ['anonymous', 'verified user']:
                        review_data['reviewer_name'] = reviewer_name
                        break
            
            # Extract reviewer job title and company
            job_selectors = [
                '.reviewer-job-title',
                '.job-title',
                '.user-title'
            ]
            
            for selector in job_selectors:
                job_elem = review_element.select_one(selector)
                if job_elem:
                    job_title = job_elem.get_text(strip=True)
                    if job_title:
                        review_data['reviewer_job_title'] = job_title
                        break
            
            # Extract company size
            company_size_elem = review_element.find(text=re.compile(r'Company Size|employees', re.IGNORECASE))
            if company_size_elem:
                company_size_parent = company_size_elem.parent
                if company_size_parent:
                    size_text = company_size_parent.get_text(strip=True)
                    review_data['company_size'] = size_text
            
            # Extract industry
            industry_elem = review_element.find(text=re.compile(r'Industry', re.IGNORECASE))
            if industry_elem:
                industry_parent = industry_elem.parent
                if industry_parent:
                    industry_text = industry_parent.get_text(strip=True)
                    industry_text = re.sub(r'^Industry:?\s*', '', industry_text, flags=re.IGNORECASE)
                    review_data['industry'] = industry_text
            
            # Extract pros and cons
            pros_elem = review_element.find(text=re.compile(r'Pros?:', re.IGNORECASE))
            if pros_elem:
                pros_container = pros_elem.find_parent(['div', 'section', 'p'])
                if pros_container:
                    pros_text = pros_container.get_text(strip=True)
                    pros_text = re.sub(r'^Pros?:?\s*', '', pros_text, flags=re.IGNORECASE)
                    if pros_text:
                        review_data['pros'] = pros_text
            
            cons_elem = review_element.find(text=re.compile(r'Cons?:', re.IGNORECASE))
            if cons_elem:
                cons_container = cons_elem.find_parent(['div', 'section', 'p'])
                if cons_container:
                    cons_text = cons_container.get_text(strip=True)
                    cons_text = re.sub(r'^Cons?:?\s*', '', cons_text, flags=re.IGNORECASE)
                    if cons_text:
                        review_data['cons'] = cons_text
            
            # Only return if we have meaningful content
            if review_data.get('title') or review_data.get('description'):
                return review_data
            
        except Exception as e:
            logging.error(f"Error extracting TrustRadius review data: {e}")
        
        return None
    
    def get_next_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Get URL for next page of TrustRadius reviews.
        
        Args:
            current_url: Current page URL
            page_num: Next page number
            
        Returns:
            Next page URL or None if no more pages
        """
        try:
            # TrustRadius uses page parameter for pagination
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
                if reviews and len(reviews) > 0:
                    return next_url
            
        except Exception as e:
            logging.error(f"Error getting next TrustRadius page: {e}")
        
        return None
