#!/usr/bin/env python3
"""
Test script for SaaS Review Scraper

This script performs basic validation of the scraper components
to ensure they're working correctly.
"""

import sys
import os
from datetime import datetime, timedelta

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import DateUtils, ValidationUtils, JSONUtils
from review_scraper import ReviewScraperOrchestrator


def test_date_utils():
    """Test date utility functions."""
    print("Testing DateUtils...")
    
    # Test date parsing
    test_dates = [
        "2023-01-01",
        "January 1, 2023",
        "Jan 1, 2023",
        "01/01/2023",
        "2023-01-01 10:30:00"
    ]
    
    for date_str in test_dates:
        parsed = DateUtils.parse_date(date_str)
        if parsed:
            print(f"  ✅ Parsed '{date_str}' -> {parsed.strftime('%Y-%m-%d')}")
        else:
            print(f"  ❌ Failed to parse '{date_str}'")
    
    # Test date range validation
    start_date = "2023-01-01"
    end_date = "2023-12-31"
    is_valid = DateUtils.is_date_in_range(
        datetime(2023, 6, 15), 
        start_date, 
        end_date
    )
    print(f"  ✅ Date range validation: {is_valid}")
    
    print()


def test_validation_utils():
    """Test validation utility functions."""
    print("Testing ValidationUtils...")
    
    # Test company name validation
    test_companies = ["Slack", "  Google  ", "", None]
    for company in test_companies:
        is_valid = ValidationUtils.validate_company_name(company)
        print(f"  Company '{company}': {'✅ Valid' if is_valid else '❌ Invalid'}")
    
    # Test date range validation
    test_ranges = [
        ("2023-01-01", "2023-12-31"),
        ("2023-12-31", "2023-01-01"),  # Invalid order
        ("invalid", "2023-12-31"),     # Invalid format
    ]
    
    for start, end in test_ranges:
        is_valid = ValidationUtils.validate_date_range(start, end)
        print(f"  Date range {start} to {end}: {'✅ Valid' if is_valid else '❌ Invalid'}")
    
    # Test source validation
    test_sources = ["g2", "capterra", "trustradius", "invalid"]
    for source in test_sources:
        is_valid = ValidationUtils.validate_source(source)
        print(f"  Source '{source}': {'✅ Valid' if is_valid else '❌ Invalid'}")
    
    print()


def test_json_utils():
    """Test JSON utility functions."""
    print("Testing JSONUtils...")
    
    # Create sample review data
    sample_reviews = [
        {
            "title": "Great product!",
            "description": "This is a test review for validation.",
            "date": "2023-06-15",
            "source": "test",
            "additional_information": {
                "rating": 5,
                "reviewer_name": "Test User"
            }
        }
    ]
    
    # Test saving
    test_filename = "test_reviews.json"
    success = JSONUtils.save_reviews(sample_reviews, test_filename)
    print(f"  Save operation: {'✅ Success' if success else '❌ Failed'}")
    
    # Test loading
    if success:
        loaded_reviews = JSONUtils.load_reviews(test_filename)
        if loaded_reviews and len(loaded_reviews) == len(sample_reviews):
            print(f"  Load operation: ✅ Success (loaded {len(loaded_reviews)} reviews)")
        else:
            print("  Load operation: ❌ Failed")
        
        # Clean up test file
        try:
            os.remove(test_filename)
            print("  Cleanup: ✅ Test file removed")
        except:
            print("  Cleanup: ⚠️  Could not remove test file")
    
    print()


def test_orchestrator():
    """Test the main orchestrator."""
    print("Testing ReviewScraperOrchestrator...")
    
    orchestrator = ReviewScraperOrchestrator()
    
    # Test available sources
    sources = orchestrator.get_available_sources()
    expected_sources = ['g2', 'capterra', 'trustradius']
    if set(sources) == set(expected_sources):
        print(f"  Available sources: ✅ {sources}")
    else:
        print(f"  Available sources: ❌ Expected {expected_sources}, got {sources}")
    
    # Test scraper creation (without actually scraping)
    try:
        scraper = orchestrator.create_scraper('g2', 'Test Company', '2023-01-01', '2023-12-31')
        print(f"  Scraper creation: ✅ Successfully created G2 scraper")
    except Exception as e:
        print(f"  Scraper creation: ❌ Failed - {e}")
    
    # Test invalid source
    try:
        scraper = orchestrator.create_scraper('invalid', 'Test Company', '2023-01-01', '2023-12-31')
        print(f"  Invalid source handling: ❌ Should have raised error")
    except ValueError:
        print(f"  Invalid source handling: ✅ Correctly raised error")
    except Exception as e:
        print(f"  Invalid source handling: ❌ Unexpected error - {e}")
    
    print()


def test_cli_help():
    """Test if the CLI help works."""
    print("Testing CLI interface...")
    
    # Test help command
    try:
        import subprocess
        result = subprocess.run([
            sys.executable, 'review_scraper.py', '--help'
        ], capture_output=True, text=True, timeout=10)
        
        if result.returncode == 0 and 'SaaS product reviews' in result.stdout:
            print("  CLI help: ✅ Working correctly")
        else:
            print("  CLI help: ❌ Not working as expected")
    except Exception as e:
        print(f"  CLI help: ⚠️  Could not test - {e}")
    
    print()


def run_all_tests():
    """Run all validation tests."""
    print("=" * 60)
    print("SaaS Review Scraper - Validation Tests")
    print("=" * 60)
    print()
    
    test_date_utils()
    test_validation_utils()
    test_json_utils()
    test_orchestrator()
    test_cli_help()
    
    print("=" * 60)
    print("Validation complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Install dependencies: pip install -r requirements.txt")
    print("2. Test with a real company:")
    print("   python review_scraper.py --company \"Slack\" --start-date \"2023-01-01\" --end-date \"2023-12-31\" --source g2 --max-pages 1")
    print()


if __name__ == "__main__":
    run_all_tests()
