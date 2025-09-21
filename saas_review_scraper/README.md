# 🤖 Selenium Review Scraper

A real-time SaaS review scraper using Selenium WebDriver to extract product reviews from G2. This script controls a real Chrome browser to bypass anti-bot protections and includes intelligent CAPTCHA detection with manual resolution support.

## 🎯 What This Script Does

**selenium_scraper.py** is a single-file solution that:
- 🌐 Opens a real Chrome browser (visible or headless)
- 🔍 Searches G2 for your target company  
- 🧩 Detects and helps you solve CAPTCHAs manually
- 📝 Extracts reviews with titles, descriptions, ratings, and dates
- 💾 Saves results to timestamped JSON files

## ⚡ Quick Start

### 1. Install Dependencies
```powershell
pip install selenium webdriver-manager
```

### 2. Run the Scraper
```bash
python selenium_scraper.py --company "Slack" --max-reviews 5 --visible
```

That's it! Chrome will open, navigate to G2, and start scraping Slack reviews.

## 🎮 Usage Options

### Basic Commands
```bash
# Scrape with visible browser (recommended for first time)
python selenium_scraper.py --company "Slack" --max-reviews 5 --visible

# Scrape in background (headless mode)  
python selenium_scraper.py --company "Slack" --max-reviews 10 --headless

# Get help
python selenium_scraper.py --help
```

### Command Options

| Flag | Description | When to Use |
|------|-------------|-------------|
| `--company "Name"` | Company to scrape (required) | Any SaaS company on G2 |
| `--max-reviews 5` | Number of reviews to get | Start with 5-10 for testing |
| `--visible` | Show browser window | For debugging and CAPTCHAs |
| `--headless` | Hide browser window | Faster, but can't solve CAPTCHAs |

### Example Companies
```bash
python selenium_scraper.py --company "Microsoft Teams" --max-reviews 8 --visible
python selenium_scraper.py --company "Zoom" --max-reviews 10 --visible  
python selenium_scraper.py --company "Salesforce" --max-reviews 12 --visible
python selenium_scraper.py --company "Notion" --max-reviews 6 --visible
python selenium_scraper.py --company "Asana" --max-reviews 7 --visible
```

## 🧩 Handling CAPTCHAs

### When CAPTCHAs Appear
G2 often shows CAPTCHA challenges to prevent scraping. This script handles them intelligently:

**What you'll see:**
```
🤖 ANTI-BOT CHALLENGE DETECTED!
==================================================
📍 Current URL: https://www.g2.com/products/slack/reviews
📄 Page Title: Security Check

👤 MANUAL INTERVENTION REQUIRED
==================================================
🌐 Browser window should be visible now.
🧩 Please solve the CAPTCHA/challenge manually in the browser.
⏰ You have up to 2 minutes to complete it.

📝 Instructions:
  1. Look at the browser window
  2. Complete any CAPTCHA challenges  
  3. Wait for the page to redirect to the actual content
  4. This script will automatically continue once resolved

⏳ Waiting for challenge resolution (max 120 seconds)...
```

**What to do:**
1. 👀 **Look at the Chrome window** that opened
2. ✅ **Complete the CAPTCHA** (click images, check boxes, etc.)
3. ⏳ **Wait** for the page to redirect to reviews
4. 🎉 **Script continues automatically** once resolved

### CAPTCHA Tips
- **Always use `--visible` mode** when CAPTCHAs are likely
- **Solve quickly** - you have 2 minutes before timeout
- **Don't close the browser** until scraping finishes
- **Try again** if you timeout - sometimes works on retry

## 📊 Output Format

### JSON File Structure
Reviews are saved as JSON files with this format:

```json
[
  {
    "source": "g2",
    "title": "Great collaboration tool for teams",
    "description": "Slack has transformed how our team communicates. The integration with other tools is seamless...",
    "rating": 4.5,
    "date": "December 2024", 
    "additional_information": {
      "extraction_method": "selenium",
      "timestamp": "2024-12-21T07:15:00",
      "page_url": "https://www.g2.com/products/slack/reviews",
      "reviewer_name": "John D."
    }
  }
]
```

### Output Files
Files are automatically named with timestamps:
```
Slack_selenium_reviews_20241221_071523.json
Microsoft_Teams_selenium_reviews_20241221_072105.json  
Zoom_selenium_reviews_20241221_072847.json
```

## 🔧 How It Works

### 1. Browser Setup
- Downloads ChromeDriver automatically (no manual setup!)
- Configures Chrome with anti-detection settings
- Sets realistic user-agent and window size

### 2. Smart Navigation  
- Tries direct G2 review URLs first
- Falls back to search if direct URLs fail
- Handles multiple URL patterns for different companies

### 3. CAPTCHA Detection
- Monitors page content for challenge indicators
- Detects Cloudflare, hCaptcha, reCAPTCHA, and others
- Pauses execution for manual resolution

### 4. Review Extraction
- Uses multiple CSS selectors for robust extraction
- Extracts titles, descriptions, ratings, dates, reviewer names
- Falls back to text-based extraction if structured data fails

### 5. Data Export
- Cleans and structures extracted data
- Saves to timestamped JSON files
- Includes metadata about extraction process

## ⚠️ Troubleshooting

### "No reviews found"
**Possible causes:**
- CAPTCHA blocking access → Use `--visible` mode
- Company name not found → Check spelling, try variations
- Site structure changed → Script may need updates

**Solutions:**
```bash
# Debug with visible browser
python selenium_scraper.py --company "Slack" --max-reviews 3 --visible

# Try different company names
python selenium_scraper.py --company "Slack Technologies" --max-reviews 3 --visible
```

### "Chrome driver error"
**Solutions:**
1. Install Chrome browser: https://www.google.com/chrome/
2. Update webdriver-manager: `pip install --upgrade webdriver-manager`
3. Restart PowerShell/terminal

### "CAPTCHA timeout"
**Solutions:**
- Solve CAPTCHAs faster (practice helps!)
- Try running again (sometimes works)
- Use different company names that may have less protection

### "Import errors"
```bash
# Install missing dependencies
pip install selenium webdriver-manager
```

## 🛡️ Ethical Usage

### Responsible Scraping
- ✅ **Respect rate limits** - don't run continuously
- ✅ **Use reasonable delays** between multiple scraping sessions  
- ✅ **Start small** - test with max-reviews of 5-10
- ✅ **Educational purposes** are generally more acceptable

### Legal Considerations  
- 📚 **Read G2's terms of service** before large-scale use
- 🏢 **Consider G2's official API** for commercial applications
- 📝 **Use scraped data responsibly** and respect privacy
- ⚖️ **Educational/research use** is typically more defensible

## 💡 Pro Tips

### For Best Results
1. **Start with visible mode** to see what's happening
2. **Use smaller max-reviews** (5-10) for initial testing
3. **Try popular companies** first (Slack, Zoom, etc.)
4. **Monitor console output** for debugging info
5. **Be patient with CAPTCHAs** - they're solvable!

### Performance Optimization
- Use `--headless` mode once you confirm a company works
- Add delays between multiple runs to avoid rate limiting
- Try different times of day if getting blocked frequently

### Company Name Tips
If a company isn't found, try variations:
- "Slack" vs "Slack Technologies"  
- "Microsoft Teams" vs "Teams"
- "Google Workspace" vs "G Suite"

## 📈 Example Session

Here's what a successful run looks like:

```powershell
PS C:\Users\Victus\Downloads\saas_review_scraper> python selenium_scraper.py --company "Slack" --max-reviews 5 --visible

🔧 Setting up Chrome WebDriver...
  - Running in visible mode
✅ Chrome WebDriver setup successful!

🚀 Starting real-time scraping for: Slack
==================================================

🔍 Scraping G2...
🔗 Trying direct URL: https://www.g2.com/products/slack/reviews
✅ Found direct reviews page!
📍 Current URL: https://www.g2.com/products/slack/reviews
📄 Page title: Slack Reviews 2024 | G2

✅ Found 5 review elements using selector: [data-review-id]
  📝 Review 1: Excellent communication platform... | Slack has completely changed how we work...
  📝 Review 2: Great for team collaboration... | Love the integrations and ease of use...  
  📝 Review 3: Good but can be overwhelming... | Powerful features but lots of notifications...
  📝 Review 4: Essential for remote work... | Perfect for distributed teams...
  📝 Review 5: Reliable messaging solution... | Stable platform with good search...

✅ Successfully extracted 5 reviews
✅ Found 5 reviews from G2
🔄 Browser closed

💾 Saved 5 reviews to Slack_selenium_reviews_20241221_071523.json

==================================================
📊 SCRAPING SUMMARY  
==================================================
Company: Slack
Total Reviews Found: 5
Method: Selenium WebDriver

📝 Sample Review:
Title: Excellent communication platform
Source: g2
Description: Slack has completely changed how we work as a remote team. The threading feature keeps conversations organized...
```

## 🚀 Ready to Start?

Run this command to scrape your first reviews:

```bash
python selenium_scraper.py --company "Slack" --max-reviews 3 --visible
```

The script will:
1. ✅ Open Chrome browser
2. ✅ Navigate to G2 reviews  
3. ✅ Handle any CAPTCHAs with your help
4. ✅ Extract 3 reviews
5. ✅ Save to JSON file
6. ✅ Show summary

Happy scraping! 🎉
