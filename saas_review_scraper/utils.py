"""
Utility functions and classes for SaaS review scraping.
"""

import json
import logging
import time
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dateutil import parser
import requests
from fake_useragent import UserAgent


class DateUtils:
    """Utility class for date parsing and validation."""
    
    @staticmethod
    def parse_date(date_string: str) -> Optional[datetime]:
        """
        Parse various date formats into datetime object.
        
        Args:
            date_string: Date string to parse
            
        Returns:
            datetime object or None if parsing fails
        """
        if not date_string:
            return None
            
        try:
            # Try common formats first
            common_formats = [
                "%Y-%m-%d",
                "%m/%d/%Y",
                "%d/%m/%Y",
                "%B %d, %Y",
                "%b %d, %Y",
                "%Y-%m-%d %H:%M:%S",
            ]
            
            for fmt in common_formats:
                try:
                    return datetime.strptime(date_string.strip(), fmt)
                except ValueError:
                    continue
            
            # Use dateutil parser as fallback
            return parser.parse(date_string)
            
        except Exception as e:
            logging.warning(f"Failed to parse date '{date_string}': {e}")
            return None
    
    @staticmethod
    def is_date_in_range(date_obj: datetime, start_date: str, end_date: str) -> bool:
        """
        Check if date is within specified range.
        
        Args:
            date_obj: datetime object to check
            start_date: Start date string
            end_date: End date string
            
        Returns:
            True if date is in range, False otherwise
        """
        if not date_obj:
            return False
            
        start_dt = DateUtils.parse_date(start_date)
        end_dt = DateUtils.parse_date(end_date)
        
        if not start_dt or not end_dt:
            return False
            
        return start_dt <= date_obj <= end_dt


class RequestUtils:
    """Utility class for HTTP requests with retry logic and rate limiting."""
    
    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()
        self.last_request_time = 0
        self.min_delay = 1  # Minimum delay between requests in seconds
        
    def get_headers(self) -> Dict[str, str]:
        """Get headers with random user agent."""
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Cache-Control': 'max-age=0'
        }
    
    def make_request(self, url: str, method: str = 'GET', **kwargs) -> Optional[requests.Response]:
        """
        Make HTTP request with retry logic and rate limiting.
        
        Args:
            url: URL to request
            method: HTTP method
            **kwargs: Additional arguments for requests
            
        Returns:
            Response object or None if failed
        """
        # Rate limiting
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_delay:
            time.sleep(self.min_delay - elapsed + random.uniform(0, 0.5))
        
        headers = kwargs.pop('headers', {})
        headers.update(self.get_headers())
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                self.last_request_time = time.time()
                
                if method.upper() == 'GET':
                    response = self.session.get(url, headers=headers, **kwargs)
                elif method.upper() == 'POST':
                    response = self.session.post(url, headers=headers, **kwargs)
                else:
                    raise ValueError(f"Unsupported method: {method}")
                
                if response.status_code == 200:
                    return response
                elif response.status_code == 429:  # Rate limited
                    wait_time = 2 ** attempt
                    logging.warning(f"Rate limited. Waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                else:
                    logging.warning(f"HTTP {response.status_code} for {url}")
                    
            except requests.exceptions.RequestException as e:
                logging.error(f"Request failed (attempt {attempt + 1}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                    
        return None


class JSONUtils:
    """Utility class for JSON operations."""
    
    @staticmethod
    def save_reviews(reviews: List[Dict[str, Any]], filename: str) -> bool:
        """
        Save reviews to JSON file.
        
        Args:
            reviews: List of review dictionaries
            filename: Output filename
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(reviews, f, indent=2, ensure_ascii=False, default=str)
            logging.info(f"Saved {len(reviews)} reviews to {filename}")
            return True
        except Exception as e:
            logging.error(f"Failed to save reviews to {filename}: {e}")
            return False
    
    @staticmethod
    def load_reviews(filename: str) -> List[Dict[str, Any]]:
        """
        Load reviews from JSON file.
        
        Args:
            filename: Input filename
            
        Returns:
            List of review dictionaries
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Failed to load reviews from {filename}: {e}")
            return []


class ValidationUtils:
    """Utility class for input validation."""
    
    @staticmethod
    def validate_company_name(company_name: str) -> bool:
        """Validate company name."""
        return bool(company_name and company_name.strip())
    
    @staticmethod
    def validate_date_range(start_date: str, end_date: str) -> bool:
        """Validate date range."""
        start_dt = DateUtils.parse_date(start_date)
        end_dt = DateUtils.parse_date(end_date)
        
        if not start_dt or not end_dt:
            return False
            
        return start_dt <= end_dt
    
    @staticmethod
    def validate_source(source: str) -> bool:
        """Validate review source."""
        valid_sources = ['g2', 'capterra', 'trustradius']
        return source.lower() in valid_sources


def setup_logging(level: str = 'INFO') -> None:
    """Set up logging configuration."""
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('scraper.log'),
            logging.StreamHandler()
        ]
    )
