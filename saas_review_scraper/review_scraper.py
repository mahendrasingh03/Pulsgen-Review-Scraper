#!/usr/bin/env python3
"""
SaaS Review Scraper - Main Script

This script scrapes product reviews from G2, Capterra, and TrustRadius
for a specified company within a given time period.

Usage:
    python review_scraper.py --company "Slack" --start-date "2023-01-01" --end-date "2023-12-31" --source g2
    python review_scraper.py --company "Zoom" --start-date "2023-06-01" --end-date "2023-12-31" --source all
"""

import argparse
import sys
import os
from datetime import datetime
from typing import List, Dict, Any

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import setup_logging, JSONUtils, ValidationUtils
from g2_scraper import G2Scraper
from capterra_scraper import CapterraScraper
from trustradius_scraper import TrustRadiusScraper


class ReviewScraperOrchestrator:
    """Main orchestrator for review scraping."""
    
    def __init__(self):
        """Initialize the orchestrator."""
        self.scrapers = {
            'g2': G2Scraper,
            'capterra': CapterraScraper,
            'trustradius': TrustRadiusScraper
        }
    
    def get_available_sources(self) -> List[str]:
        """Get list of available review sources."""
        return list(self.scrapers.keys())
    
    def create_scraper(self, source: str, company_name: str, start_date: str, end_date: str):
        """
        Create a scraper instance for the given source.
        
        Args:
            source: Review source (g2, capterra, trustradius)
            company_name: Company name to search for
            start_date: Start date for reviews
            end_date: End date for reviews
            
        Returns:
            Scraper instance
        """
        if source not in self.scrapers:
            raise ValueError(f"Unsupported source: {source}")
        
        return self.scrapers[source](company_name, start_date, end_date)
    
    def scrape_reviews(self, company_name: str, start_date: str, end_date: str, 
                      sources: List[str], max_pages: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """
        Scrape reviews from multiple sources.
        
        Args:
            company_name: Company name to search for
            start_date: Start date for reviews (YYYY-MM-DD)
            end_date: End date for reviews (YYYY-MM-DD)
            sources: List of sources to scrape from
            max_pages: Maximum pages per source
            
        Returns:
            Dictionary with source as key and list of reviews as value
        """
        results = {}
        
        for source in sources:
            print(f"\n{'='*50}")
            print(f"Scraping reviews from {source.upper()}")
            print(f"{'='*50}")
            
            try:
                scraper = self.create_scraper(source, company_name, start_date, end_date)
                reviews = scraper.scrape_all_reviews(max_pages=max_pages)
                results[source] = reviews
                
                print(f"Successfully scraped {len(reviews)} reviews from {source}")
                
            except Exception as e:
                print(f"Error scraping from {source}: {e}")
                results[source] = []
        
        return results
    
    def save_results(self, results: Dict[str, List[Dict[str, Any]]], 
                    company_name: str, output_format: str = 'combined') -> None:
        """
        Save scraping results to JSON files.
        
        Args:
            results: Dictionary of scraped reviews by source
            company_name: Company name for filename
            output_format: 'combined' or 'separate'
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_company_name = "".join(c for c in company_name if c.isalnum() or c in (' ', '-', '_')).rstrip()
        safe_company_name = safe_company_name.replace(' ', '_')
        
        if output_format == 'combined':
            # Combine all reviews into a single file
            all_reviews = []
            for source, reviews in results.items():
                all_reviews.extend(reviews)
            
            filename = f"{safe_company_name}_reviews_{timestamp}.json"
            JSONUtils.save_reviews(all_reviews, filename)
            print(f"\nSaved {len(all_reviews)} total reviews to {filename}")
            
        else:
            # Save separate files for each source
            total_reviews = 0
            for source, reviews in results.items():
                if reviews:
                    filename = f"{safe_company_name}_{source}_reviews_{timestamp}.json"
                    JSONUtils.save_reviews(reviews, filename)
                    total_reviews += len(reviews)
                    print(f"Saved {len(reviews)} reviews from {source} to {filename}")
            
            print(f"\nSaved {total_reviews} total reviews across all sources")
    
    def print_summary(self, results: Dict[str, List[Dict[str, Any]]]) -> None:
        """
        Print summary of scraping results.
        
        Args:
            results: Dictionary of scraped reviews by source
        """
        print(f"\n{'='*50}")
        print("SCRAPING SUMMARY")
        print(f"{'='*50}")
        
        total_reviews = 0
        for source, reviews in results.items():
            count = len(reviews)
            total_reviews += count
            print(f"{source.upper():>15}: {count:>4} reviews")
        
        print(f"{'='*25}")
        print(f"{'TOTAL':>15}: {total_reviews:>4} reviews")
        
        # Print sample review if available
        if total_reviews > 0:
            print(f"\n{'='*50}")
            print("SAMPLE REVIEW")
            print(f"{'='*50}")
            
            for source, reviews in results.items():
                if reviews:
                    sample_review = reviews[0]
                    print(f"Source: {sample_review.get('source', 'Unknown')}")
                    print(f"Title: {sample_review.get('title', 'N/A')}")
                    print(f"Date: {sample_review.get('date', 'N/A')}")
                    description = sample_review.get('description', '')
                    if description:
                        print(f"Description: {description[:200]}{'...' if len(description) > 200 else ''}")
                    break


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Scrape SaaS product reviews from G2, Capterra, and TrustRadius',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Scrape reviews from G2 for Slack
  python review_scraper.py --company "Slack" --start-date "2023-01-01" --end-date "2023-12-31" --source g2
  
  # Scrape reviews from all sources for Zoom
  python review_scraper.py --company "Zoom" --start-date "2023-06-01" --end-date "2023-12-31" --source all
  
  # Scrape from multiple specific sources
  python review_scraper.py --company "Salesforce" --start-date "2023-01-01" --end-date "2023-12-31" --source g2 capterra
        """
    )
    
    parser.add_argument(
        '--company',
        required=True,
        help='Company/product name to search for reviews'
    )
    
    parser.add_argument(
        '--start-date',
        required=True,
        help='Start date for review period (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--end-date', 
        required=True,
        help='End date for review period (YYYY-MM-DD)'
    )
    
    parser.add_argument(
        '--source',
        nargs='+',
        choices=['g2', 'capterra', 'trustradius', 'all'],
        default=['all'],
        help='Review sources to scrape from (default: all)'
    )
    
    parser.add_argument(
        '--max-pages',
        type=int,
        default=10,
        help='Maximum pages to scrape per source (default: 10)'
    )
    
    parser.add_argument(
        '--output-format',
        choices=['combined', 'separate'],
        default='combined',
        help='Output format: combined (single file) or separate (one file per source)'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='Logging level (default: INFO)'
    )
    
    return parser.parse_args()


def validate_arguments(args):
    """
    Validate command line arguments.
    
    Args:
        args: Parsed arguments from argparse
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    # Validate company name
    if not ValidationUtils.validate_company_name(args.company):
        return False, "Company name cannot be empty"
    
    # Validate date range
    if not ValidationUtils.validate_date_range(args.start_date, args.end_date):
        return False, "Invalid date range. Please use YYYY-MM-DD format and ensure start_date <= end_date"
    
    # Validate max pages
    if args.max_pages < 1:
        return False, "Max pages must be at least 1"
    
    return True, ""


def main():
    """Main function."""
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Set up logging
        setup_logging(args.log_level)
        
        # Validate arguments
        is_valid, error_msg = validate_arguments(args)
        if not is_valid:
            print(f"Error: {error_msg}")
            return 1
        
        # Determine sources to scrape
        if 'all' in args.source:
            sources = ['g2', 'capterra', 'trustradius']
        else:
            sources = args.source
        
        print("SaaS Review Scraper")
        print("==================")
        print(f"Company: {args.company}")
        print(f"Date Range: {args.start_date} to {args.end_date}")
        print(f"Sources: {', '.join(sources)}")
        print(f"Max Pages per Source: {args.max_pages}")
        print(f"Output Format: {args.output_format}")
        
        # Create orchestrator and scrape reviews
        orchestrator = ReviewScraperOrchestrator()
        results = orchestrator.scrape_reviews(
            args.company,
            args.start_date,
            args.end_date,
            sources,
            args.max_pages
        )
        
        # Save results
        orchestrator.save_results(results, args.company, args.output_format)
        
        # Print summary
        orchestrator.print_summary(results)
        
        return 0
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
