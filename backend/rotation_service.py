"""
LockInPass - Automatic Password Rotation Service
This module handles automatic password changes on websites using Playwright
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout
import secrets
import string
from motor.motor_asyncio import AsyncIOMotorClient
import os
from cryptography.fernet import Fernet
import base64
import hashlib

logger = logging.getLogger(__name__)

# Site-specific rotation handlers
SUPPORTED_SITES = {
    'google.com': 'rotate_google',
    'gmail.com': 'rotate_google',
    'facebook.com': 'rotate_facebook',
    'twitter.com': 'rotate_twitter',
    'x.com': 'rotate_twitter',
    'instagram.com': 'rotate_instagram',
    'linkedin.com': 'rotate_linkedin',
    'github.com': 'rotate_github',
    'amazon.com': 'rotate_amazon',
    'netflix.com': 'rotate_netflix',
    'spotify.com': 'rotate_spotify',
    'dropbox.com': 'rotate_dropbox',
}

def generate_secure_password(length=20):
    """Generate a cryptographically secure password"""
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(chars) for _ in range(length))

def get_site_domain(url):
    """Extract domain from URL"""
    url = url.lower().replace('https://', '').replace('http://', '').replace('www.', '')
    return url.split('/')[0]

class PasswordRotationService:
    def __init__(self, mongo_url, db_name):
        self.client = AsyncIOMotorClient(mongo_url)
        self.db = self.client[db_name]
        self.browser = None
        self.playwright = None
    
    async def start(self):
        """Initialize Playwright browser"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            headless=True,
            args=['--no-sandbox', '--disable-setuid-sandbox']
        )
        logger.info("Password Rotation Service started")
    
    async def stop(self):
        """Cleanup resources"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Password Rotation Service stopped")
    
    async def check_and_rotate_passwords(self):
        """Check for passwords that need rotation and rotate them"""
        now = datetime.now(timezone.utc)
        
        # Find passwords due for rotation
        passwords_to_rotate = await self.db.passwords.find({
            "auto_rotate": True,
            "next_rotation": {"$lte": now.isoformat()},
            "rotation_status": {"$in": ["pending", "failed"]}
        }, {"_id": 0}).to_list(100)
        
        logger.info(f"Found {len(passwords_to_rotate)} passwords to rotate")
        
        for password_entry in passwords_to_rotate:
            await self.rotate_password(password_entry)
    
    async def rotate_password(self, password_entry):
        """Rotate a single password"""
        password_id = password_entry["id"]
        user_id = password_entry["user_id"]
        url = password_entry.get("url", "")
        username = password_entry["username"]
        
        domain = get_site_domain(url)
        handler_name = None
        
        # Find matching handler
        for site_domain, handler in SUPPORTED_SITES.items():
            if site_domain in domain:
                handler_name = handler
                break
        
        if not handler_name:
            # Site not supported - mark as manual required
            await self._log_rotation(
                password_id, user_id, "manual_required", "auto_web",
                f"Site {domain} not supported for automatic rotation. Please change manually."
            )
            await self.db.passwords.update_one(
                {"id": password_id},
                {"$set": {"rotation_status": "manual_required", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
            return
        
        # Get user's current encrypted password to decrypt
        user = await self.db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            logger.error(f"User {user_id} not found")
            return
        
        try:
            # Generate new password
            new_password = generate_secure_password(20)
            
            # Get the rotation handler
            handler = getattr(self, handler_name, None)
            if not handler:
                raise Exception(f"Handler {handler_name} not implemented")
            
            # Execute rotation
            # Note: We need the decrypted current password to login
            # In production, this would require a secure way to decrypt
            # For now, we'll mark as manual_required since client-side encryption
            # means we can't decrypt server-side
            
            await self._log_rotation(
                password_id, user_id, "manual_required", "auto_web",
                f"Rotation scheduled for {domain}. Due to client-side encryption, please update manually or use browser extension."
            )
            
            # Update status
            rotation_days = password_entry.get("rotation_days", 30)
            next_rotation = (datetime.now(timezone.utc) + timedelta(days=rotation_days)).isoformat()
            
            await self.db.passwords.update_one(
                {"id": password_id},
                {"$set": {
                    "rotation_status": "manual_required",
                    "next_rotation": next_rotation,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
            
            # Send notification to user
            await self._notify_user(user_id, password_entry, "manual_required")
            
        except Exception as e:
            logger.error(f"Rotation failed for {password_id}: {str(e)}")
            await self._log_rotation(
                password_id, user_id, "failed", "auto_web",
                f"Rotation failed: {str(e)}"
            )
            await self.db.passwords.update_one(
                {"id": password_id},
                {"$set": {"rotation_status": "failed", "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
    
    async def rotate_google(self, page, username, current_password, new_password):
        """Rotate Google/Gmail password"""
        try:
            # Navigate to Google password change page
            await page.goto('https://myaccount.google.com/signinoptions/password')
            await page.wait_for_timeout(2000)
            
            # Login if needed
            email_input = await page.query_selector('input[type="email"]')
            if email_input:
                await email_input.fill(username)
                await page.click('button:has-text("Next")')
                await page.wait_for_timeout(2000)
                
                password_input = await page.query_selector('input[type="password"]')
                if password_input:
                    await password_input.fill(current_password)
                    await page.click('button:has-text("Next")')
                    await page.wait_for_timeout(3000)
            
            # Change password
            await page.fill('input[name="password"]', current_password)
            await page.fill('input[name="newpassword"]', new_password)
            await page.fill('input[name="confirmpassword"]', new_password)
            await page.click('button:has-text("Change Password")')
            await page.wait_for_timeout(3000)
            
            return True
        except Exception as e:
            logger.error(f"Google rotation error: {e}")
            return False
    
    async def rotate_facebook(self, page, username, current_password, new_password):
        """Rotate Facebook password"""
        try:
            await page.goto('https://www.facebook.com/settings?tab=security')
            await page.wait_for_timeout(2000)
            
            # Login if needed
            email_input = await page.query_selector('#email')
            if email_input:
                await email_input.fill(username)
                await page.fill('#pass', current_password)
                await page.click('button[name="login"]')
                await page.wait_for_timeout(3000)
            
            # Navigate to password change
            await page.click('text=Change password')
            await page.wait_for_timeout(1000)
            
            await page.fill('input[name="password_old"]', current_password)
            await page.fill('input[name="password_new"]', new_password)
            await page.fill('input[name="password_confirm"]', new_password)
            await page.click('button:has-text("Save Changes")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"Facebook rotation error: {e}")
            return False
    
    async def rotate_twitter(self, page, username, current_password, new_password):
        """Rotate Twitter/X password"""
        try:
            await page.goto('https://twitter.com/settings/password')
            await page.wait_for_timeout(2000)
            
            # Fill password change form
            inputs = await page.query_selector_all('input[type="password"]')
            if len(inputs) >= 3:
                await inputs[0].fill(current_password)
                await inputs[1].fill(new_password)
                await inputs[2].fill(new_password)
                await page.click('button:has-text("Save")')
                await page.wait_for_timeout(2000)
                return True
            return False
        except Exception as e:
            logger.error(f"Twitter rotation error: {e}")
            return False
    
    async def rotate_github(self, page, username, current_password, new_password):
        """Rotate GitHub password"""
        try:
            await page.goto('https://github.com/settings/security')
            await page.wait_for_timeout(2000)
            
            await page.click('text=Change password')
            await page.wait_for_timeout(1000)
            
            await page.fill('#old_password', current_password)
            await page.fill('#new_password', new_password)
            await page.fill('#confirm_new_password', new_password)
            await page.click('button:has-text("Update password")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"GitHub rotation error: {e}")
            return False
    
    async def rotate_linkedin(self, page, username, current_password, new_password):
        """Rotate LinkedIn password"""
        try:
            await page.goto('https://www.linkedin.com/psettings/change-password')
            await page.wait_for_timeout(2000)
            
            await page.fill('#currentPassword', current_password)
            await page.fill('#newPassword', new_password)
            await page.fill('#confirmPassword', new_password)
            await page.click('button:has-text("Save")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"LinkedIn rotation error: {e}")
            return False
    
    async def rotate_instagram(self, page, username, current_password, new_password):
        """Rotate Instagram password"""
        try:
            await page.goto('https://www.instagram.com/accounts/password/change/')
            await page.wait_for_timeout(2000)
            
            await page.fill('input[name="old_password"]', current_password)
            await page.fill('input[name="new_password1"]', new_password)
            await page.fill('input[name="new_password2"]', new_password)
            await page.click('button:has-text("Change Password")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"Instagram rotation error: {e}")
            return False
    
    async def rotate_amazon(self, page, username, current_password, new_password):
        """Rotate Amazon password"""
        try:
            await page.goto('https://www.amazon.com/gp/css/account/info/view.html')
            await page.wait_for_timeout(2000)
            
            await page.click('text=Login & security')
            await page.wait_for_timeout(1000)
            await page.click('text=Edit >> nth=1')  # Password edit
            
            await page.fill('input[name="password"]', current_password)
            await page.fill('input[name="passwordNew"]', new_password)
            await page.fill('input[name="passwordNewCheck"]', new_password)
            await page.click('button:has-text("Save changes")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"Amazon rotation error: {e}")
            return False

    async def rotate_netflix(self, page, username, current_password, new_password):
        """Rotate Netflix password"""
        try:
            await page.goto('https://www.netflix.com/password')
            await page.wait_for_timeout(2000)
            
            await page.fill('input[name="currentPassword"]', current_password)
            await page.fill('input[name="newPassword"]', new_password)
            await page.fill('input[name="confirmNewPassword"]', new_password)
            await page.click('button:has-text("Save")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"Netflix rotation error: {e}")
            return False
    
    async def rotate_spotify(self, page, username, current_password, new_password):
        """Rotate Spotify password"""
        try:
            await page.goto('https://www.spotify.com/account/change-password/')
            await page.wait_for_timeout(2000)
            
            await page.fill('#current_password', current_password)
            await page.fill('#new_password', new_password)
            await page.fill('#new_password_confirm', new_password)
            await page.click('button[type="submit"]')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"Spotify rotation error: {e}")
            return False
    
    async def rotate_dropbox(self, page, username, current_password, new_password):
        """Rotate Dropbox password"""
        try:
            await page.goto('https://www.dropbox.com/account/security')
            await page.wait_for_timeout(2000)
            
            await page.click('text=Change password')
            await page.fill('input[name="old_password"]', current_password)
            await page.fill('input[name="new_password"]', new_password)
            await page.fill('input[name="new_password2"]', new_password)
            await page.click('button:has-text("Submit")')
            await page.wait_for_timeout(2000)
            
            return True
        except Exception as e:
            logger.error(f"Dropbox rotation error: {e}")
            return False
    
    async def _log_rotation(self, password_id, user_id, status, method, message):
        """Create a rotation log entry"""
        import uuid
        log = {
            "id": str(uuid.uuid4()),
            "password_id": password_id,
            "user_id": user_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": status,
            "method": method,
            "message": message,
            "old_password_hint": "***",
            "new_password_hint": "***"
        }
        await self.db.rotation_logs.insert_one(log)
        logger.info(f"Rotation log: {password_id} - {status} - {message}")
    
    async def _notify_user(self, user_id, password_entry, status):
        """Send notification to user about rotation"""
        user = await self.db.users.find_one({"id": user_id}, {"_id": 0})
        if not user:
            return
        
        settings = user.get("notification_settings", {})
        
        should_notify = False
        if status == "success" and settings.get("email_on_rotation_success", True):
            should_notify = True
        elif status == "failed" and settings.get("email_on_rotation_failure", True):
            should_notify = True
        elif status == "manual_required" and settings.get("email_on_manual_required", True):
            should_notify = True
        
        if should_notify:
            # Queue email notification
            notification = {
                "user_id": user_id,
                "email": user["email"],
                "type": f"rotation_{status}",
                "password_title": password_entry.get("title", "Unknown"),
                "password_url": password_entry.get("url", ""),
                "created_at": datetime.now(timezone.utc).isoformat(),
                "sent": False
            }
            await self.db.notifications.insert_one(notification)
            logger.info(f"Notification queued for {user['email']}")


# Scheduler job function
async def run_rotation_check():
    """Run by scheduler to check and rotate passwords"""
    mongo_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
    db_name = os.environ.get('DB_NAME', 'test_database')
    
    service = PasswordRotationService(mongo_url, db_name)
    try:
        await service.start()
        await service.check_and_rotate_passwords()
    finally:
        await service.stop()


if __name__ == "__main__":
    # Test run
    asyncio.run(run_rotation_check())
