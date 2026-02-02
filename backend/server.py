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
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
SECRET_KEY = os.environ.get('JWT_SECRET', secrets.token_hex(32))
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 hours

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Security - auto_error=False to handle 401 ourselves
security = HTTPBearer(auto_error=False)

# Scheduler for automatic password rotation
scheduler = AsyncIOScheduler()

app = FastAPI(title="LockInPass API - Ultra Secure")
api_router = APIRouter(prefix="/api")

# ============== MODELS ==============

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str
    totp_code: Optional[str] = None  # 2FA code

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
    qr_code: str  # Base64 encoded QR code image
    backup_codes: List[str]

class Verify2FARequest(BaseModel):
    totp_code: str

# Folder/Category with custom settings
class FolderCreate(BaseModel):
    name: str
    rotation_days: int = 30  # Default 30 days
    icon: str = "folder"
    require_2fa_to_view: bool = False

class FolderResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    name: str
    rotation_days: int
    icon: str
    require_2fa_to_view: bool
    created_at: str

class FolderUpdate(BaseModel):
    name: Optional[str] = None
    rotation_days: Optional[int] = None
    icon: Optional[str] = None
    require_2fa_to_view: Optional[bool] = None

# Password Entry with rotation settings
class PasswordEntryCreate(BaseModel):
    title: str
    url: str  # Required - the site URL
    username: str
    encrypted_password: str  # Already encrypted client-side
    encrypted_iv: str  # IV for client-side decryption
    folder_id: Optional[str] = None
    rotation_days: Optional[int] = None  # Override folder setting if set
    notes: Optional[str] = None
    auto_rotate: bool = True  # Enable auto rotation

class PasswordEntryResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    url: str
    username: str
    encrypted_password: str  # Still encrypted - decrypted client-side
    encrypted_iv: str
    folder_id: Optional[str]
    rotation_days: int
    auto_rotate: bool
    notes: Optional[str]
    last_rotated: Optional[str]
    next_rotation: Optional[str]
    rotation_status: str  # "pending", "success", "failed", "manual_required"
    created_at: str
    updated_at: str

class PasswordEntryUpdate(BaseModel):
    title: Optional[str] = None
    url: Optional[str] = None
    username: Optional[str] = None
    encrypted_password: Optional[str] = None
    encrypted_iv: Optional[str] = None
    folder_id: Optional[str] = None
    rotation_days: Optional[int] = None
    notes: Optional[str] = None
    auto_rotate: Optional[bool] = None

# Rotation Log
class RotationLogResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    password_id: str
    user_id: str
    timestamp: str
    status: str  # "success", "failed", "manual_required"
    method: str  # "auto_web", "api", "manual"
    message: str
    old_password_hint: str  # First 2 chars + ***
    new_password_hint: str

# Notification settings
class NotificationSettings(BaseModel):
    email_on_rotation_success: bool = True
    email_on_rotation_failure: bool = True
    email_on_manual_required: bool = True

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class DashboardStats(BaseModel):
    total_passwords: int
    total_folders: int
    passwords_rotated_this_month: int
    pending_rotations: int
    failed_rotations: int
    security_score: int
    next_rotation_date: Optional[str]

# ============== HELPER FUNCTIONS ==============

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
        
        # Check if 2FA is verified in this session
        twofa_verified = payload.get("2fa_verified", False)
        
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        
        # If user has 2FA enabled, check if verified
        if user.get("totp_secret") and not twofa_verified:
            raise HTTPException(status_code=403, detail="2FA verification required")
        
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def generate_backup_codes(count: int = 10) -> List[str]:
    return [secrets.token_hex(4).upper() for _ in range(count)]

def generate_secure_password(length: int = 20) -> str:
    import string
    chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-=[]{}|;:,.<>?"
    return ''.join(secrets.choice(chars) for _ in range(length))

def get_password_hint(password: str) -> str:
    if len(password) >= 2:
        return password[:2] + "***"
    return "***"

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
        user=UserResponse(
            id=user_id,
            email=user_data.email,
            name=user_data.name,
            created_at=user["created_at"],
            has_2fa=False
        ),
        requires_2fa=False
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if not user or not pwd_context.verify(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    has_2fa = bool(user.get("totp_secret"))
    
    # If 2FA is enabled, require TOTP code
    if has_2fa:
        if not user_data.totp_code:
            # Return partial token that requires 2FA
            temp_token = create_access_token({"sub": user["id"], "2fa_verified": False, "temp": True}, timedelta(minutes=5))
            return TokenResponse(
                access_token=temp_token,
                user=UserResponse(
                    id=user["id"],
                    email=user["email"],
                    name=user["name"],
                    created_at=user["created_at"],
                    has_2fa=True
                ),
                requires_2fa=True
            )
        
        # Verify TOTP code
        totp = pyotp.TOTP(user["totp_secret"])
        if not totp.verify(user_data.totp_code):
            # Check backup codes
            if user_data.totp_code.upper() in user.get("backup_codes", []):
                # Remove used backup code
                await db.users.update_one(
                    {"id": user["id"]},
                    {"$pull": {"backup_codes": user_data.totp_code.upper()}}
                )
            else:
                raise HTTPException(status_code=401, detail="Invalid 2FA code")
    
    access_token = create_access_token({"sub": user["id"], "2fa_verified": True})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            created_at=user["created_at"],
            has_2fa=has_2fa
        ),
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
        if not payload.get("temp"):
            raise HTTPException(status_code=400, detail="Invalid token type")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    totp = pyotp.TOTP(user["totp_secret"])
    if not totp.verify(request.totp_code):
        # Check backup codes
        if request.totp_code.upper() in user.get("backup_codes", []):
            await db.users.update_one(
                {"id": user_id},
                {"$pull": {"backup_codes": request.totp_code.upper()}}
            )
        else:
            raise HTTPException(status_code=401, detail="Invalid 2FA code")
    
    access_token = create_access_token({"sub": user_id, "2fa_verified": True})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            created_at=user["created_at"],
            has_2fa=True
        ),
        requires_2fa=False
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user["name"],
        created_at=current_user["created_at"],
        has_2fa=bool(current_user.get("totp_secret"))
    )

# ============== 2FA SETUP ==============

@api_router.post("/auth/setup-2fa", response_model=Setup2FAResponse)
async def setup_2fa(current_user: dict = Depends(get_current_user)):
    if current_user.get("totp_secret"):
        raise HTTPException(status_code=400, detail="2FA is already enabled")
    
    # Generate TOTP secret
    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    
    # Generate QR code
    provisioning_uri = totp.provisioning_uri(
        name=current_user["email"],
        issuer_name="LockInPass"
    )
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(provisioning_uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    # Generate backup codes
    backup_codes = generate_backup_codes()
    
    # Store temporarily (will be confirmed on first use)
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {
            "pending_totp_secret": secret,
            "pending_backup_codes": backup_codes
        }}
    )
    
    return Setup2FAResponse(
        secret=secret,
        qr_code=f"data:image/png;base64,{qr_base64}",
        backup_codes=backup_codes
    )

@api_router.post("/auth/confirm-2fa")
async def confirm_2fa(request: Verify2FARequest, current_user: dict = Depends(get_current_user)):
    pending_secret = current_user.get("pending_totp_secret")
    if not pending_secret:
        raise HTTPException(status_code=400, detail="No pending 2FA setup")
    
    totp = pyotp.TOTP(pending_secret)
    if not totp.verify(request.totp_code):
        raise HTTPException(status_code=401, detail="Invalid code")
    
    # Activate 2FA
    await db.users.update_one(
        {"id": current_user["id"]},
        {
            "$set": {
                "totp_secret": pending_secret,
                "backup_codes": current_user.get("pending_backup_codes", [])
            },
            "$unset": {
                "pending_totp_secret": "",
                "pending_backup_codes": ""
            }
        }
    )
    
    return {"message": "2FA enabled successfully"}

@api_router.post("/auth/disable-2fa")
async def disable_2fa(request: Verify2FARequest, current_user: dict = Depends(get_current_user)):
    if not current_user.get("totp_secret"):
        raise HTTPException(status_code=400, detail="2FA is not enabled")
    
    totp = pyotp.TOTP(current_user["totp_secret"])
    if not totp.verify(request.totp_code):
        raise HTTPException(status_code=401, detail="Invalid code")
    
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$unset": {"totp_secret": "", "backup_codes": ""}}
    )
    
    return {"message": "2FA disabled successfully"}

# ============== FOLDERS ==============

@api_router.post("/folders", response_model=FolderResponse)
async def create_folder(folder: FolderCreate, current_user: dict = Depends(get_current_user)):
    folder_id = str(uuid.uuid4())
    folder_doc = {
        "id": folder_id,
        "user_id": current_user["id"],
        "name": folder.name,
        "rotation_days": folder.rotation_days,
        "icon": folder.icon,
        "require_2fa_to_view": folder.require_2fa_to_view,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.folders.insert_one(folder_doc)
    
    return FolderResponse(**folder_doc)

@api_router.get("/folders", response_model=List[FolderResponse])
async def get_folders(current_user: dict = Depends(get_current_user)):
    folders = await db.folders.find({"user_id": current_user["id"]}, {"_id": 0}).to_list(100)
    return [FolderResponse(**f) for f in folders]

@api_router.put("/folders/{folder_id}", response_model=FolderResponse)
async def update_folder(folder_id: str, update: FolderUpdate, current_user: dict = Depends(get_current_user)):
    folder = await db.folders.find_one({"id": folder_id, "user_id": current_user["id"]}, {"_id": 0})
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    update_dict = {k: v for k, v in update.model_dump().items() if v is not None}
    if update_dict:
        await db.folders.update_one({"id": folder_id}, {"$set": update_dict})
    
    updated = await db.folders.find_one({"id": folder_id}, {"_id": 0})
    return FolderResponse(**updated)

@api_router.delete("/folders/{folder_id}")
async def delete_folder(folder_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.folders.delete_one({"id": folder_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Move passwords to no folder
    await db.passwords.update_many(
        {"folder_id": folder_id, "user_id": current_user["id"]},
        {"$set": {"folder_id": None}}
    )
    
    return {"message": "Folder deleted"}

# ============== PASSWORDS ==============

@api_router.post("/passwords", response_model=PasswordEntryResponse)
async def create_password(entry: PasswordEntryCreate, current_user: dict = Depends(get_current_user)):
    # Get rotation days from folder or entry
    rotation_days = entry.rotation_days or 30
    if entry.folder_id:
        folder = await db.folders.find_one({"id": entry.folder_id, "user_id": current_user["id"]})
        if folder and not entry.rotation_days:
            rotation_days = folder.get("rotation_days", 30)
    
    now = datetime.now(timezone.utc)
    next_rotation = (now + timedelta(days=rotation_days)).isoformat() if entry.auto_rotate else None
    
    password_id = str(uuid.uuid4())
    password_doc = {
        "id": password_id,
        "user_id": current_user["id"],
        "title": entry.title,
        "url": entry.url,
        "username": entry.username,
        "encrypted_password": entry.encrypted_password,
        "encrypted_iv": entry.encrypted_iv,
        "folder_id": entry.folder_id,
        "rotation_days": rotation_days,
        "auto_rotate": entry.auto_rotate,
        "notes": entry.notes,
        "last_rotated": None,
        "next_rotation": next_rotation,
        "rotation_status": "pending" if entry.auto_rotate else "disabled",
        "created_at": now.isoformat(),
        "updated_at": now.isoformat()
    }
    
    await db.passwords.insert_one(password_doc)
    
    return PasswordEntryResponse(**password_doc)

@api_router.get("/passwords", response_model=List[PasswordEntryResponse])
async def get_passwords(
    folder_id: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    query = {"user_id": current_user["id"]}
    if folder_id:
        query["folder_id"] = folder_id if folder_id != "none" else None
    
    entries = await db.passwords.find(query, {"_id": 0}).to_list(1000)
    
    result = []
    for entry in entries:
        if search:
            search_lower = search.lower()
            if not (search_lower in entry["title"].lower() or 
                    search_lower in entry["username"].lower() or
                    search_lower in entry.get("url", "").lower()):
                continue
        result.append(PasswordEntryResponse(**entry))
    
    return result

@api_router.get("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def get_password(password_id: str, current_user: dict = Depends(get_current_user)):
    entry = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    return PasswordEntryResponse(**entry)

@api_router.put("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def update_password(password_id: str, update: PasswordEntryUpdate, current_user: dict = Depends(get_current_user)):
    entry = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    
    update_dict = {k: v for k, v in update.model_dump().items() if v is not None}
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Recalculate next rotation if rotation_days changed
    if "rotation_days" in update_dict or "auto_rotate" in update_dict:
        auto_rotate = update_dict.get("auto_rotate", entry.get("auto_rotate", True))
        rotation_days = update_dict.get("rotation_days", entry.get("rotation_days", 30))
        if auto_rotate:
            last_rotated = entry.get("last_rotated") or entry.get("created_at")
            last_dt = datetime.fromisoformat(last_rotated.replace('Z', '+00:00'))
            update_dict["next_rotation"] = (last_dt + timedelta(days=rotation_days)).isoformat()
            update_dict["rotation_status"] = "pending"
        else:
            update_dict["next_rotation"] = None
            update_dict["rotation_status"] = "disabled"
    
    await db.passwords.update_one({"id": password_id}, {"$set": update_dict})
    
    updated = await db.passwords.find_one({"id": password_id}, {"_id": 0})
    return PasswordEntryResponse(**updated)

@api_router.delete("/passwords/{password_id}")
async def delete_password(password_id: str, current_user: dict = Depends(get_current_user)):
    result = await db.passwords.delete_one({"id": password_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Password not found")
    return {"message": "Password deleted"}

# ============== ROTATION ==============

@api_router.post("/passwords/{password_id}/rotate")
async def manual_rotate_password(
    password_id: str,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    entry = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    
    # Queue rotation task
    background_tasks.add_task(rotate_password_task, password_id, current_user["id"])
    
    return {"message": "Password rotation queued", "status": "processing"}

@api_router.post("/passwords/{password_id}/mark-rotated")
async def mark_password_rotated(
    password_id: str,
    new_encrypted_password: str,
    new_encrypted_iv: str,
    current_user: dict = Depends(get_current_user)
):
    """For manual rotation - user changed password themselves"""
    entry = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    
    now = datetime.now(timezone.utc)
    rotation_days = entry.get("rotation_days", 30)
    next_rotation = (now + timedelta(days=rotation_days)).isoformat() if entry.get("auto_rotate") else None
    
    await db.passwords.update_one(
        {"id": password_id},
        {"$set": {
            "encrypted_password": new_encrypted_password,
            "encrypted_iv": new_encrypted_iv,
            "last_rotated": now.isoformat(),
            "next_rotation": next_rotation,
            "rotation_status": "success",
            "updated_at": now.isoformat()
        }}
    )
    
    # Log rotation
    await db.rotation_logs.insert_one({
        "id": str(uuid.uuid4()),
        "password_id": password_id,
        "user_id": current_user["id"],
        "timestamp": now.isoformat(),
        "status": "success",
        "method": "manual",
        "message": "Password manually rotated by user",
        "old_password_hint": "***",
        "new_password_hint": "***"
    })
    
    return {"message": "Password marked as rotated", "next_rotation": next_rotation}

@api_router.get("/passwords/{password_id}/logs", response_model=List[RotationLogResponse])
async def get_rotation_logs(password_id: str, current_user: dict = Depends(get_current_user)):
    entry = await db.passwords.find_one({"id": password_id, "user_id": current_user["id"]})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    
    logs = await db.rotation_logs.find(
        {"password_id": password_id, "user_id": current_user["id"]},
        {"_id": 0}
    ).sort("timestamp", -1).to_list(100)
    
    return [RotationLogResponse(**log) for log in logs]

@api_router.get("/rotation-logs", response_model=List[RotationLogResponse])
async def get_all_rotation_logs(current_user: dict = Depends(get_current_user)):
    logs = await db.rotation_logs.find(
        {"user_id": current_user["id"]},
        {"_id": 0}
    ).sort("timestamp", -1).to_list(100)
    
    return [RotationLogResponse(**log) for log in logs]

# ============== NOTIFICATION SETTINGS ==============

@api_router.get("/settings/notifications", response_model=NotificationSettings)
async def get_notification_settings(current_user: dict = Depends(get_current_user)):
    settings = current_user.get("notification_settings", {})
    return NotificationSettings(**settings)

@api_router.put("/settings/notifications", response_model=NotificationSettings)
async def update_notification_settings(settings: NotificationSettings, current_user: dict = Depends(get_current_user)):
    await db.users.update_one(
        {"id": current_user["id"]},
        {"$set": {"notification_settings": settings.model_dump()}}
    )
    return settings

# ============== DASHBOARD ==============

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    
    # Count passwords
    total_passwords = await db.passwords.count_documents({"user_id": user_id})
    total_folders = await db.folders.count_documents({"user_id": user_id})
    
    # Count rotations this month
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rotations_this_month = await db.rotation_logs.count_documents({
        "user_id": user_id,
        "timestamp": {"$gte": month_start.isoformat()},
        "status": "success"
    })
    
    # Count pending and failed
    pending = await db.passwords.count_documents({"user_id": user_id, "rotation_status": "pending"})
    failed = await db.passwords.count_documents({"user_id": user_id, "rotation_status": {"$in": ["failed", "manual_required"]}})
    
    # Get next rotation date
    next_password = await db.passwords.find_one(
        {"user_id": user_id, "auto_rotate": True, "next_rotation": {"$ne": None}},
        {"_id": 0, "next_rotation": 1},
        sort=[("next_rotation", 1)]
    )
    next_rotation = next_password.get("next_rotation") if next_password else None
    
    # Calculate security score
    if total_passwords == 0:
        security_score = 100
    else:
        # Factors: 2FA enabled, rotation enabled, no failures
        score = 50  # Base
        if current_user.get("totp_secret"):
            score += 20
        if pending > 0:
            score += 10
        if failed == 0:
            score += 20
        security_score = min(100, score)
    
    return DashboardStats(
        total_passwords=total_passwords,
        total_folders=total_folders,
        passwords_rotated_this_month=rotations_this_month,
        pending_rotations=pending,
        failed_rotations=failed,
        security_score=security_score,
        next_rotation_date=next_rotation
    )

# ============== PASSWORD GENERATOR ==============

@api_router.post("/generate-password")
async def generate_password_endpoint(
    length: int = 20,
    include_uppercase: bool = True,
    include_lowercase: bool = True,
    include_numbers: bool = True,
    include_symbols: bool = True
):
    import string
    
    chars = ""
    if include_lowercase:
        chars += string.ascii_lowercase
    if include_uppercase:
        chars += string.ascii_uppercase
    if include_numbers:
        chars += string.digits
    if include_symbols:
        chars += "!@#$%^&*()_+-=[]{}|;:,.<>?"
    
    if not chars:
        chars = string.ascii_letters + string.digits
    
    password = ''.join(secrets.choice(chars) for _ in range(length))
    
    strength = sum([include_lowercase, include_uppercase, include_numbers, include_symbols])
    if length >= 16:
        strength += 1
    if length >= 20:
        strength += 1
    
    strength_labels = ["Very Weak", "Weak", "Fair", "Good", "Strong", "Very Strong"]
    
    return {
        "password": password,
        "strength": min(strength, 5),
        "strength_label": strength_labels[min(strength, 5)],
        "length": length
    }

# ============== ROTATION TASK ==============

async def rotate_password_task(password_id: str, user_id: str):
    """Background task to rotate a password using Playwright"""
    from playwright.async_api import async_playwright
    
    entry = await db.passwords.find_one({"id": password_id, "user_id": user_id}, {"_id": 0})
    if not entry:
        return
    
    now = datetime.now(timezone.utc)
    log_id = str(uuid.uuid4())
    
    # Note: In production, this would use Playwright to:
    # 1. Navigate to the site's password change page
    # 2. Login with current credentials
    # 3. Navigate to password change
    # 4. Enter new password
    # 5. Confirm change
    
    # For now, we mark as manual_required since auto-rotation needs site-specific logic
    await db.passwords.update_one(
        {"id": password_id},
        {"$set": {
            "rotation_status": "manual_required",
            "updated_at": now.isoformat()
        }}
    )
    
    await db.rotation_logs.insert_one({
        "id": log_id,
        "password_id": password_id,
        "user_id": user_id,
        "timestamp": now.isoformat(),
        "status": "manual_required",
        "method": "auto_web",
        "message": f"Automatic rotation for {entry['url']} requires manual intervention. Please change your password manually.",
        "old_password_hint": "***",
        "new_password_hint": "N/A"
    })
    
    logging.info(f"Password rotation for {password_id} marked as manual_required")

# ============== FORGOT/RESET PASSWORD ==============

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    
    if user:
        reset_token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        
        await db.password_resets.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "token": reset_token,
            "expires_at": expires.isoformat(),
            "used": False
        })
        
        logging.info(f"Password reset token for {request.email}: {reset_token}")
    
    return {"message": "If an account with that email exists, a password reset link has been sent."}

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    reset = await db.password_resets.find_one({"token": request.token, "used": False}, {"_id": 0})
    
    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    expires_at = datetime.fromisoformat(reset["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    hashed_password = pwd_context.hash(request.new_password)
    
    await db.users.update_one(
        {"id": reset["user_id"]},
        {"$set": {"password": hashed_password}}
    )
    
    await db.password_resets.update_one({"token": request.token}, {"$set": {"used": True}})
    
    return {"message": "Password has been reset successfully"}

@api_router.get("/")
async def root():
    return {"message": "LockInPass Ultra-Secure API is running"}

# ============== APP SETUP ==============

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    # Start the scheduler for automatic rotations
    scheduler.start()
    logger.info("Password rotation scheduler started")

@app.on_event("shutdown")
async def shutdown_db_client():
    scheduler.shutdown()
    client.close()
