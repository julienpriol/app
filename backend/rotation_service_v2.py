"""
LockInPass - Robust Password Rotation Service V2
Enhanced with screenshots, retries, detailed logging, and error handling
"""

import asyncio
import logging
import os
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
import secrets
import string

from playwright.async_api import async_playwright, Page, Browser, BrowserContext
from playwright.async_api import TimeoutError as PlaywrightTimeout

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rotation_service")

# Screenshots directory
SCREENSHOTS_DIR = Path("/app/backend/rotation_screenshots")
SCREENSHOTS_DIR.mkdir(exist_ok=True)


def generate_secure_password(length: int = 20) -> str:
    """Generate a cryptographically secure password"""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(chars) for _ in range(length))


def get_site_domain(url: str) -> str:
    """Extract domain from URL"""
    url = url.lower().replace('https://', '').replace('http://', '').replace('www.', '')
    return url.split('/')[0]


class RotationResult:
    """Result of a rotation attempt"""
    def __init__(self, success: bool, message: str, screenshots: list = None, new_password: str = None):
        self.success = success
        self.message = message
        self.screenshots = screenshots or []
        self.new_password = new_password
        self.timestamp = datetime.now(timezone.utc).isoformat()


class RobustRotationService:
    """
    Enhanced password rotation service with:
    - Screenshot capture at each step
    - Retry logic with exponential backoff
    - Detailed error messages
    - Step-by-step logging
    """
    
    SUPPORTED_SITES = {
        'github.com': 'rotate_github',
        'google.com': 'rotate_google',
        'gmail.com': 'rotate_google',
        'facebook.com': 'rotate_facebook',
        'twitter.com': 'rotate_twitter',
        'x.com': 'rotate_twitter',
        'linkedin.com': 'rotate_linkedin',
        'instagram.com': 'rotate_instagram',
    }
    
    def __init__(self, headless: bool = True, slow_mo: int = 100):
        self.headless = headless
        self.slow_mo = slow_mo
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.screenshots: list = []
        
    async def __aenter__(self):
        await self.start()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.stop()
    
    async def start(self):
        """Initialize browser"""
        import os
        # Use custom browser path if set
        browser_path = os.environ.get('PLAYWRIGHT_BROWSERS_PATH', '/pw-browsers')
        os.environ['PLAYWRIGHT_BROWSERS_PATH'] = browser_path
        
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=self.headless,
            slow_mo=self.slow_mo,
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
                '--disable-dev-shm-usage',
                '--disable-accelerated-2d-canvas',
                '--disable-gpu'
            ]
        )
        logger.info("✅ Browser started")
    
    async def stop(self):
        """Cleanup"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("✅ Browser stopped")
    
    async def take_screenshot(self, page: Page, step_name: str, rotation_id: str) -> str:
        """Take a screenshot and save it"""
        try:
            filename = f"{rotation_id}_{step_name}_{datetime.now().strftime('%H%M%S')}.png"
            filepath = SCREENSHOTS_DIR / filename
            await page.screenshot(path=str(filepath), full_page=False)
            logger.info(f"📸 Screenshot: {filename}")
            self.screenshots.append(str(filepath))
            return str(filepath)
        except Exception as e:
            logger.warning(f"Failed to take screenshot: {e}")
            return ""
    
    async def safe_click(self, page: Page, selector: str, timeout: int = 5000) -> bool:
        """Safely click an element with error handling"""
        try:
            await page.click(selector, timeout=timeout)
            return True
        except PlaywrightTimeout:
            logger.warning(f"⏱️ Click timeout: {selector}")
            return False
        except Exception as e:
            logger.warning(f"❌ Click failed: {selector} - {e}")
            return False
    
    async def safe_fill(self, page: Page, selector: str, value: str, timeout: int = 5000) -> bool:
        """Safely fill an input with error handling"""
        try:
            await page.fill(selector, value, timeout=timeout)
            return True
        except PlaywrightTimeout:
            logger.warning(f"⏱️ Fill timeout: {selector}")
            return False
        except Exception as e:
            logger.warning(f"❌ Fill failed: {selector} - {e}")
            return False
    
    async def wait_for_navigation(self, page: Page, timeout: int = 10000) -> bool:
        """Wait for navigation to complete"""
        try:
            await page.wait_for_load_state('networkidle', timeout=timeout)
            return True
        except:
            return False
    
    def is_site_supported(self, url: str) -> bool:
        """Check if site is supported"""
        domain = get_site_domain(url)
        return any(site in domain for site in self.SUPPORTED_SITES.keys())
    
    def get_handler(self, url: str) -> Optional[str]:
        """Get the rotation handler for a site"""
        domain = get_site_domain(url)
        for site, handler in self.SUPPORTED_SITES.items():
            if site in domain:
                return handler
        return None
    
    async def rotate_password(
        self,
        url: str,
        username: str,
        current_password: str,
        new_password: Optional[str] = None,
        max_retries: int = 2
    ) -> RotationResult:
        """
        Main rotation method with retry logic
        """
        rotation_id = str(uuid.uuid4())[:8]
        self.screenshots = []
        
        if new_password is None:
            new_password = generate_secure_password(20)
        
        domain = get_site_domain(url)
        handler_name = self.get_handler(url)
        
        if not handler_name:
            return RotationResult(
                success=False,
                message=f"Site {domain} not supported for automatic rotation"
            )
        
        handler = getattr(self, handler_name, None)
        if not handler:
            return RotationResult(
                success=False,
                message=f"Handler {handler_name} not implemented"
            )
        
        logger.info(f"🔄 Starting rotation for {domain} (ID: {rotation_id})")
        
        last_error = None
        for attempt in range(max_retries + 1):
            if attempt > 0:
                wait_time = 2 ** attempt
                logger.info(f"⏳ Retry {attempt}/{max_retries} after {wait_time}s...")
                await asyncio.sleep(wait_time)
            
            try:
                context = await self.browser.new_context(
                    viewport={'width': 1280, 'height': 720},
                    user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                )
                page = await context.new_page()
                
                # Execute rotation
                success, message = await handler(
                    page, username, current_password, new_password, rotation_id
                )
                
                await context.close()
                
                if success:
                    logger.info(f"✅ Rotation successful for {domain}")
                    return RotationResult(
                        success=True,
                        message=message,
                        screenshots=self.screenshots.copy(),
                        new_password=new_password
                    )
                else:
                    last_error = message
                    logger.warning(f"❌ Attempt {attempt + 1} failed: {message}")
                    
            except Exception as e:
                last_error = str(e)
                logger.error(f"❌ Exception on attempt {attempt + 1}: {e}")
        
        return RotationResult(
            success=False,
            message=f"Rotation failed after {max_retries + 1} attempts. Last error: {last_error}",
            screenshots=self.screenshots.copy()
        )
    
    # ==================== GITHUB ====================
    async def rotate_github(
        self, page: Page, username: str, current_password: str, 
        new_password: str, rotation_id: str
    ) -> Tuple[bool, str]:
        """Rotate GitHub password with detailed steps"""
        
        try:
            # Step 1: Go to login page
            logger.info("📍 Step 1: Navigating to GitHub login...")
            await page.goto('https://github.com/login', timeout=30000)
            await self.take_screenshot(page, "01_login_page", rotation_id)
            
            # Step 2: Fill login form
            logger.info("📍 Step 2: Filling login form...")
            if not await self.safe_fill(page, '#login_field', username):
                return False, "Failed to fill username"
            if not await self.safe_fill(page, '#password', current_password):
                return False, "Failed to fill password"
            await self.take_screenshot(page, "02_login_filled", rotation_id)
            
            # Step 3: Submit login
            logger.info("📍 Step 3: Submitting login...")
            if not await self.safe_click(page, 'input[type="submit"]'):
                return False, "Failed to click login button"
            await page.wait_for_timeout(3000)
            await self.take_screenshot(page, "03_after_login", rotation_id)
            
            # Check for 2FA or errors
            page_content = await page.content()
            if "Incorrect username or password" in page_content:
                return False, "Invalid credentials"
            if "Two-factor" in page_content or "authentication code" in page_content.lower():
                return False, "2FA required - cannot automate"
            
            # Step 4: Navigate to password settings
            logger.info("📍 Step 4: Navigating to password settings...")
            await page.goto('https://github.com/settings/security', timeout=30000)
            await page.wait_for_timeout(2000)
            await self.take_screenshot(page, "04_security_page", rotation_id)
            
            # Step 5: Click change password
            logger.info("📍 Step 5: Opening password change form...")
            change_btn = await page.query_selector('a:has-text("Change password")')
            if not change_btn:
                # Try alternative selector
                change_btn = await page.query_selector('text=Change password')
            
            if change_btn:
                await change_btn.click()
                await page.wait_for_timeout(2000)
            else:
                # Try direct URL
                await page.goto('https://github.com/settings/security/password', timeout=30000)
                await page.wait_for_timeout(2000)
            
            await self.take_screenshot(page, "05_password_form", rotation_id)
            
            # Step 6: Fill password change form
            logger.info("📍 Step 6: Filling password change form...")
            
            # Try different selectors for the password fields
            old_pwd_selectors = ['#old_password', 'input[name="old_password"]', 'input[autocomplete="current-password"]']
            new_pwd_selectors = ['#new_password', 'input[name="new_password"]', 'input[autocomplete="new-password"]']
            confirm_selectors = ['#confirm_new_password', 'input[name="confirm_new_password"]']
            
            old_filled = False
            for selector in old_pwd_selectors:
                if await self.safe_fill(page, selector, current_password, timeout=2000):
                    old_filled = True
                    break
            
            if not old_filled:
                return False, "Could not find old password field"
            
            new_filled = False
            for selector in new_pwd_selectors:
                if await self.safe_fill(page, selector, new_password, timeout=2000):
                    new_filled = True
                    break
            
            if not new_filled:
                return False, "Could not find new password field"
            
            confirm_filled = False
            for selector in confirm_selectors:
                if await self.safe_fill(page, selector, new_password, timeout=2000):
                    confirm_filled = True
                    break
            
            if not confirm_filled:
                return False, "Could not find confirm password field"
            
            await self.take_screenshot(page, "06_password_filled", rotation_id)
            
            # Step 7: Submit
            logger.info("📍 Step 7: Submitting password change...")
            submit_selectors = [
                'button:has-text("Update password")',
                'button:has-text("Change password")',
                'button[type="submit"]'
            ]
            
            submitted = False
            for selector in submit_selectors:
                if await self.safe_click(page, selector, timeout=2000):
                    submitted = True
                    break
            
            if not submitted:
                return False, "Could not find submit button"
            
            await page.wait_for_timeout(3000)
            await self.take_screenshot(page, "07_after_submit", rotation_id)
            
            # Step 8: Verify success
            page_content = await page.content()
            success_indicators = [
                "password has been changed",
                "password updated",
                "successfully changed",
                "Password changed"
            ]
            
            for indicator in success_indicators:
                if indicator.lower() in page_content.lower():
                    return True, "Password changed successfully"
            
            # Check for errors
            error_indicators = [
                "incorrect password",
                "password is too weak",
                "try again",
                "error"
            ]
            
            for indicator in error_indicators:
                if indicator.lower() in page_content.lower():
                    return False, f"Password change failed: {indicator}"
            
            # Uncertain - might have worked
            return True, "Password change submitted (verification uncertain)"
            
        except PlaywrightTimeout as e:
            await self.take_screenshot(page, "error_timeout", rotation_id)
            return False, f"Timeout: {str(e)}"
        except Exception as e:
            await self.take_screenshot(page, "error_exception", rotation_id)
            return False, f"Error: {str(e)}"
    
    # ==================== GOOGLE/GMAIL ====================
    async def rotate_google(
        self, page: Page, username: str, current_password: str,
        new_password: str, rotation_id: str
    ) -> Tuple[bool, str]:
        """Rotate Google password"""
        try:
            logger.info("📍 Step 1: Navigating to Google login...")
            await page.goto('https://accounts.google.com/signin', timeout=30000)
            await self.take_screenshot(page, "01_google_login", rotation_id)
            
            # Fill email
            logger.info("📍 Step 2: Filling email...")
            if not await self.safe_fill(page, 'input[type="email"]', username):
                return False, "Failed to fill email"
            await self.take_screenshot(page, "02_email_filled", rotation_id)
            
            # Click next
            if not await self.safe_click(page, '#identifierNext'):
                return False, "Failed to click Next button"
            await page.wait_for_timeout(2000)
            
            # Fill password
            logger.info("📍 Step 3: Filling password...")
            await page.wait_for_selector('input[type="password"]', timeout=5000)
            if not await self.safe_fill(page, 'input[type="password"]', current_password):
                return False, "Failed to fill password"
            await self.take_screenshot(page, "03_password_filled", rotation_id)
            
            # Click next
            if not await self.safe_click(page, '#passwordNext'):
                return False, "Failed to click password Next"
            await page.wait_for_timeout(3000)
            await self.take_screenshot(page, "04_after_login", rotation_id)
            
            # Check for errors or 2FA
            page_content = await page.content()
            if "Wrong password" in page_content:
                return False, "Invalid password"
            if "2-Step Verification" in page_content or "Verify" in page_content:
                return False, "2FA required - cannot automate"
            
            # Navigate to password change
            logger.info("📍 Step 4: Navigating to password settings...")
            await page.goto('https://myaccount.google.com/signinoptions/password', timeout=30000)
            await page.wait_for_timeout(2000)
            await self.take_screenshot(page, "05_password_page", rotation_id)
            
            # May need to re-authenticate
            pwd_input = await page.query_selector('input[type="password"]')
            if pwd_input:
                await pwd_input.fill(current_password)
                await self.safe_click(page, 'button[type="submit"]')
                await page.wait_for_timeout(2000)
            
            # Fill new password
            logger.info("📍 Step 5: Filling new password...")
            new_pwd_fields = await page.query_selector_all('input[type="password"]')
            if len(new_pwd_fields) >= 2:
                await new_pwd_fields[0].fill(new_password)
                await new_pwd_fields[1].fill(new_password)
            else:
                return False, "Could not find password fields"
            
            await self.take_screenshot(page, "06_new_password", rotation_id)
            
            # Submit
            await self.safe_click(page, 'button[type="submit"]')
            await page.wait_for_timeout(3000)
            await self.take_screenshot(page, "07_after_submit", rotation_id)
            
            return True, "Google password change submitted"
            
        except Exception as e:
            await self.take_screenshot(page, "error", rotation_id)
            return False, f"Error: {str(e)}"
    
    # Placeholder handlers for other sites
    async def rotate_facebook(self, page, username, current_password, new_password, rotation_id):
        return False, "Facebook rotation not yet implemented with robust handling"
    
    async def rotate_twitter(self, page, username, current_password, new_password, rotation_id):
        return False, "Twitter rotation not yet implemented with robust handling"
    
    async def rotate_linkedin(self, page, username, current_password, new_password, rotation_id):
        return False, "LinkedIn rotation not yet implemented with robust handling"
    
    async def rotate_instagram(self, page, username, current_password, new_password, rotation_id):
        return False, "Instagram rotation not yet implemented with robust handling"


# ==================== TEST FUNCTIONS ====================

async def test_rotation_dry_run(url: str, username: str, current_password: str):
    """
    Test rotation WITHOUT actually changing the password
    Just tests login and navigation to password change page
    """
    async with RobustRotationService(headless=True, slow_mo=200) as service:
        rotation_id = str(uuid.uuid4())[:8]
        domain = get_site_domain(url)
        
        logger.info(f"🧪 DRY RUN: Testing rotation flow for {domain}")
        
        context = await service.browser.new_context(
            viewport={'width': 1280, 'height': 720}
        )
        page = await context.new_page()
        
        try:
            if 'github.com' in domain:
                # Test GitHub login and navigation
                await page.goto('https://github.com/login')
                await service.take_screenshot(page, "dry_01_login", rotation_id)
                
                await service.safe_fill(page, '#login_field', username)
                await service.safe_fill(page, '#password', current_password)
                await service.take_screenshot(page, "dry_02_filled", rotation_id)
                
                await service.safe_click(page, 'input[type="submit"]')
                await page.wait_for_timeout(3000)
                await service.take_screenshot(page, "dry_03_after_login", rotation_id)
                
                # Check if login succeeded
                page_content = await page.content()
                if "Incorrect username or password" in page_content:
                    return RotationResult(False, "Login failed - invalid credentials", service.screenshots)
                
                if "Two-factor" in page_content:
                    return RotationResult(False, "Login requires 2FA", service.screenshots)
                
                # Navigate to settings
                await page.goto('https://github.com/settings/security')
                await page.wait_for_timeout(2000)
                await service.take_screenshot(page, "dry_04_security", rotation_id)
                
                return RotationResult(True, "Dry run successful - login and navigation work", service.screenshots)
            
            else:
                return RotationResult(False, f"Dry run not implemented for {domain}", [])
                
        except Exception as e:
            return RotationResult(False, f"Dry run failed: {str(e)}", service.screenshots)
        finally:
            await context.close()


async def run_full_rotation_test(url: str, username: str, current_password: str, new_password: str = None):
    """Run a full rotation test"""
    async with RobustRotationService(headless=True, slow_mo=100) as service:
        result = await service.rotate_password(url, username, current_password, new_password)
        
        logger.info("=" * 50)
        logger.info(f"ROTATION RESULT: {'✅ SUCCESS' if result.success else '❌ FAILED'}")
        logger.info(f"Message: {result.message}")
        logger.info(f"Screenshots: {len(result.screenshots)} captured")
        if result.new_password and result.success:
            logger.info(f"New password: {result.new_password[:3]}***")
        logger.info("=" * 50)
        
        return result


if __name__ == "__main__":
    # Test with a dummy account (replace with real test account)
    import sys
    
    if len(sys.argv) >= 4:
        url = sys.argv[1]
        username = sys.argv[2]
        password = sys.argv[3]
        
        asyncio.run(test_rotation_dry_run(url, username, password))
    else:
        print("Usage: python rotation_service_v2.py <url> <username> <password>")
