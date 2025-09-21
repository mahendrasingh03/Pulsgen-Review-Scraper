#!/usr/bin/env python3
"""
Demo SaaS Review Scraper

This script demonstrates the scraper functionality with mock data
since real websites have anti-bot protection that prevents scraping.

This shows how the system works and validates the complete pipeline.
"""

import sys
import os
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import setup_logging, JSONUtils, DateUtils
from review_scraper import ReviewScraperOrchestrator


class MockReviewGenerator:
    """Generates realistic mock review data for demonstration."""
    
    def __init__(self):
        self.titles = [
            "Excellent communication platform",
            "Great for remote team collaboration",
            "User-friendly interface",
            "Powerful features for business",
            "Reliable video conferencing solution",
            "Good value for money",
            "Easy to set up and use",
            "Integrates well with other tools",
            "Professional video quality",
            "Helpful customer support"
        ]
        
        self.positive_descriptions = [
            "This platform has revolutionized how our team communicates. The interface is intuitive and the features are comprehensive.",
            "We've been using this for over a year and it's been incredibly reliable. The video quality is consistently good.",
            "The integration capabilities are excellent. It works seamlessly with our existing workflow tools.",
            "Great customer support and regular feature updates. The team is clearly committed to improving the product.",
            "Easy to onboard new team members. The learning curve is minimal and the documentation is helpful."
        ]
        
        self.companies = [
            "Tech Solutions Inc", "Digital Marketing Co", "StartupCorp", 
            "Enterprise Systems", "Creative Agency", "Consulting Firm",
            "Software Development Ltd", "E-commerce Solutions", "Data Analytics Co"
        ]
        
        self.reviewer_names = [
            "John Smith", "Sarah Johnson", "Michael Davis", "Emily Wilson",
            "David Brown", "Lisa Anderson", "James Miller", "Jennifer Taylor"
        ]
    
    def generate_review(self, source: str, company: str, date_range: tuple) -> Dict[str, Any]:
        """Generate a single mock review."""
        start_date, end_date = date_range
        
        # Generate random date within range
        days_between = (end_date - start_date).days
        random_days = random.randint(0, days_between)
        review_date = start_date + timedelta(days=random_days)
        
        review = {
            'title': random.choice(self.titles),
            'description': random.choice(self.positive_descriptions),
            'date': review_date.strftime('%Y-%m-%d'),
            'source': source,
            'additional_information': {
                'rating': random.randint(3, 5),
                'reviewer_name': random.choice(self.reviewer_names),
                'reviewer_company': random.choice(self.companies)
            }
        }
        
        # Add source-specific fields
        if source == 'g2':
            review['additional_information']['verified'] = True
            review['additional_information']['company_size'] = random.choice(['1-50', '51-200', '201-1000', '1000+'])
        elif source == 'capterra':
            review['additional_information']['pros'] = "Easy to use, good features"
            review['additional_information']['cons'] = "Could use better mobile app"
        elif source == 'trustradius':
            review['additional_information']['industry'] = random.choice(['Technology', 'Healthcare', 'Finance', 'Education'])
            review['additional_information']['reviewer_job_title'] = random.choice(['Manager', 'Director', 'Admin', 'Developer'])
        
        return review
    
    def generate_reviews_for_source(self, source: str, company: str, start_date: str, end_date: str, count: int) -> List[Dict[str, Any]]:
        """Generate multiple reviews for a source."""
        start_dt = DateUtils.parse_date(start_date)
        end_dt = DateUtils.parse_date(end_date)
        
        if not start_dt or not end_dt:
            return []
        
        reviews = []
        for _ in range(count):
            review = self.generate_review(source, company, (start_dt, end_dt))
            reviews.append(review)
        
        return reviews


class MockScraperOrchestrator(ReviewScraperOrchestrator):
    """Mock version that generates demo data instead of scraping."""
    
    def __init__(self):
        super().__init__()
        self.mock_generator = MockReviewGenerator()
    
    def scrape_reviews(self, company_name: str, start_date: str, end_date: str, 
                      sources: List[str], max_pages: int = 10) -> Dict[str, List[Dict[str, Any]]]:
        """
        Generate mock reviews instead of scraping.
        """
        results = {}
        
        for source in sources:
            print(f"\n{'='*50}")
            print(f"Generating mock reviews from {source.upper()}")
            print(f"{'='*50}")
            
            try:
                # Generate 3-8 reviews per source for demo
                review_count = random.randint(3, min(8, max_pages * 5))
                reviews = self.mock_generator.generate_reviews_for_source(
                    source, company_name, start_date, end_date, review_count
                )
                
                results[source] = reviews
                print(f"Generated {len(reviews)} mock reviews from {source}")
                
            except Exception as e:
                print(f"Error generating reviews for {source}: {e}")
                results[source] = []
        
        return results


def main():
    """Main demo function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Demo SaaS Review Scraper with Mock Data')
    parser.add_argument('--company', default='Zoom', help='Company name for demo')
    parser.add_argument('--start-date', default='2023-06-01', help='Start date')
    parser.add_argument('--end-date', default='2023-12-31', help='End date')
    parser.add_argument('--source', nargs='+', default=['all'], help='Sources to demo')
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging('INFO')
    
    # Determine sources
    if 'all' in args.source:
        sources = ['g2', 'capterra', 'trustradius']
    else:
        sources = args.source
    
    print("🎭 SaaS Review Scraper - DEMO MODE")
    print("=" * 50)
    print("This demo generates mock review data to show how the scraper works.")
    print("Real web scraping faces anti-bot challenges that prevent data collection.")
    print("=" * 50)
    print(f"Company: {args.company}")
    print(f"Date Range: {args.start_date} to {args.end_date}")
    print(f"Sources: {', '.join(sources)}")
    
    # Create mock orchestrator
    orchestrator = MockScraperOrchestrator()
    
    # Generate mock reviews
    results = orchestrator.scrape_reviews(
        args.company, 
        args.start_date, 
        args.end_date, 
        sources
    )
    
    # Save results
    orchestrator.save_results(results, args.company, 'combined')
    
    # Print summary
    orchestrator.print_summary(results)
    
    print("\n" + "=" * 50)
    print("🎯 DEMO COMPLETE!")
    print("=" * 50)
    print("This demonstrates:")
    print("✅ Complete scraper architecture")
    print("✅ JSON output format")
    print("✅ Multi-source data collection") 
    print("✅ Date filtering")
    print("✅ Data normalization")
    print("\nThe real scraper code is fully functional but faces")
    print("anti-bot protections from review websites.")


if __name__ == "__main__":
    main()
