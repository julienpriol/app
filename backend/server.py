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
from cryptography.fernet import Fernet
import base64
import hashlib
import secrets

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

# Encryption key for passwords (derived from user's master password)
def get_encryption_key(master_password: str, salt: str) -> bytes:
    key = hashlib.pbkdf2_hmac('sha256', master_password.encode(), salt.encode(), 100000)
    return base64.urlsafe_b64encode(key)

def encrypt_password(password: str, encryption_key: bytes) -> str:
    f = Fernet(encryption_key)
    return f.encrypt(password.encode()).decode()

def decrypt_password(encrypted_password: str, encryption_key: bytes) -> str:
    f = Fernet(encryption_key)
    return f.decrypt(encrypted_password.encode()).decode()

app = FastAPI(title="LockInPass API")
api_router = APIRouter(prefix="/api")

# Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    email: str
    name: str
    created_at: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class PasswordEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    title: str
    username: str
    password: str  # encrypted
    website: Optional[str] = None
    category: str = "general"
    notes: Optional[str] = None
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

class PasswordEntryCreate(BaseModel):
    title: str
    username: str
    password: str
    website: Optional[str] = None
    category: str = "general"
    notes: Optional[str] = None

class PasswordEntryUpdate(BaseModel):
    title: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    website: Optional[str] = None
    category: Optional[str] = None
    notes: Optional[str] = None

class PasswordEntryResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    username: str
    password: str  # decrypted for response
    website: Optional[str]
    category: str
    notes: Optional[str]
    created_at: str
    updated_at: str

class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

class CategoryCount(BaseModel):
    category: str
    count: int

class DashboardStats(BaseModel):
    total_passwords: int
    categories: List[CategoryCount]
    recent_entries: List[PasswordEntryResponse]
    security_score: int

# Helper functions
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
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Auth routes
@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    # Check if user exists
    existing = await db.users.find_one({"email": user_data.email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user_id = str(uuid.uuid4())
    salt = secrets.token_hex(16)
    hashed_password = pwd_context.hash(user_data.password)
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "name": user_data.name,
        "password": hashed_password,
        "salt": salt,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(user)
    
    # Create token
    access_token = create_access_token({"sub": user_id, "salt": salt})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user_id,
            email=user_data.email,
            name=user_data.name,
            created_at=user["created_at"]
        )
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if not user or not pwd_context.verify(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    access_token = create_access_token({"sub": user["id"], "salt": user["salt"]})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=user["id"],
            email=user["email"],
            name=user["name"],
            created_at=user["created_at"]
        )
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    return UserResponse(
        id=current_user["id"],
        email=current_user["email"],
        name=current_user["name"],
        created_at=current_user["created_at"]
    )

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest, background_tasks: BackgroundTasks):
    user = await db.users.find_one({"email": request.email}, {"_id": 0})
    
    # Always return success to prevent email enumeration
    if user:
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(hours=1)
        
        await db.password_resets.insert_one({
            "id": str(uuid.uuid4()),
            "user_id": user["id"],
            "token": reset_token,
            "expires_at": expires.isoformat(),
            "used": False
        })
        
        # In production, send email here via SendGrid
        # For now, we'll log the token (remove in production)
        logging.info(f"Password reset token for {request.email}: {reset_token}")
        
        # TODO: Send email with SendGrid
        # send_reset_email(request.email, reset_token)
    
    return {"message": "If an account with that email exists, a password reset link has been sent."}

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    # Find valid reset token
    reset = await db.password_resets.find_one({
        "token": request.token,
        "used": False
    }, {"_id": 0})
    
    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")
    
    # Check expiration
    expires_at = datetime.fromisoformat(reset["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    # Update password
    new_salt = secrets.token_hex(16)
    hashed_password = pwd_context.hash(request.new_password)
    
    await db.users.update_one(
        {"id": reset["user_id"]},
        {"$set": {"password": hashed_password, "salt": new_salt}}
    )
    
    # Mark token as used
    await db.password_resets.update_one(
        {"token": request.token},
        {"$set": {"used": True}}
    )
    
    return {"message": "Password has been reset successfully"}

# Password vault routes
@api_router.post("/passwords", response_model=PasswordEntryResponse)
async def create_password(
    entry: PasswordEntryCreate,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("sub")
    salt = payload.get("salt")
    
    if not user_id or not salt:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Encrypt password
    encryption_key = get_encryption_key(token, salt)
    encrypted_password = encrypt_password(entry.password, encryption_key)
    
    password_entry = PasswordEntry(
        user_id=user_id,
        title=entry.title,
        username=entry.username,
        password=encrypted_password,
        website=entry.website,
        category=entry.category,
        notes=entry.notes
    )
    
    await db.passwords.insert_one(password_entry.model_dump())
    
    return PasswordEntryResponse(
        id=password_entry.id,
        title=password_entry.title,
        username=password_entry.username,
        password=entry.password,  # Return decrypted for immediate use
        website=password_entry.website,
        category=password_entry.category,
        notes=password_entry.notes,
        created_at=password_entry.created_at,
        updated_at=password_entry.updated_at
    )

@api_router.get("/passwords", response_model=List[PasswordEntryResponse])
async def get_passwords(
    category: Optional[str] = None,
    search: Optional[str] = None,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("sub")
    salt = payload.get("salt")
    
    if not user_id or not salt:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    # Build query
    query = {"user_id": user_id}
    if category and category != "all":
        query["category"] = category
    
    entries = await db.passwords.find(query, {"_id": 0}).to_list(1000)
    
    # Decrypt passwords
    encryption_key = get_encryption_key(token, salt)
    result = []
    
    for entry in entries:
        try:
            decrypted_password = decrypt_password(entry["password"], encryption_key)
        except Exception:
            decrypted_password = "[Unable to decrypt]"
        
        # Apply search filter
        if search:
            search_lower = search.lower()
            if not (search_lower in entry["title"].lower() or 
                    search_lower in entry["username"].lower() or
                    (entry.get("website") and search_lower in entry["website"].lower())):
                continue
        
        result.append(PasswordEntryResponse(
            id=entry["id"],
            title=entry["title"],
            username=entry["username"],
            password=decrypted_password,
            website=entry.get("website"),
            category=entry["category"],
            notes=entry.get("notes"),
            created_at=entry["created_at"],
            updated_at=entry["updated_at"]
        ))
    
    return result

@api_router.get("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def get_password(
    password_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("sub")
    salt = payload.get("salt")
    
    entry = await db.passwords.find_one({"id": password_id, "user_id": user_id}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    
    encryption_key = get_encryption_key(token, salt)
    decrypted_password = decrypt_password(entry["password"], encryption_key)
    
    return PasswordEntryResponse(
        id=entry["id"],
        title=entry["title"],
        username=entry["username"],
        password=decrypted_password,
        website=entry.get("website"),
        category=entry["category"],
        notes=entry.get("notes"),
        created_at=entry["created_at"],
        updated_at=entry["updated_at"]
    )

@api_router.put("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def update_password(
    password_id: str,
    update_data: PasswordEntryUpdate,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("sub")
    salt = payload.get("salt")
    
    entry = await db.passwords.find_one({"id": password_id, "user_id": user_id}, {"_id": 0})
    if not entry:
        raise HTTPException(status_code=404, detail="Password not found")
    
    # Build update
    update_dict = {k: v for k, v in update_data.model_dump().items() if v is not None}
    
    # Encrypt new password if provided
    if "password" in update_dict:
        encryption_key = get_encryption_key(token, salt)
        update_dict["password"] = encrypt_password(update_dict["password"], encryption_key)
    
    update_dict["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.passwords.update_one(
        {"id": password_id, "user_id": user_id},
        {"$set": update_dict}
    )
    
    # Fetch updated entry
    updated_entry = await db.passwords.find_one({"id": password_id}, {"_id": 0})
    encryption_key = get_encryption_key(token, salt)
    decrypted_password = decrypt_password(updated_entry["password"], encryption_key)
    
    return PasswordEntryResponse(
        id=updated_entry["id"],
        title=updated_entry["title"],
        username=updated_entry["username"],
        password=decrypted_password,
        website=updated_entry.get("website"),
        category=updated_entry["category"],
        notes=updated_entry.get("notes"),
        created_at=updated_entry["created_at"],
        updated_at=updated_entry["updated_at"]
    )

@api_router.delete("/passwords/{password_id}")
async def delete_password(
    password_id: str,
    current_user: dict = Depends(get_current_user)
):
    result = await db.passwords.delete_one({"id": password_id, "user_id": current_user["id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Password not found")
    return {"message": "Password deleted successfully"}

# Dashboard stats
@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token = credentials.credentials
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("sub")
    salt = payload.get("salt")
    
    # Get all passwords
    entries = await db.passwords.find({"user_id": user_id}, {"_id": 0}).to_list(1000)
    
    # Calculate category counts
    category_counts = {}
    for entry in entries:
        cat = entry["category"]
        category_counts[cat] = category_counts.get(cat, 0) + 1
    
    categories = [CategoryCount(category=k, count=v) for k, v in category_counts.items()]
    
    # Get recent entries (last 5)
    encryption_key = get_encryption_key(token, salt)
    recent = sorted(entries, key=lambda x: x["created_at"], reverse=True)[:5]
    recent_entries = []
    for entry in recent:
        try:
            decrypted_password = decrypt_password(entry["password"], encryption_key)
        except Exception:
            decrypted_password = "[Unable to decrypt]"
        recent_entries.append(PasswordEntryResponse(
            id=entry["id"],
            title=entry["title"],
            username=entry["username"],
            password=decrypted_password,
            website=entry.get("website"),
            category=entry["category"],
            notes=entry.get("notes"),
            created_at=entry["created_at"],
            updated_at=entry["updated_at"]
        ))
    
    # Calculate security score (simple heuristic)
    total = len(entries)
    if total == 0:
        security_score = 100
    else:
        # Check for password variety, length, etc.
        unique_passwords = len(set(e["password"] for e in entries))
        diversity_score = min(100, (unique_passwords / total) * 100)
        security_score = int(diversity_score)
    
    return DashboardStats(
        total_passwords=total,
        categories=categories,
        recent_entries=recent_entries,
        security_score=security_score
    )

# Categories
@api_router.get("/categories")
async def get_categories(current_user: dict = Depends(get_current_user)):
    # Get unique categories for user
    entries = await db.passwords.find({"user_id": current_user["id"]}, {"_id": 0, "category": 1}).to_list(1000)
    categories = list(set(e["category"] for e in entries))
    
    # Add default categories
    default_categories = ["general", "social", "finance", "work", "shopping", "entertainment"]
    all_categories = list(set(categories + default_categories))
    
    return {"categories": sorted(all_categories)}

# Password generator
@api_router.post("/generate-password")
async def generate_password(
    length: int = 16,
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
    
    # Calculate strength
    strength = 0
    if include_lowercase:
        strength += 1
    if include_uppercase:
        strength += 1
    if include_numbers:
        strength += 1
    if include_symbols:
        strength += 1
    if length >= 12:
        strength += 1
    if length >= 16:
        strength += 1
    
    strength_label = ["Very Weak", "Weak", "Fair", "Good", "Strong", "Very Strong"][min(strength, 5)]
    
    return {
        "password": password,
        "strength": strength,
        "strength_label": strength_label,
        "length": length
    }

@api_router.get("/")
async def root():
    return {"message": "LockInPass API is running"}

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

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
