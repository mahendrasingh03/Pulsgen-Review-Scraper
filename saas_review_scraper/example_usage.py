#!/usr/bin/env python3
"""
Example usage of the SaaS Review Scraper

This script demonstrates how to use the scraper programmatically
instead of through the command line interface.
"""

import sys
import os

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from review_scraper import ReviewScraperOrchestrator
from utils import setup_logging


def example_programmatic_usage():
    """
    Example of how to use the scraper programmatically.
    """
    print("SaaS Review Scraper - Programmatic Usage Example")
    print("=" * 50)
    
    # Setup logging
    setup_logging('INFO')
    
    # Create orchestrator
    orchestrator = ReviewScraperOrchestrator()
    
    # Configure scraping parameters
    company_name = "Slack"
    start_date = "2023-01-01"
    end_date = "2023-12-31"
    sources = ["g2"]  # Start with just G2 for testing
    max_pages = 1  # Limit to 1 page for testing
    
    print(f"Company: {company_name}")
    print(f"Date Range: {start_date} to {end_date}")
    print(f"Sources: {', '.join(sources)}")
    print(f"Max Pages: {max_pages}")
    print()
    
    # Note: This is a demonstration - actual scraping may be blocked
    # by anti-bot measures and should be used responsibly
    print("Note: This is a demonstration script.")
    print("Actual web scraping should be done responsibly and in")
    print("compliance with website terms of service.")
    print()
    
    # Show available scrapers
    available_sources = orchestrator.get_available_sources()
    print(f"Available scrapers: {available_sources}")
    
    # Create a scraper instance (without running it)
    try:
        scraper = orchestrator.create_scraper('g2', company_name, start_date, end_date)
        print("✅ Successfully created G2 scraper instance")
    except Exception as e:
        print(f"❌ Error creating scraper: {e}")
    
    print()
    print("To run actual scraping, use the command line interface:")
    print(f'python review_scraper.py --company "{company_name}" --start-date "{start_date}" --end-date "{end_date}" --source g2 --max-pages 1')


if __name__ == "__main__":
    example_programmatic_usage()
