#!/usr/bin/env python3
"""
Selenium-based SaaS Review Scraper

This script uses Selenium WebDriver to control a real browser,
which can bypass some anti-bot measures that block regular HTTP requests.
"""

import sys
import os
import time
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# Add the current directory to Python path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import setup_logging, JSONUtils, DateUtils


class SeleniumReviewScraper:
    """Enhanced scraper using Selenium WebDriver."""
    
    def __init__(self, headless: bool = True):
        """
        Initialize Selenium scraper.
        
        Args:
            headless: Whether to run browser in headless mode
        """
        self.headless = headless
        self.driver = None
        
    def setup_driver(self):
        """Set up Chrome WebDriver with optimal settings."""
        try:
            print("🔧 Setting up Chrome WebDriver...")
            
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless')
                print("  - Running in headless mode")
            else:
                print("  - Running in visible mode")
            
            # Anti-detection settings
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Realistic browser settings
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            # Automatically download and setup ChromeDriver
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            
            # Remove webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            print("✅ Chrome WebDriver setup successful!")
            return True
            
        except Exception as e:
            print(f"❌ Error setting up Chrome driver: {e}")
            print("\n💡 Solutions:")
            print("1. Install Chrome browser from: https://www.google.com/chrome/")
            print("2. Run: pip install --upgrade webdriver-manager")
            print("3. Check if Chrome is in your PATH")
            return False
    
    def scrape_g2_reviews(self, company_name: str, max_reviews: int = 10) -> List[Dict[str, Any]]:
        """
        Scrape reviews from G2 using Selenium.
        
        Args:
            company_name: Company to search for
            max_reviews: Maximum number of reviews to collect
            
        Returns:
            List of review dictionaries
        """
        reviews = []
        
        try:
            # Try direct approach first - many popular products have predictable URLs
            direct_urls = [
                f"https://www.g2.com/products/{company_name.lower().replace(' ', '-')}/reviews",
                f"https://www.g2.com/products/{company_name.lower()}/reviews",
            ]
            
            for direct_url in direct_urls:
                print(f"🔗 Trying direct URL: {direct_url}")
                try:
                    self.driver.get(direct_url)
                    time.sleep(3)
                    
                    # Check if we got a valid reviews page
                    if "reviews" in self.driver.current_url.lower() and "404" not in self.driver.page_source:
                        print("✅ Found direct reviews page!")
                        reviews = self._extract_g2_reviews(max_reviews)
                        if reviews:
                            return reviews
                except Exception as e:
                    print(f"⚠️  Direct URL failed: {e}")
                    continue
            
            # If direct approach fails, try search
            search_url = f"https://www.g2.com/search?query={company_name.replace(' ', '+')}"
            print(f"🔍 Searching G2 for: {company_name}")
            
            self.driver.get(search_url)
            time.sleep(5)  # Wait longer for search results
            
            # Print page title for debugging
            print(f"📄 Page title: {self.driver.title}")
            
            # Try multiple selectors for product links
            product_link_selectors = [
                "a[href*='/products/']",
                "a[data-track-event-name*='product']",
                "a[href*='/products/'][class*='link']",
                "div[class*='search-result'] a",
                ".search-result-item a",
                "[data-testid*='product'] a"
            ]
            
            product_links = []
            for selector in product_link_selectors:
                try:
                    elements = WebDriverWait(self.driver, 5).until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, selector))
                    )
                    if elements:
                        product_links = elements
                        print(f"✅ Found {len(product_links)} product links using selector: {selector}")
                        break
                except TimeoutException:
                    continue
            
            if not product_links:
                # Last resort - get all links and filter
                all_links = self.driver.find_elements(By.TAG_NAME, "a")
                product_links = [link for link in all_links if '/products/' in link.get_attribute('href') or '']
                print(f"🔍 Found {len(product_links)} product links via fallback method")
            
            if product_links:
                for i, link in enumerate(product_links[:5]):  # Try first 5 links
                    try:
                        href = link.get_attribute('href') or ''
                        text = link.text.strip().lower()
                        
                        print(f"🔗 Checking link {i+1}: {text[:50]}... -> {href[:80]}...")
                        
                        # Check if this looks like our target company
                        if (company_name.lower() in text or 
                            company_name.lower() in href.lower() or
                            any(word.lower() in text for word in company_name.split() if len(word) > 2)):
                            
                            print(f"✅ Found matching product: {text}")
                            
                            # Click on the product link
                            self.driver.execute_script("arguments[0].click();", link)
                            time.sleep(4)
                            
                            # Try to navigate to reviews
                            current_url = self.driver.current_url
                            if '/reviews' not in current_url:
                                reviews_url = current_url.rstrip('/') + '/reviews'
                                print(f"📍 Going to reviews: {reviews_url}")
                                self.driver.get(reviews_url)
                                time.sleep(3)
                            
                            # Try to extract reviews
                            reviews = self._extract_g2_reviews(max_reviews)
                            if reviews:
                                return reviews
                            else:
                                print("⚠️  No reviews found on this page, trying next link...")
                        
                    except Exception as e:
                        print(f"⚠️  Error with link {i+1}: {e}")
                        continue
            
            print("⚠️  No suitable product links found")
                
        except Exception as e:
            print(f"❌ Error scraping G2: {e}")
            
        return reviews
    
    def _extract_g2_reviews(self, max_reviews: int) -> List[Dict[str, Any]]:
        """Extract review data from G2 reviews page."""
        reviews = []
        
        try:
            print(f"📍 Current URL: {self.driver.current_url}")
            print(f"📄 Page title: {self.driver.title}")
            
            # Check if we're on a valid G2 page
            if "g2.com" not in self.driver.current_url:
                print("❌ Not on G2 website")
                return reviews
            
            # Check for CAPTCHA or anti-bot challenges
            if self._handle_captcha_challenge():
                print("✅ CAPTCHA/challenge resolved, continuing...")
            
            # Wait a bit for JavaScript to load
            time.sleep(3)
            
            # Try to find any review-like content
            review_selectors = [
                "[data-review-id]",  # G2's data attribute
                "div[class*='review']",  # Any div with 'review' in class
                "article[class*='review']",  # Article elements
                ".paper",  # G2's paper class
                "[class*='ReviewCard']",  # React component names
                "[data-testid*='review']",  # Test IDs
                "div[id*='review']",  # ID attributes
            ]
            
            review_elements = []
            for selector in review_selectors:
                try:
                    elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements and len(elements) > 0:
                        # Filter elements that likely contain review content
                        valid_elements = []
                        for el in elements:
                            text = el.text.strip()
                            if len(text) > 50:  # Has substantial content
                                valid_elements.append(el)
                        
                        if valid_elements:
                            review_elements = valid_elements[:max_reviews]
                            print(f"✅ Found {len(review_elements)} review elements using selector: {selector}")
                            break
                except Exception as e:
                    print(f"⚠️  Error with selector {selector}: {e}")
                    continue
            
            # If no structured reviews found, try to extract any text content
            if not review_elements:
                print("🔍 No structured reviews found, looking for text content...")
                
                # Look for any substantial text blocks that might be reviews
                text_elements = self.driver.find_elements(By.XPATH, "//div[string-length(normalize-space(text())) > 100]")
                if text_elements:
                    review_elements = text_elements[:max_reviews]
                    print(f"📝 Found {len(review_elements)} text blocks that might be reviews")
            
            if not review_elements:
                # Last resort - save page source for debugging
                page_source_sample = self.driver.page_source[:1000]
                print(f"🔍 Page source sample: {page_source_sample}...")
                
                # Check if page indicates no reviews
                if "no reviews" in self.driver.page_source.lower() or "0 reviews" in self.driver.page_source.lower():
                    print("ℹ️  Page indicates no reviews available")
                else:
                    print("⚠️  No review elements found with any method")
                return reviews
            
            # Extract data from found elements
            for i, element in enumerate(review_elements[:max_reviews]):
                try:
                    review = self._parse_review_element(element, 'g2')
                    if review:
                        reviews.append(review)
                        title = review.get('title', 'No title')[:50]
                        desc = review.get('description', '')[:50] 
                        print(f"  📝 Review {i+1}: {title}... | {desc}...")
                        
                except Exception as e:
                    print(f"⚠️  Error parsing review {i+1}: {e}")
                    continue
            
        except Exception as e:
            print(f"❌ Error extracting reviews: {e}")
            
        print(f"✅ Successfully extracted {len(reviews)} reviews")
        return reviews
    
    def _parse_review_element(self, element, source: str) -> Optional[Dict[str, Any]]:
        """Parse individual review element."""
        review = {'source': source}
        
        try:
            # Get all text content from element first
            full_text = element.text.strip()
            if len(full_text) < 20:
                return None  # Not enough content to be a real review
            
            # Extract title - try multiple approaches
            title_selectors = [
                'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
                '.review-title', '.title', '[data-content*="title"]',
                'strong', 'b', '.header'
            ]
            
            title_found = False
            for selector in title_selectors:
                try:
                    title_elems = element.find_elements(By.CSS_SELECTOR, selector)
                    for title_elem in title_elems:
                        title_text = title_elem.text.strip()
                        if title_text and 10 <= len(title_text) <= 200:  # Reasonable title length
                            review['title'] = title_text
                            title_found = True
                            break
                    if title_found:
                        break
                except Exception:
                    continue
            
            # If no structured title found, use first line or sentence
            if not title_found:
                lines = full_text.split('\n')
                for line in lines:
                    line = line.strip()
                    if 10 <= len(line) <= 200 and not line.lower().startswith(('reviewed', 'posted', 'verified')):
                        review['title'] = line
                        break
            
            # Extract description/content - try multiple approaches
            content_selectors = [
                '.review-body', '.review-text', '.review-content', '.content',
                '[data-content*="body"]', 'p', '.description', '.comment'
            ]
            
            description_found = False
            for selector in content_selectors:
                try:
                    content_elems = element.find_elements(By.CSS_SELECTOR, selector)
                    for content_elem in content_elems:
                        content_text = content_elem.text.strip()
                        if content_text and len(content_text) > 50:  # Substantial content
                            review['description'] = content_text
                            description_found = True
                            break
                    if description_found:
                        break
                except Exception:
                    continue
            
            # If no structured content found, use the full text minus title
            if not description_found:
                if review.get('title'):
                    # Remove title from full text to get description
                    description = full_text.replace(review['title'], '', 1).strip()
                    if len(description) > 50:
                        review['description'] = description
                else:
                    # Use full text as description
                    if len(full_text) > 50:
                        review['description'] = full_text
                        # Extract first sentence as title
                        sentences = full_text.split('. ')
                        if sentences and len(sentences[0]) <= 200:
                            review['title'] = sentences[0] + ('.' if not sentences[0].endswith('.') else '')
            
            # Extract date
            date_selectors = ['time', '.date', '.review-date', '[datetime]', '.published', '.posted']
            for selector in date_selectors:
                try:
                    date_elems = element.find_elements(By.CSS_SELECTOR, selector)
                    for date_elem in date_elems:
                        date_text = date_elem.get_attribute('datetime') or date_elem.get_attribute('title') or date_elem.text
                        if date_text and date_text.strip():
                            # Clean up date text
                            import re
                            date_clean = re.sub(r'(reviewed|posted|published|on)\s*:?\s*', '', date_text.strip(), flags=re.IGNORECASE)
                            review['date'] = date_clean.strip()
                            break
                    if review.get('date'):
                        break
                except Exception:
                    continue
            
            # Extract rating
            rating_selectors = [
                '[class*="star"]', '[class*="rating"]', '[data-rating]', 
                '.stars', '.score', '[aria-label*="star"]', '[title*="star"]'
            ]
            
            for selector in rating_selectors:
                try:
                    rating_elems = element.find_elements(By.CSS_SELECTOR, selector)
                    for rating_elem in rating_elems:
                        # Try different attributes that might contain rating
                        rating_text = (rating_elem.get_attribute('aria-label') or 
                                     rating_elem.get_attribute('title') or 
                                     rating_elem.get_attribute('data-rating') or 
                                     rating_elem.text)
                        
                        if rating_text:
                            # Try to extract number from rating text
                            import re
                            rating_matches = re.findall(r'(\d+(?:\.\d+)?)', rating_text)
                            for match in rating_matches:
                                rating_val = float(match)
                                if 1 <= rating_val <= 5:  # Reasonable rating range
                                    review['rating'] = rating_val
                                    break
                        
                        if review.get('rating'):
                            break
                    if review.get('rating'):
                        break
                except Exception:
                    continue
            
            # Extract additional information
            reviewer_info = {}
            
            # Look for reviewer name
            name_selectors = ['.reviewer', '.author', '.user', '.name', '.by']
            for selector in name_selectors:
                try:
                    name_elem = element.find_element(By.CSS_SELECTOR, selector)
                    name_text = name_elem.text.strip()
                    if name_text and len(name_text) < 100:  # Reasonable name length
                        reviewer_info['reviewer_name'] = name_text
                        break
                except Exception:
                    continue
            
            # Add metadata
            review['additional_information'] = {
                'extraction_method': 'selenium',
                'timestamp': datetime.now().isoformat(),
                'page_url': self.driver.current_url,
                'full_text_length': len(full_text),
                **reviewer_info
            }
            
            # Only return if we have meaningful content
            has_title = review.get('title') and len(review['title'].strip()) > 5
            has_description = review.get('description') and len(review['description'].strip()) > 20
            
            if has_title or has_description:
                return review
                
        except Exception as e:
            print(f"⚠️  Error parsing review element: {e}")
            
        return None
    
    def _handle_captcha_challenge(self) -> bool:
        """
        Detect and handle CAPTCHA or anti-bot challenges.
        
        Returns:
            True if challenge was resolved, False otherwise
        """
        try:
            page_source = self.driver.page_source.lower()
            current_url = self.driver.current_url.lower()
            
            # Common CAPTCHA/challenge indicators
            challenge_indicators = [
                'captcha',
                'challenge',
                'verify you are human',
                'cloudflare',
                'are you a robot',
                'bot detection',
                'security check',
                'interstitial',
                'captcha-delivery',
                'hcaptcha',
                'recaptcha'
            ]
            
            # Check if we're facing a challenge
            is_challenge = any(indicator in page_source or indicator in current_url 
                             for indicator in challenge_indicators)
            
            if is_challenge:
                print("\n🤖 ANTI-BOT CHALLENGE DETECTED!")
                print("=" * 50)
                print(f"📍 Current URL: {self.driver.current_url}")
                print(f"📄 Page Title: {self.driver.title}")
                print("\n🔍 Challenge indicators found:")
                
                found_indicators = []
                for indicator in challenge_indicators:
                    if indicator in page_source or indicator in current_url:
                        found_indicators.append(indicator)
                
                for indicator in found_indicators[:3]:  # Show first 3
                    print(f"  - {indicator}")
                
                if not self.headless:
                    print("\n👤 MANUAL INTERVENTION REQUIRED")
                    print("=" * 50)
                    print("🌐 Browser window should be visible now.")
                    print("🧩 Please solve the CAPTCHA/challenge manually in the browser.")
                    print("⏰ You have up to 2 minutes to complete it.")
                    print("\n📝 Instructions:")
                    print("  1. Look at the browser window")
                    print("  2. Complete any CAPTCHA challenges")
                    print("  3. Wait for the page to redirect to the actual content")
                    print("  4. This script will automatically continue once resolved")
                    
                    # Wait for user to solve the challenge
                    max_wait_time = 120  # 2 minutes
                    wait_interval = 3    # Check every 3 seconds
                    waited_time = 0
                    
                    print(f"\n⏳ Waiting for challenge resolution (max {max_wait_time} seconds)...")
                    
                    while waited_time < max_wait_time:
                        time.sleep(wait_interval)
                        waited_time += wait_interval
                        
                        # Check if challenge is resolved
                        new_page_source = self.driver.page_source.lower()
                        new_url = self.driver.current_url.lower()
                        
                        # Check if we're still on a challenge page
                        still_challenge = any(indicator in new_page_source or indicator in new_url 
                                            for indicator in challenge_indicators)
                        
                        if not still_challenge:
                            print(f"\n✅ Challenge resolved after {waited_time} seconds!")
                            print(f"📍 New URL: {self.driver.current_url}")
                            print(f"📄 New Title: {self.driver.title}")
                            return True
                        
                        # Show progress
                        remaining = max_wait_time - waited_time
                        if waited_time % 15 == 0:  # Update every 15 seconds
                            print(f"⏳ Still waiting... {remaining} seconds remaining")
                    
                    print(f"\n⚠️  Timeout after {max_wait_time} seconds")
                    print("❓ Challenge may still be active. Continuing anyway...")
                    return False
                
                else:
                    print("\n⚠️  Running in headless mode - cannot solve CAPTCHA manually")
                    print("💡 Try running with --visible flag for manual CAPTCHA solving")
                    return False
            
            return True  # No challenge detected
            
        except Exception as e:
            print(f"❌ Error handling challenge: {e}")
            return False
    
    def scrape_reviews(self, company_name: str, max_reviews: int = 10) -> List[Dict[str, Any]]:
        """
        Main method to scrape reviews from multiple sources.
        
        Args:
            company_name: Company to scrape reviews for
            max_reviews: Maximum reviews per source
            
        Returns:
            List of all scraped reviews
        """
        all_reviews = []
        
        if not self.setup_driver():
            print("❌ Failed to set up browser driver")
            return []
        
        try:
            print(f"🚀 Starting real-time scraping for: {company_name}")
            print("=" * 50)
            
            # Scrape G2 reviews
            print("🔍 Scraping G2...")
            g2_reviews = self.scrape_g2_reviews(company_name, max_reviews)
            all_reviews.extend(g2_reviews)
            print(f"✅ Found {len(g2_reviews)} reviews from G2")
            
            # Add small delay between sources
            time.sleep(2)
            
            # Could add Capterra and TrustRadius here with similar methods
            
        except Exception as e:
            print(f"❌ Error during scraping: {e}")
            
        finally:
            if self.driver:
                self.driver.quit()
                print("🔄 Browser closed")
        
        return all_reviews
    
    def save_reviews(self, reviews: List[Dict[str, Any]], company_name: str):
        """Save reviews to JSON file."""
        if reviews:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{company_name.replace(' ', '_')}_selenium_reviews_{timestamp}.json"
            
            success = JSONUtils.save_reviews(reviews, filename)
            if success:
                print(f"💾 Saved {len(reviews)} reviews to {filename}")
            else:
                print("❌ Failed to save reviews")
        else:
            print("⚠️  No reviews to save")


def main():
    """Main function for command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Real-time SaaS Review Scraper using Selenium')
    parser.add_argument('--company', required=True, help='Company name to scrape')
    parser.add_argument('--max-reviews', type=int, default=10, help='Maximum reviews to collect')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--visible', action='store_true', help='Run browser in visible mode (for debugging)')
    
    args = parser.parse_args()
    
    # Set up logging
    setup_logging('INFO')
    
    # Create scraper
    scraper = SeleniumReviewScraper(headless=not args.visible)
    
    # Scrape reviews
    reviews = scraper.scrape_reviews(args.company, args.max_reviews)
    
    # Save results
    scraper.save_reviews(reviews, args.company)
    
    # Print summary
    print("\n" + "=" * 50)
    print("📊 SCRAPING SUMMARY")
    print("=" * 50)
    print(f"Company: {args.company}")
    print(f"Total Reviews Found: {len(reviews)}")
    print(f"Method: Selenium WebDriver")
    
    if reviews:
        print("\n📝 Sample Review:")
        sample = reviews[0]
        print(f"Title: {sample.get('title', 'N/A')}")
        print(f"Source: {sample.get('source', 'N/A')}")
        print(f"Description: {sample.get('description', 'N/A')[:100]}...")


if __name__ == "__main__":
    main()
