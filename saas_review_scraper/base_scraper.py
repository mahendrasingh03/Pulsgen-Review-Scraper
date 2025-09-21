"""
Base scraper class for SaaS review platforms.
"""

import logging
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from utils import RequestUtils, DateUtils, ValidationUtils


class BaseScraper(ABC):
    """Abstract base class for review scrapers."""
    
    def __init__(self, company_name: str, start_date: str, end_date: str):
        """
        Initialize scraper.
        
        Args:
            company_name: Name of the company to scrape reviews for
            start_date: Start date for review period (YYYY-MM-DD)
            end_date: End date for review period (YYYY-MM-DD)
        """
        self.company_name = company_name.strip()
        self.start_date = start_date
        self.end_date = end_date
        self.request_utils = RequestUtils()
        
        # Validate inputs
        if not ValidationUtils.validate_company_name(company_name):
            raise ValueError("Invalid company name")
        
        if not ValidationUtils.validate_date_range(start_date, end_date):
            raise ValueError("Invalid date range")
    
    @abstractmethod
    def search_company(self) -> Optional[str]:
        """
        Search for the company and return the URL or identifier.
        
        Returns:
            Company URL/identifier or None if not found
        """
        pass
    
    @abstractmethod
    def scrape_reviews_page(self, page_url: str) -> List[Dict[str, Any]]:
        """
        Scrape reviews from a single page.
        
        Args:
            page_url: URL of the page to scrape
            
        Returns:
            List of review dictionaries
        """
        pass
    
    @abstractmethod
    def get_next_page_url(self, current_url: str, page_num: int) -> Optional[str]:
        """
        Get URL for the next page of reviews.
        
        Args:
            current_url: Current page URL
            page_num: Current page number
            
        Returns:
            Next page URL or None if no more pages
        """
        pass
    
    @abstractmethod
    def extract_review_data(self, review_element) -> Optional[Dict[str, Any]]:
        """
        Extract review data from a review element.
        
        Args:
            review_element: HTML element containing review data
            
        Returns:
            Review dictionary or None if extraction fails
        """
        pass
    
    def is_review_in_date_range(self, review_date: str) -> bool:
        """
        Check if review date is within the specified range.
        
        Args:
            review_date: Review date string
            
        Returns:
            True if in range, False otherwise
        """
        date_obj = DateUtils.parse_date(review_date)
        return DateUtils.is_date_in_range(date_obj, self.start_date, self.end_date)
    
    def scrape_all_reviews(self, max_pages: int = 50) -> List[Dict[str, Any]]:
        """
        Scrape all reviews for the company within the date range.
        
        Args:
            max_pages: Maximum number of pages to scrape
            
        Returns:
            List of all review dictionaries
        """
        logging.info(f"Starting to scrape reviews for {self.company_name}")
        
        # Search for company
        company_url = self.search_company()
        if not company_url:
            logging.error(f"Could not find company: {self.company_name}")
            return []
        
        logging.info(f"Found company URL: {company_url}")
        
        all_reviews = []
        current_url = company_url
        page_num = 1
        
        while current_url and page_num <= max_pages:
            logging.info(f"Scraping page {page_num}: {current_url}")
            
            # Scrape current page
            page_reviews = self.scrape_reviews_page(current_url)
            
            if not page_reviews:
                logging.warning(f"No reviews found on page {page_num}")
                break
            
            # Filter reviews by date range
            filtered_reviews = []
            out_of_range_count = 0
            
            for review in page_reviews:
                if 'date' in review and review['date']:
                    if self.is_review_in_date_range(review['date']):
                        filtered_reviews.append(review)
                    else:
                        out_of_range_count += 1
                else:
                    # Include reviews without dates
                    filtered_reviews.append(review)
            
            all_reviews.extend(filtered_reviews)
            logging.info(f"Found {len(filtered_reviews)} reviews in date range on page {page_num}")
            
            # If most reviews are out of range, we might have gone too far
            if out_of_range_count > len(filtered_reviews) * 2:
                logging.info("Most reviews are out of date range, stopping pagination")
                break
            
            # Get next page URL
            page_num += 1
            current_url = self.get_next_page_url(current_url, page_num)
        
        logging.info(f"Scraped {len(all_reviews)} total reviews for {self.company_name}")
        return all_reviews
    
    def normalize_review_data(self, raw_review: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize review data to standard format.
        
        Args:
            raw_review: Raw review dictionary
            
        Returns:
            Normalized review dictionary
        """
        normalized = {
            'title': raw_review.get('title', '').strip(),
            'description': raw_review.get('description', '').strip() or raw_review.get('review', '').strip(),
            'date': raw_review.get('date', ''),
            'source': raw_review.get('source', self.__class__.__name__.lower().replace('scraper', '')),
            'additional_information': {}
        }
        
        # Add additional fields to additional_information
        excluded_keys = {'title', 'description', 'review', 'date', 'source'}
        for key, value in raw_review.items():
            if key not in excluded_keys and value:
                normalized['additional_information'][key] = value
        
        return normalized
