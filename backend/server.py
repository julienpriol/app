from fastapi import FastAPI, APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
from jose import jwt, JWTError
import secrets
import pyotp
import qrcode
import io
import base64
from cryptography.fernet import Fernet
import hashlib
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from contextlib import asynccontextmanager

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# ============ SECURITY CHECK ============
# In production, refuse to start if critical secrets are missing
is_production = os.environ.get('ENVIRONMENT', '').lower() == 'production'
jwt_secret = os.environ.get('JWT_SECRET')
encryption_key = os.environ.get('ENCRYPTION_KEY')

if is_production:
    if not jwt_secret or not encryption_key:
        logging.critical(
            "PRODUCTION MODE: Missing critical secrets (JWT_SECRET or ENCRYPTION_KEY). "
            "Set ENVIRONMENT=production in .env only after configuring secrets. Exiting."
        )
        raise SystemExit(1)
    logging.info("✓ Production mode: All secrets validated")
else:
    if not jwt_secret:
        jwt_secret = secrets.token_hex(32)
        logging.warning(f"⚠ DEV MODE: Generated JWT_SECRET. Add to .env to persist: JWT_SECRET={jwt_secret}")
    if not encryption_key:
        encryption_key = Fernet.generate_key().decode()
        logging.warning(f"⚠ DEV MODE: Generated ENCRYPTION_KEY. Add to .env to persist: ENCRYPTION_KEY={encryption_key}")

# ============ DATABASE CONNECTION ============
# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# ============ JWT CONFIGURATION ============
SECRET_KEY = jwt_secret
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

# ============ ENCRYPTION KEY ============
ENCRYPTION_KEY = encryption_key

fernet = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security
security = HTTPBearer(auto_error=False)

# Scheduler for automatic rotation
scheduler = AsyncIOScheduler()

# Supported sites for auto-rotation
SUPPORTED_SITES = [
    'google.com', 'gmail.com', 'facebook.com', 'twitter.com', 'x.com',
    'instagram.com', 'linkedin.com', 'github.com', 'amazon.com',
    'netflix.com', 'spotify.com', 'dropbox.com', 'microsoft.com',
    'outlook.com', 'yahoo.com', 'apple.com', 'icloud.com'
]

def encrypt_password(plain_password: str) -> str:
    """Encrypt password server-side"""
    return fernet.encrypt(plain_password.encode()).decode()

def decrypt_password(encrypted_password: str) -> str:
    """Decrypt password server-side"""
    try:
        return fernet.decrypt(encrypted_password.encode()).decode()
    except Exception:
        return "[Decryption failed]"

def get_site_domain(url: str) -> str:
    """Extract domain from URL"""
    url = url.lower().replace('https://', '').replace('http://', '').replace('www.', '')
    return url.split('/')[0]

def is_site_supported(url: str) -> bool:
    """Check if site supports auto-rotation"""
    domain = get_site_domain(url)
    return any(site in domain for site in SUPPORTED_SITES)

def generate_secure_password(length: int = 20) -> str:
    """Generate a secure password"""
    import string
    chars = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(chars) for _ in range(length))

# ============== MODELS ==============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    name: str
    created_at: str
    has_2fa: bool = False

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
    requires_2fa: bool = False

class Setup2FAResponse(BaseModel):
    secret: str
    qr_code: str
    backup_codes: List[str]

class Verify2FARequest(BaseModel):
    totp_code: str

class FolderCreate(BaseModel):
    name: str
    rotation_days: int = 30
    icon: str = "folder"

class FolderResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    name: str
    rotation_days: int
    icon: str
    created_at: str

class FolderUpdate(BaseModel):
    name: Optional[str] = None
    rotation_days: Optional[int] = None
    icon: Optional[str] = None

# Password with plain password (encrypted server-side)
class PasswordEntryCreate(BaseModel):
    title: str
    url: str
    username: str
    password: str  # Plain password - will be encrypted server-side
    folder_id: Optional[str] = None
    rotation_days: Optional[int] = None
    notes: Optional[str] = None
    auto_rotate: bool = True

class PasswordEntryResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    url: str
    username: str
    password: str  # Decrypted for response
    folder_id: Optional[str]
    rotation_days: int
    auto_rotate: bool
    auto_rotate_supported: bool
    notes: Optional[str]
    last_rotated: Optional[str]
    next_rotation: Optional[str]
    rotation_status: str
    created_at: str
    updated_at: str

class PasswordEntryUpdate(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    folder_id: Optional[str] = None
    rotation_days: Optional[int] = None
    notes: Optional[str] = None
    auto_rotate: Optional[bool] = None

class RotationLogResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    password_id: str
    user_id: str
    timestamp: str
    status: str
    method: str
    message: str
    old_password_hint: str
    new_password_hint: str

class NotificationSettings(BaseModel):
    email_on_rotation_success: bool = True
    email_on_rotation_failure: bool = True
    email_on_manual_required: bool = True

class DashboardStats(BaseModel):
    total_passwords: int
    total_folders: int
    passwords_rotated_this_month: int
    pending_rotations: int
    failed_rotations: int
    security_score: int
    next_rotation_date: Optional[str]
    supported_sites_count: int

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# ============== HELPERS ==============

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        twofa_verified = payload.get("2fa_verified", False)
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        if user.get("totp_secret") and not twofa_verified:
            raise HTTPException(status_code=403, detail="2FA verification required")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def generate_backup_codes(count: int = 10) -> List[str]:
    return [secrets.token_hex(4).upper() for _ in range(count)]

# ============== ROTATION SERVICE ==============

async def perform_rotation(password_entry: dict):
    """Perform automatic password rotation using Playwright"""
    from playwright.async_api import async_playwright
    
    password_id = password_entry["id"]
    user_id = password_entry["user_id"]
    url = password_entry.get("url", "")
    username = password_entry["username"]
    current_password = decrypt_password(password_entry["encrypted_password"])
    
    domain = get_site_domain(url)
    
    if not is_site_supported(url):
        await log_rotation(password_id, user_id, "manual_required", "auto_web",
                          f"Site {domain} not supported for auto-rotation")
        await db.passwords.update_one({"id": password_id}, {"$set": {"rotation_status": "manual_required"}})
        return False
    
    new_password = generate_secure_password(20)
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=['--no-sandbox'])
            context = await browser.new_context()
            page = await context.new_page()
            
            success = False
            
            # Site-specific rotation logic
            if 'google.com' in domain or 'gmail.com' in domain:
                success = await rotate_google(page, username, current_password, new_password)
            elif 'facebook.com' in domain:
                success = await rotate_facebook(page, username, current_password, new_password)
            elif 'github.com' in domain:
                success = await rotate_github(page, username, current_password, new_password)
            elif 'twitter.com' in domain or 'x.com' in domain:
                success = await rotate_twitter(page, username, current_password, new_password)
            elif 'linkedin.com' in domain:
                success = await rotate_linkedin(page, username, current_password, new_password)
            elif 'instagram.com' in domain:
                success = await rotate_instagram(page, username, current_password, new_password)
            else:
                # Generic attempt
                success = await rotate_generic(page, url, username, current_password, new_password)
            
            await browser.close()
            
            if success:
                # Update password in database
                encrypted_new = encrypt_password(new_password)
                rotation_days = password_entry.get("rotation_days", 30)
                next_rotation = (datetime.now(timezone.utc) + timedelta(days=rotation_days)).isoformat()
                
                await db.passwords.update_one(
                    {"id": password_id},
                    {"$set": {
                        "encrypted_password": encrypted_new,
                        "last_rotated": datetime.now(timezone.utc).isoformat(),
                        "next_rotation": next_rotation,
                        "rotation_status": "success",
                        "updated_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                await log_rotation(password_id, user_id, "success", "auto_web",
                                  f"Password for {domain} rotated successfully",
                                  current_password[:2] + "***", new_password[:2] + "***")
                
                await send_notification(user_id, "success", password_entry["title"], domain)
                return True
            else:
                await db.passwords.update_one({"id": password_id}, {"$set": {"rotation_status": "failed"}})
                await log_rotation(password_id, user_id, "failed", "auto_web",
                                  f"Auto-rotation failed for {domain}. Will retry.")
                return False
                
    except Exception as e:
        logging.error(f"Rotation error: {e}")
        await db.passwords.update_one({"id": password_id}, {"$set": {"rotation_status": "failed"}})
        await log_rotation(password_id, user_id, "failed", "auto_web", f"Error: {str(e)}")
        return False

async def rotate_google(page, username, current_password, new_password):
    try:
        await page.goto('https://accounts.google.com/signin')
        await page.fill('input[type="email"]', username)
        await page.click('#identifierNext')
        await page.wait_for_timeout(2000)
        await page.fill('input[type="password"]', current_password)
        await page.click('#passwordNext')
        await page.wait_for_timeout(3000)
        
        await page.goto('https://myaccount.google.com/signinoptions/password')
        await page.wait_for_timeout(2000)
        await page.fill('input[name="password"]', current_password)
        await page.fill('input[name="Passwd"]', new_password)
        await page.fill('input[name="PasswdAgain"]', new_password)
        await page.click('button[type="submit"]')
        await page.wait_for_timeout(3000)
        return True
    except Exception as e:
        logging.error(f"Google rotation failed: {e}")
        return False

async def rotate_facebook(page, username, current_password, new_password):
    try:
        await page.goto('https://www.facebook.com/login')
        await page.fill('#email', username)
        await page.fill('#pass', current_password)
        await page.click('button[name="login"]')
        await page.wait_for_timeout(3000)
        
        await page.goto('https://www.facebook.com/settings?tab=security&section=password')
        await page.wait_for_timeout(2000)
        await page.fill('input[name="password_old"]', current_password)
        await page.fill('input[name="password_new"]', new_password)
        await page.fill('input[name="password_confirm"]', new_password)
        await page.click('button[type="submit"]')
        await page.wait_for_timeout(2000)
        return True
    except Exception as e:
        logging.error(f"Facebook rotation failed: {e}")
        return False

async def rotate_github(page, username, current_password, new_password):
    try:
        await page.goto('https://github.com/login')
        await page.fill('#login_field', username)
        await page.fill('#password', current_password)
        await page.click('input[type="submit"]')
        await page.wait_for_timeout(3000)
        
        await page.goto('https://github.com/settings/security')
        await page.click('text=Change password')
        await page.wait_for_timeout(1000)
        await page.fill('#old_password', current_password)
        await page.fill('#new_password', new_password)
        await page.fill('#confirm_new_password', new_password)
        await page.click('button:has-text("Update password")')
        await page.wait_for_timeout(2000)
        return True
    except Exception as e:
        logging.error(f"GitHub rotation failed: {e}")
        return False

async def rotate_twitter(page, username, current_password, new_password):
    try:
        await page.goto('https://twitter.com/i/flow/login')
        await page.wait_for_timeout(2000)
        await page.fill('input[autocomplete="username"]', username)
        await page.click('text=Next')
        await page.wait_for_timeout(2000)
        await page.fill('input[type="password"]', current_password)
        await page.click('text=Log in')
        await page.wait_for_timeout(3000)
        
        await page.goto('https://twitter.com/settings/password')
        await page.wait_for_timeout(2000)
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
        logging.error(f"Twitter rotation failed: {e}")
        return False

async def rotate_linkedin(page, username, current_password, new_password):
    try:
        await page.goto('https://www.linkedin.com/login')
        await page.fill('#username', username)
        await page.fill('#password', current_password)
        await page.click('button[type="submit"]')
        await page.wait_for_timeout(3000)
        
        await page.goto('https://www.linkedin.com/psettings/change-password')
        await page.fill('#currentPassword', current_password)
        await page.fill('#newPassword', new_password)
        await page.fill('#confirmPassword', new_password)
        await page.click('button[type="submit"]')
        await page.wait_for_timeout(2000)
        return True
    except Exception as e:
        logging.error(f"LinkedIn rotation failed: {e}")
        return False

async def rotate_instagram(page, username, current_password, new_password):
    try:
        await page.goto('https://www.instagram.com/accounts/login/')
        await page.fill('input[name="username"]', username)
        await page.fill('input[name="password"]', current_password)
        await page.click('button[type="submit"]')
        await page.wait_for_timeout(3000)
        
        await page.goto('https://www.instagram.com/accounts/password/change/')
        await page.fill('input[name="old_password"]', current_password)
        await page.fill('input[name="new_password1"]', new_password)
        await page.fill('input[name="new_password2"]', new_password)
        await page.click('button:has-text("Change Password")')
        await page.wait_for_timeout(2000)
        return True
    except Exception as e:
        logging.error(f"Instagram rotation failed: {e}")
        return False

async def rotate_generic(page, url, username, current_password, new_password):
    """Generic rotation attempt - tries common patterns"""
    try:
        # This is a best-effort generic handler
        # Most sites won't work without specific handling
        logging.info(f"Attempting generic rotation for {url}")
        return False
    except Exception as e:
        logging.error(f"Generic rotation failed: {e}")
        return False

async def log_rotation(password_id, user_id, status, method, message, old_hint="***", new_hint="***"):
    log = {
        "id": str(uuid.uuid4()),
        "password_id": password_id,
        "user_id": user_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "method": method,
        "message": message,
        "old_password_hint": old_hint,
        "new_password_hint": new_hint
    }
    await db.rotation_logs.insert_one(log)

async def send_notification(user_id, status, title, domain):
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        return
    
    settings = user.get("notification_settings", {})
    should_notify = (
        (status == "success" and settings.get("email_on_rotation_success", True)) or
        (status == "failed" and settings.get("email_on_rotation_failure", True)) or
        (status == "manual_required" and settings.get("email_on_manual_required", True))
    )
    
    if should_notify:
        await db.notifications.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "email": user["email"],
            "type": f"rotation_{status}",
            "title": title,
            "domain": domain,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "sent": False
        })

async def check_rotations():
    """Scheduled job: check and perform rotations"""
    now = datetime.now(timezone.utc)
    
    passwords = await db.passwords.find({
        "auto_rotate": True,
        "next_rotation": {"$lte": now.isoformat()},
        "rotation_status": {"$in": ["pending", "failed"]}
    }, {"_id": 0}).to_list(50)
    
    logging.info(f"Rotation check: {len(passwords)} passwords due")
    
    for pwd in passwords:
        await perform_rotation(pwd)

# ============== LIFESPAN ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    scheduler.add_job(check_rotations, 'interval', hours=1, id='rotation_check')
    scheduler.start()
    logging.info("Rotation scheduler started (runs every hour)")
    yield
    # Shutdown
    scheduler.shutdown()
    client.close()

app = FastAPI(title="LockInPass API - Auto Rotation", lifespan=lifespan)
api_router = APIRouter(prefix="/api")

# ============== AUTH ROUTES ==============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_password = pwd_context.hash(user_data.password)
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password": hashed_password,
        "totp_secret": None,
        "backup_codes": [],
        "notification_settings": {
            "email_on_rotation_success": True,
            "email_on_rotation_failure": True,
            "email_on_manual_required": True
        },
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user)
    access_token = create_access_token({"sub": user_id, "2fa_verified": True})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(id=user_id, email=user_data.email, name=user_data.name, created_at=user["created_at"], has_2fa=False),
        requires_2fa=False
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if not user or not pwd_context.verify(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    has_2fa = bool(user.get("totp_secret"))
    
    if has_2fa:
        if not user_data.totp_code:
            temp_token = create_access_token({"sub": user["id"], "2fa_verified": False, "temp": True}, timedelta(minutes=5))
            return TokenResponse(
                access_token=temp_token,
                user=UserResponse(id=user["id"], email=user["email"], name=user["name"], created_at=user["created_at"], has_2fa=True),
                requires_2fa=True
            )
        
        totp = pyotp.TOTP(user["totp_secret"])
        if not totp.verify(user_data.totp_code):
            if user_data.totp_code.upper() not in user.get("backup_codes", []):
                raise HTTPException(status_code=401, detail="Invalid 2FA code")
            await db.users.update_one({"id": user["id"]}, {"$pull": {"backup_codes": user_data.totp_code.upper()}})
    
    access_token = create_access_token({"sub": user["id"], "2fa_verified": True})
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(id=user["id"], email=user["email"], name=user["name"], created_at=user["created_at"], has_2fa=has_2fa),
        requires_2fa=False
    )

@api_router.post("/auth/verify-2fa", response_model=TokenResponse)
async def verify_2fa(request: Verify2FARequest, credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    totp = pyotp.TOTP(user["totp_secret"])
    if not totp.verify(request.totp_code):
        if request.totp_code.upper() not in user.get("backup_codes", []):
            raise HTTPException(status_code=401, detail="Invalid 2FA code")
        await db.users.update_one({"id": user_id}, {"$pull": {"backup_codes": request.totp_code.upper()}})
    
    access_token = create_access_token({"sub": user_id, "2fa_verified": True})
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(id=user["id"], email=user["email"], name=user["name"], created_at=user["created_at"], has_2fa=True),
        requires_2fa=False
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"], email=current_user["email"], name=current_user["name"],
        created_at=current_user["created_at"], has_2fa=bool(current_user.get("totp_secret"))
    )

@api_router.post("/auth/setup-2fa", response_model=Setup2FAResponse)
async def setup_2fa(current_user: dict = Depends(get_current_user)):
    if current_user.get("totp_secret"):
        raise HTTPException(status_code=400, detail="2FA already enabled")
    
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    uri = totp.provisioning_uri(name=current_user["email"], issuer_name="LockInPass")
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    backup_codes = generate_backup_codes()
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"pending_totp_secret": secret, "pending_backup_codes": backup_codes}}
    )
    
    return Setup2FAResponse(secret=secret, qr_code=f"data:image/png;base64,{qr_base64}", backup_codes=backup_codes)

@api_router.post("/auth/confirm-2fa")
async def confirm_2fa(request: Verify2FARequest, current_user: dict = Depends(get_current_user)):
    pending_secret = current_user.get("pending_totp_secret")
    if not pending_secret:
        raise HTTPException(status_code=400, detail="No pending 2FA setup")
    
    totp = pyotp.TOTP(pending_secret)
    if not totp.verify(request.totp_code):
        raise HTTPException(status_code=401, detail="Invalid code")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"totp_secret": pending_secret, "backup_codes": current_user.get("pending_backup_codes", [])},
         "$unset": {"pending_totp_secret": "", "pending_backup_codes": ""}}
    )
    return {"message": "2FA enabled successfully"}

@api_router.post("/auth/disable-2fa")
async def disable_2fa(request: Verify2FARequest, current_user: dict = Depends(get_current_user)):
    if not current_user.get("totp_secret"):
        raise HTTPException(status_code=400, detail="2FA not enabled")
    
    totp = pyotp.TOTP(current_user["totp_secret"])
    if not totp.verify(request.totp_code):
        raise HTTPException(status_code=401, detail="Invalid code")
    
    await db.users.update_one({"id": current_user["id"]}, {"$unset": {"totp_secret": "", "backup_codes": ""}})
    return {"message": "2FA disabled"}

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    if user:
        reset_token = secrets.token_urlsafe(32)
        await db.password_resets.insert_one({
            "id": str(uuid.uuid4()), "user_id": user["id"], "token": reset_token,
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat(), "used": False
        })
        logging.info(f"Reset token for {request.email}: {reset_token}")
    return {"message": "If account exists, reset link sent"}

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    reset = await db.password_resets.find_one({"token": request.token, "used": False}, {"_id": 0})
    if not reset or datetime.now(timezone.utc) > datetime.fromisoformat(reset["expires_at"]):
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    
    await db.users.update_one({"id": reset["user_id"]}, {"$set": {"password": pwd_context.hash(request.new_password)}})
    await db.password_resets.update_one({"token": request.token}, {"$set": {"used": True}})
    return {"message": "Password reset successfully"}

# ============== FOLDERS ==============

@api_router.post("/folders", response_model=FolderResponse)
async def create_folder(folder: FolderCreate, current_user: dict = Depends(get_current_user)):
    folder_id = str(uuid.uuid4())
    doc = {
        "id": folder_id, "user_id": current_user["id"], "name": folder.name,
        "rotation_days": folder.rotation_days, "icon": folder.icon,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.folders.insert_one(doc)
    return FolderResponse(**doc)

@api_router.get("/folders", response_model=List[FolderResponse])
async def get_folders(current_user: dict = Depends(get_current_user)):
    folders = await db.folders.find({"user_id": current_user["id"]}, {"_id": 0}).to_list(100)
    return [FolderResponse(**f) for f in folders]

@api_router.put("/folders/{folder_id}", response_model=FolderResponse)
async def update_folder(folder_id: str, update: FolderUpdate, current_user: dict = Depends(get_current_user)):
    update_dict = {k: v for k, v in update.model_dump().items() if v is not None}
    if update_dict:
        await db.folders.update_one({"id": folder_id, "user_id": current_user["id"]}, {"$set": update_dict})
    folder = await db.folders.find_one({"id": folder_id}, {"_id": 0})
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    return FolderResponse(**folder)

@api_router.delete("/folders/{folder_id}")
async def delete_folder(folder_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.folders.delete_one({"id": folder_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Folder not found")
    await db.passwords.update_many({"folder_id": folder_id}, {"$set": {"folder_id": None}})
    return {"message": "Folder deleted"}

# ============== PASSWORDS ==============

@api_router.post("/passwords", response_model=PasswordEntryResponse)
async def create_password(entry: PasswordEntryCreate, current_user: dict = Depends(get_current_user)):
    rotation_days = entry.rotation_days or 30
    if entry.folder_id:
        folder = await db.folders.find_one({"id": entry.folder_id, "user_id": current_user["id"]})
        if folder and not entry.rotation_days:
            rotation_days = folder.get("rotation_days", 30)
    
    now = datetime.now(timezone.utc)
    next_rotation = (now + timedelta(days=rotation_days)).isoformat() if entry.auto_rotate else None
    auto_supported = is_site_supported(entry.url)
    
    password_id = str(uuid.uuid4())
    doc = {
        "id": password_id, "user_id": current_user["id"], "title": entry.title, "url": entry.url,
        "username": entry.username, "encrypted_password": encrypt_password(entry.password),
        "folder_id": entry.folder_id, "rotation_days": rotation_days, "auto_rotate": entry.auto_rotate,
        "auto_rotate_supported": auto_supported, "notes": entry.notes, "last_rotated": None,
        "next_rotation": next_rotation, "rotation_status": "pending" if entry.auto_rotate else "disabled",
        "created_at": now.isoformat(), "updated_at": now.isoformat()
    }
    
    await db.passwords.insert_one(doc)
    
    return PasswordEntryResponse(
        id=password_id, title=entry.title, url=entry.url, username=entry.username,
        password=entry.password, folder_id=entry.folder_id, rotation_days=rotation_days,
        auto_rotate=entry.auto_rotate, auto_rotate_supported=auto_supported, notes=entry.notes,
        last_rotated=None, next_rotation=next_rotation,
        rotation_status="pending" if entry.auto_rotate else "disabled",
        created_at=doc["created_at"], updated_at=doc["updated_at"]
    )

@api_router.get("/passwords", response_model=List[PasswordEntryResponse])
async def get_passwords(folder_id: Optional[str] = None, search: Optional[str] = None,
                       current_user: dict = Depends(get_current_user)):
    query = {"user_id": current_user["id"]}
    if folder_id:
        query["folder_id"] = folder_id if folder_id != "none" else None
    
    entries = await db.passwords.find(query, {"_id": 0}).to_list(1000)
    result = []
    
    for e in entries:
        if search:
            sl = search.lower()
            if not (sl in e["title"].lower() or sl in e["username"].lower() or sl in e.get("url", "").lower()):
                continue
        
        result.append(PasswordEntryResponse(
            id=e["id"], title=e["title"], url=e["url"], username=e["username"],
            password=decrypt_password(e["encrypted_password"]),
            folder_id=e.get("folder_id"), rotation_days=e.get("rotation_days", 30),
            auto_rotate=e.get("auto_rotate", True),
            auto_rotate_supported=e.get("auto_rotate_supported", is_site_supported(e.get("url", ""))),
            notes=e.get("notes"), last_rotated=e.get("last_rotated"),
            next_rotation=e.get("next_rotation"), rotation_status=e.get("rotation_status", "pending"),
            created_at=e["created_at"], updated_at=e["updated_at"]
        ))
    
    return result

@api_router.get("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def get_password(password_id: str, current_user: dict = Depends(get_current_user)):
    e = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not e:
        raise HTTPException(status_code=404, detail="Password not found")
    
    return PasswordEntryResponse(
        id=e["id"], title=e["title"], url=e["url"], username=e["username"],
        password=decrypt_password(e["encrypted_password"]),
        folder_id=e.get("folder_id"), rotation_days=e.get("rotation_days", 30),
        auto_rotate=e.get("auto_rotate", True),
        auto_rotate_supported=e.get("auto_rotate_supported", is_site_supported(e.get("url", ""))),
        notes=e.get("notes"), last_rotated=e.get("last_rotated"),
        next_rotation=e.get("next_rotation"), rotation_status=e.get("rotation_status", "pending"),
        created_at=e["created_at"], updated_at=e["updated_at"]
    )

@api_router.put("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def update_password(password_id: str, update: PasswordEntryUpdate, current_user: dict = Depends(get_current_user)):
    e = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not e:
        raise HTTPException(status_code=404, detail="Password not found")
    
    update_dict = {k: v for k, v in update.model_dump().items() if v is not None}
    
    if "password" in update_dict:
        update_dict["encrypted_password"] = encrypt_password(update_dict.pop("password"))
    
    if "url" in update_dict:
        update_dict["auto_rotate_supported"] = is_site_supported(update_dict["url"])
    
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.passwords.update_one({"id": password_id}, {"$set": update_dict})
    return await get_password(password_id, current_user)

@api_router.delete("/passwords/{password_id}")
async def delete_password(password_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.passwords.delete_one({"id": password_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Password not found")
    return {"message": "Password deleted"}

@api_router.post("/passwords/{password_id}/rotate")
async def trigger_rotation(password_id: str, background_tasks: BackgroundTasks,
                          current_user: dict = Depends(get_current_user)):
    e = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not e:
        raise HTTPException(status_code=404, detail="Password not found")
    
    background_tasks.add_task(perform_rotation, e)
    return {"message": "Rotation started", "status": "processing"}

@api_router.get("/passwords/{password_id}/logs", response_model=List[RotationLogResponse])
async def get_password_logs(password_id: str, current_user: dict = Depends(get_current_user)):
    e = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]})
    if not e:
        raise HTTPException(status_code=404, detail="Password not found")
    
    logs = await db.rotation_logs.find({"password_id": password_id}, {"_id": 0}).sort("timestamp", -1).to_list(100)
    return [RotationLogResponse(**log) for log in logs]

# ============== DASHBOARD & UTILS ==============

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    
    total_passwords = await db.passwords.count_documents({"user_id": user_id})
    total_folders = await db.folders.count_documents({"user_id": user_id})
    
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rotated = await db.rotation_logs.count_documents({
        "user_id": user_id, "timestamp": {"$gte": month_start.isoformat()}, "status": "success"
    })
    
    pending = await db.passwords.count_documents({"user_id": user_id, "rotation_status": "pending"})
    failed = await db.passwords.count_documents({"user_id": user_id, "rotation_status": {"$in": ["failed", "manual_required"]}})
    
    supported = await db.passwords.count_documents({"user_id": user_id, "auto_rotate_supported": True})
    
    next_pwd = await db.passwords.find_one(
        {"user_id": user_id, "auto_rotate": True, "next_rotation": {"$ne": None}},
        {"_id": 0, "next_rotation": 1}, sort=[("next_rotation", 1)]
    )
    
    score = 50
    if current_user.get("totp_secret"):
        score += 20
    if failed == 0:
        score += 20
    if pending > 0:
        score += 10
    
    return DashboardStats(
        total_passwords=total_passwords, total_folders=total_folders,
        passwords_rotated_this_month=rotated, pending_rotations=pending, failed_rotations=failed,
        security_score=min(100, score), next_rotation_date=next_pwd.get("next_rotation") if next_pwd else None,
        supported_sites_count=supported
    )

@api_router.get("/rotation-logs", response_model=List[RotationLogResponse])
async def get_all_rotation_logs(current_user: dict = Depends(get_current_user)):
    logs = await db.rotation_logs.find({"user_id": current_user["id"]}, {"_id": 0}).sort("timestamp", -1).to_list(100)
    return [RotationLogResponse(**log) for log in logs]

@api_router.get("/settings/notifications", response_model=NotificationSettings)
async def get_notification_settings(current_user: dict = Depends(get_current_user)):
    return NotificationSettings(**current_user.get("notification_settings", {}))

@api_router.put("/settings/notifications", response_model=NotificationSettings)
async def update_notification_settings(settings: NotificationSettings, current_user: dict = Depends(get_current_user)):
    await db.users.update_one({"id": current_user["id"]}, {"$set": {"notification_settings": settings.model_dump()}})
    return settings

@api_router.post("/generate-password")
async def generate_password_endpoint(length: int = 20, include_uppercase: bool = True,
                                     include_lowercase: bool = True, include_numbers: bool = True,
                                     include_symbols: bool = True):
    import string
    chars = ""
    if include_lowercase: chars += string.ascii_lowercase
    if include_uppercase: chars += string.ascii_uppercase
    if include_numbers: chars += string.digits
    if include_symbols: chars += "!@#$%^&*()_+-=[]{}|;:,.<>?"
    
    if not chars:
        chars = string.ascii_letters + string.digits
    
    password = ''.join(secrets.choice(chars) for _ in range(length))
    strength = sum([include_lowercase, include_uppercase, include_numbers, include_symbols])
    if length >= 16: strength += 1
    if length >= 20: strength += 1
    
    return {
        "password": password, "strength": min(strength, 5),
        "strength_label": ["Very Weak", "Weak", "Fair", "Good", "Strong", "Very Strong"][min(strength, 5)],
        "length": length
    }

@api_router.get("/supported-sites")
async def get_supported_sites():
    return {"sites": SUPPORTED_SITES, "count": len(SUPPORTED_SITES)}

# ============== ROTATION TEST ENDPOINTS ==============

class RotationTestRequest(BaseModel):
    url: str
    username: str
    password: str
    dry_run: bool = True  # Default to dry run for safety

class RotationTestResponse(BaseModel):
    success: bool
    message: str
    screenshots: List[str] = []
    new_password: Optional[str] = None

@api_router.post("/rotation/test", response_model=RotationTestResponse)
async def test_rotation(request: RotationTestRequest, current_user: dict = Depends(get_current_user)):
    """
    Test password rotation on a site.
    Set dry_run=True to only test login (no password change).
    Set dry_run=False to actually change the password.
    """
    from rotation_service_v2 import RobustRotationService, test_rotation_dry_run, run_full_rotation_test
    
    try:
        if request.dry_run:
            result = await test_rotation_dry_run(request.url, request.username, request.password)
        else:
            result = await run_full_rotation_test(request.url, request.username, request.password)
        
        # Log the test
        await db.rotation_logs.insert_one({
            "id": str(uuid.uuid4()),
            "password_id": "test",
            "user_id": current_user["id"],
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "success" if result.success else "failed",
            "method": "test_dry_run" if request.dry_run else "test_full",
            "message": result.message,
            "old_password_hint": "***",
            "new_password_hint": result.new_password[:3] + "***" if result.new_password else "***"
        })
        
        return RotationTestResponse(
            success=result.success,
            message=result.message,
            screenshots=[s.split('/')[-1] for s in result.screenshots],
            new_password=result.new_password if not request.dry_run and result.success else None
        )
        
    except Exception as e:
        logging.error(f"Rotation test error: {e}")
        return RotationTestResponse(
            success=False,
            message=f"Test failed: {str(e)}",
            screenshots=[]
        )

@api_router.get("/rotation/screenshots/{filename}")
async def get_rotation_screenshot(filename: str, current_user: dict = Depends(get_current_user)):
    """Get a rotation screenshot"""
    from fastapi.responses import FileResponse
    from pathlib import Path
    
    screenshots_dir = Path("/app/backend/rotation_screenshots")
    filepath = screenshots_dir / filename
    
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="Screenshot not found")
    
    return FileResponse(filepath, media_type="image/png")

@api_router.get("/")
async def root():
    return {"message": "LockInPass API - Auto Password Rotation", "version": "3.0"}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
