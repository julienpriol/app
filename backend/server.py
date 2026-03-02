from fastapi import FastAPI, APIRouter, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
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
import aiomysql
from contextlib import asynccontextmanager
import json

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# ============ SECURITY CHECK ============
is_production = os.environ.get('ENVIRONMENT', '').lower() == 'production'
jwt_secret = os.environ.get('JWT_SECRET')
encryption_key = os.environ.get('ENCRYPTION_KEY')

if is_production:
    if not jwt_secret or not encryption_key:
        logging.critical("PRODUCTION MODE: Missing critical secrets. Exiting.")
        raise SystemExit(1)
else:
    if not jwt_secret:
        jwt_secret = secrets.token_hex(32)
        logging.warning(f"DEV MODE: Generated JWT_SECRET")
    if not encryption_key:
        encryption_key = Fernet.generate_key().decode()
        logging.warning(f"DEV MODE: Generated ENCRYPTION_KEY")

# ============ JWT CONFIGURATION ============
SECRET_KEY = jwt_secret
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24

# ============ ENCRYPTION ============
ENCRYPTION_KEY = encryption_key
fernet = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer(auto_error=False)

# ============ MySQL Connection Pool ============
pool = None

async def get_pool():
    global pool
    if pool is None:
        pool = await aiomysql.create_pool(
            host=os.environ.get('MYSQL_HOST', 'localhost'),
            port=int(os.environ.get('MYSQL_PORT', 3306)),
            user=os.environ.get('MYSQL_USER', 'root'),
            password=os.environ.get('MYSQL_PASSWORD', ''),
            db=os.environ.get('MYSQL_DATABASE', 'lockpass'),
            autocommit=True,
            minsize=1,
            maxsize=10
        )
    return pool

async def execute_query(query: str, params: tuple = None, fetch: str = None):
    """Execute a MySQL query"""
    p = await get_pool()
    async with p.acquire() as conn:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(query, params)
            if fetch == "one":
                return await cur.fetchone()
            elif fetch == "all":
                return await cur.fetchall()
            return cur.lastrowid

# ============ SUPPORTED SITES ============
SUPPORTED_SITES = [
    'google.com', 'gmail.com', 'facebook.com', 'twitter.com', 'x.com',
    'instagram.com', 'linkedin.com', 'github.com', 'amazon.com',
    'netflix.com', 'spotify.com', 'dropbox.com', 'microsoft.com',
    'outlook.com', 'yahoo.com', 'apple.com', 'icloud.com'
]

def encrypt_password(plain_password: str) -> str:
    return fernet.encrypt(plain_password.encode()).decode()

def decrypt_password(encrypted_password: str) -> str:
    try:
        return fernet.decrypt(encrypted_password.encode()).decode()
    except Exception:
        return "[Decryption failed]"

def get_site_domain(url: str) -> str:
    url = url.lower().replace('https://', '').replace('http://', '').replace('www.', '')
    return url.split('/')[0]

def is_site_supported(url: str) -> bool:
    domain = get_site_domain(url)
    return any(site in domain for site in SUPPORTED_SITES)

def generate_secure_password(length: int = 20) -> str:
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

class PasswordEntryCreate(BaseModel):
    title: str
    url: str
    username: str
    password: str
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
    password: str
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
        user = await execute_query("SELECT * FROM users WHERE id = %s", (user_id,), fetch="one")
        if user is None:
            raise HTTPException(status_code=401, detail="User not found")
        if user.get("totp_secret") and not twofa_verified:
            raise HTTPException(status_code=403, detail="2FA verification required")
        return user
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def generate_backup_codes(count: int = 10) -> List[str]:
    return [secrets.token_hex(4).upper() for _ in range(count)]

# ============== DATABASE INIT ==============

async def init_database():
    """Create tables if they don't exist"""
    queries = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id VARCHAR(36) PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            name VARCHAR(255) NOT NULL,
            password VARCHAR(255) NOT NULL,
            totp_secret VARCHAR(255),
            backup_codes TEXT,
            pending_totp_secret VARCHAR(255),
            pending_backup_codes TEXT,
            notification_settings TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS folders (
            id VARCHAR(36) PRIMARY KEY,
            user_id VARCHAR(36) NOT NULL,
            name VARCHAR(255) NOT NULL,
            rotation_days INT DEFAULT 30,
            icon VARCHAR(50) DEFAULT 'folder',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS passwords (
            id VARCHAR(36) PRIMARY KEY,
            user_id VARCHAR(36) NOT NULL,
            title VARCHAR(255) NOT NULL,
            url VARCHAR(500),
            username VARCHAR(255) NOT NULL,
            encrypted_password TEXT NOT NULL,
            folder_id VARCHAR(36),
            rotation_days INT DEFAULT 30,
            auto_rotate BOOLEAN DEFAULT TRUE,
            auto_rotate_supported BOOLEAN DEFAULT FALSE,
            notes TEXT,
            last_rotated DATETIME,
            next_rotation DATETIME,
            rotation_status VARCHAR(50) DEFAULT 'pending',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (folder_id) REFERENCES folders(id) ON DELETE SET NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS rotation_logs (
            id VARCHAR(36) PRIMARY KEY,
            password_id VARCHAR(36) NOT NULL,
            user_id VARCHAR(36) NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            status VARCHAR(50) NOT NULL,
            method VARCHAR(50),
            message TEXT,
            old_password_hint VARCHAR(50),
            new_password_hint VARCHAR(50)
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS password_resets (
            id VARCHAR(36) PRIMARY KEY,
            user_id VARCHAR(36) NOT NULL,
            token VARCHAR(255) NOT NULL,
            expires_at DATETIME NOT NULL,
            used BOOLEAN DEFAULT FALSE
        )
        """
    ]
    for q in queries:
        try:
            await execute_query(q)
        except Exception as e:
            logging.error(f"Error creating table: {e}")

# ============== LIFESPAN ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_database()
    logging.info("Database initialized")
    yield
    global pool
    if pool:
        pool.close()
        await pool.wait_closed()

app = FastAPI(title="LockInPass API - MySQL Version", lifespan=lifespan)
api_router = APIRouter(prefix="/api")

# ============== AUTH ROUTES ==============

@api_router.post("/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    existing = await execute_query("SELECT id FROM users WHERE email = %s", (user_data.email,), fetch="one")
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_password = pwd_context.hash(user_data.password)
    now = datetime.now(timezone.utc).isoformat()
    
    notification_settings = json.dumps({
        "email_on_rotation_success": True,
        "email_on_rotation_failure": True,
        "email_on_manual_required": True
    })
    
    await execute_query(
        """INSERT INTO users (id, email, name, password, notification_settings, created_at) 
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (user_id, user_data.email, user_data.name, hashed_password, notification_settings, now)
    )
    
    access_token = create_access_token({"sub": user_id, "2fa_verified": True})
    
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(id=user_id, email=user_data.email, name=user_data.name, created_at=now, has_2fa=False),
        requires_2fa=False
    )

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(user_data: UserLogin):
    user = await execute_query("SELECT * FROM users WHERE email = %s", (user_data.email,), fetch="one")
    if not user or not pwd_context.verify(user_data.password, user["password"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    has_2fa = bool(user.get("totp_secret"))
    created_at = user["created_at"].isoformat() if isinstance(user["created_at"], datetime) else str(user["created_at"])
    
    if has_2fa:
        if not user_data.totp_code:
            temp_token = create_access_token({"sub": user["id"], "2fa_verified": False, "temp": True}, timedelta(minutes=5))
            return TokenResponse(
                access_token=temp_token,
                user=UserResponse(id=user["id"], email=user["email"], name=user["name"], created_at=created_at, has_2fa=True),
                requires_2fa=True
            )
        
        totp = pyotp.TOTP(user["totp_secret"])
        backup_codes = json.loads(user.get("backup_codes") or "[]")
        if not totp.verify(user_data.totp_code):
            if user_data.totp_code.upper() not in backup_codes:
                raise HTTPException(status_code=401, detail="Invalid 2FA code")
            backup_codes.remove(user_data.totp_code.upper())
            await execute_query("UPDATE users SET backup_codes = %s WHERE id = %s", (json.dumps(backup_codes), user["id"]))
    
    access_token = create_access_token({"sub": user["id"], "2fa_verified": True})
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(id=user["id"], email=user["email"], name=user["name"], created_at=created_at, has_2fa=has_2fa),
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
    
    user = await execute_query("SELECT * FROM users WHERE id = %s", (user_id,), fetch="one")
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    totp = pyotp.TOTP(user["totp_secret"])
    backup_codes = json.loads(user.get("backup_codes") or "[]")
    if not totp.verify(request.totp_code):
        if request.totp_code.upper() not in backup_codes:
            raise HTTPException(status_code=401, detail="Invalid 2FA code")
        backup_codes.remove(request.totp_code.upper())
        await execute_query("UPDATE users SET backup_codes = %s WHERE id = %s", (json.dumps(backup_codes), user["id"]))
    
    created_at = user["created_at"].isoformat() if isinstance(user["created_at"], datetime) else str(user["created_at"])
    access_token = create_access_token({"sub": user_id, "2fa_verified": True})
    return TokenResponse(
        access_token=access_token,
        user=UserResponse(id=user["id"], email=user["email"], name=user["name"], created_at=created_at, has_2fa=True),
        requires_2fa=False
    )

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(current_user: dict = Depends(get_current_user)):
    created_at = current_user["created_at"].isoformat() if isinstance(current_user["created_at"], datetime) else str(current_user["created_at"])
    return UserResponse(
        id=current_user["id"], email=current_user["email"], name=current_user["name"],
        created_at=created_at, has_2fa=bool(current_user.get("totp_secret"))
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
    
    await execute_query(
        "UPDATE users SET pending_totp_secret = %s, pending_backup_codes = %s WHERE id = %s",
        (secret, json.dumps(backup_codes), current_user["id"])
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
    
    pending_backup = current_user.get("pending_backup_codes") or "[]"
    await execute_query(
        """UPDATE users SET totp_secret = %s, backup_codes = %s, 
           pending_totp_secret = NULL, pending_backup_codes = NULL WHERE id = %s""",
        (pending_secret, pending_backup, current_user["id"])
    )
    return {"message": "2FA enabled successfully"}

@api_router.post("/auth/disable-2fa")
async def disable_2fa(request: Verify2FARequest, current_user: dict = Depends(get_current_user)):
    if not current_user.get("totp_secret"):
        raise HTTPException(status_code=400, detail="2FA not enabled")
    
    totp = pyotp.TOTP(current_user["totp_secret"])
    if not totp.verify(request.totp_code):
        raise HTTPException(status_code=401, detail="Invalid code")
    
    await execute_query("UPDATE users SET totp_secret = NULL, backup_codes = NULL WHERE id = %s", (current_user["id"],))
    return {"message": "2FA disabled"}

@api_router.post("/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    user = await execute_query("SELECT * FROM users WHERE email = %s", (request.email,), fetch="one")
    if user:
        reset_token = secrets.token_urlsafe(32)
        expires = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        await execute_query(
            "INSERT INTO password_resets (id, user_id, token, expires_at) VALUES (%s, %s, %s, %s)",
            (str(uuid.uuid4()), user["id"], reset_token, expires)
        )
        logging.info(f"Reset token for {request.email}: {reset_token}")
    return {"message": "If account exists, reset link sent"}

@api_router.post("/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    reset = await execute_query(
        "SELECT * FROM password_resets WHERE token = %s AND used = FALSE", 
        (request.token,), fetch="one"
    )
    if not reset:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    
    expires_at = reset["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if datetime.now(timezone.utc) > expires_at.replace(tzinfo=timezone.utc):
        raise HTTPException(status_code=400, detail="Token expired")
    
    await execute_query("UPDATE users SET password = %s WHERE id = %s", (pwd_context.hash(request.new_password), reset["user_id"]))
    await execute_query("UPDATE password_resets SET used = TRUE WHERE token = %s", (request.token,))
    return {"message": "Password reset successfully"}

# ============== FOLDERS ==============

@api_router.post("/folders", response_model=FolderResponse)
async def create_folder(folder: FolderCreate, current_user: dict = Depends(get_current_user)):
    folder_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    await execute_query(
        "INSERT INTO folders (id, user_id, name, rotation_days, icon, created_at) VALUES (%s, %s, %s, %s, %s, %s)",
        (folder_id, current_user["id"], folder.name, folder.rotation_days, folder.icon, now)
    )
    
    return FolderResponse(
        id=folder_id, user_id=current_user["id"], name=folder.name,
        rotation_days=folder.rotation_days, icon=folder.icon, created_at=now
    )

@api_router.get("/folders", response_model=List[FolderResponse])
async def get_folders(current_user: dict = Depends(get_current_user)):
    folders = await execute_query("SELECT * FROM folders WHERE user_id = %s", (current_user["id"],), fetch="all")
    result = []
    for f in folders:
        created_at = f["created_at"].isoformat() if isinstance(f["created_at"], datetime) else str(f["created_at"])
        result.append(FolderResponse(
            id=f["id"], user_id=f["user_id"], name=f["name"],
            rotation_days=f["rotation_days"], icon=f["icon"], created_at=created_at
        ))
    return result

@api_router.put("/folders/{folder_id}", response_model=FolderResponse)
async def update_folder(folder_id: str, update: FolderUpdate, current_user: dict = Depends(get_current_user)):
    updates = []
    params = []
    for k, v in update.model_dump().items():
        if v is not None:
            updates.append(f"{k} = %s")
            params.append(v)
    
    if updates:
        params.extend([folder_id, current_user["id"]])
        await execute_query(f"UPDATE folders SET {', '.join(updates)} WHERE id = %s AND user_id = %s", tuple(params))
    
    folder = await execute_query("SELECT * FROM folders WHERE id = %s", (folder_id,), fetch="one")
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    created_at = folder["created_at"].isoformat() if isinstance(folder["created_at"], datetime) else str(folder["created_at"])
    return FolderResponse(
        id=folder["id"], user_id=folder["user_id"], name=folder["name"],
        rotation_days=folder["rotation_days"], icon=folder["icon"], created_at=created_at
    )

@api_router.delete("/folders/{folder_id}")
async def delete_folder(folder_id: str, current_user: dict = Depends(get_current_user)):
    await execute_query("UPDATE passwords SET folder_id = NULL WHERE folder_id = %s", (folder_id,))
    result = await execute_query("DELETE FROM folders WHERE id = %s AND user_id = %s", (folder_id, current_user["id"]))
    return {"message": "Folder deleted"}

# ============== PASSWORDS ==============

@api_router.post("/passwords", response_model=PasswordEntryResponse)
async def create_password(entry: PasswordEntryCreate, current_user: dict = Depends(get_current_user)):
    rotation_days = entry.rotation_days or 30
    if entry.folder_id:
        folder = await execute_query("SELECT * FROM folders WHERE id = %s AND user_id = %s", (entry.folder_id, current_user["id"]), fetch="one")
        if folder and not entry.rotation_days:
            rotation_days = folder.get("rotation_days", 30)
    
    now = datetime.now(timezone.utc)
    next_rotation = (now + timedelta(days=rotation_days)).isoformat() if entry.auto_rotate else None
    auto_supported = is_site_supported(entry.url)
    
    password_id = str(uuid.uuid4())
    
    await execute_query(
        """INSERT INTO passwords (id, user_id, title, url, username, encrypted_password, folder_id, 
           rotation_days, auto_rotate, auto_rotate_supported, notes, next_rotation, rotation_status, created_at, updated_at)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (password_id, current_user["id"], entry.title, entry.url, entry.username, 
         encrypt_password(entry.password), entry.folder_id, rotation_days, entry.auto_rotate,
         auto_supported, entry.notes, next_rotation, "pending" if entry.auto_rotate else "disabled",
         now.isoformat(), now.isoformat())
    )
    
    return PasswordEntryResponse(
        id=password_id, title=entry.title, url=entry.url, username=entry.username,
        password=entry.password, folder_id=entry.folder_id, rotation_days=rotation_days,
        auto_rotate=entry.auto_rotate, auto_rotate_supported=auto_supported, notes=entry.notes,
        last_rotated=None, next_rotation=next_rotation,
        rotation_status="pending" if entry.auto_rotate else "disabled",
        created_at=now.isoformat(), updated_at=now.isoformat()
    )

@api_router.get("/passwords", response_model=List[PasswordEntryResponse])
async def get_passwords(folder_id: Optional[str] = None, search: Optional[str] = None,
                       current_user: dict = Depends(get_current_user)):
    if folder_id:
        if folder_id == "none":
            entries = await execute_query(
                "SELECT * FROM passwords WHERE user_id = %s AND folder_id IS NULL", 
                (current_user["id"],), fetch="all"
            )
        else:
            entries = await execute_query(
                "SELECT * FROM passwords WHERE user_id = %s AND folder_id = %s", 
                (current_user["id"], folder_id), fetch="all"
            )
    else:
        entries = await execute_query("SELECT * FROM passwords WHERE user_id = %s", (current_user["id"],), fetch="all")
    
    result = []
    for e in entries:
        if search:
            sl = search.lower()
            if not (sl in e["title"].lower() or sl in e["username"].lower() or sl in (e.get("url") or "").lower()):
                continue
        
        created_at = e["created_at"].isoformat() if isinstance(e["created_at"], datetime) else str(e["created_at"])
        updated_at = e["updated_at"].isoformat() if isinstance(e["updated_at"], datetime) else str(e["updated_at"])
        last_rotated = e["last_rotated"].isoformat() if e.get("last_rotated") and isinstance(e["last_rotated"], datetime) else e.get("last_rotated")
        next_rotation = e["next_rotation"].isoformat() if e.get("next_rotation") and isinstance(e["next_rotation"], datetime) else e.get("next_rotation")
        
        result.append(PasswordEntryResponse(
            id=e["id"], title=e["title"], url=e["url"], username=e["username"],
            password=decrypt_password(e["encrypted_password"]),
            folder_id=e.get("folder_id"), rotation_days=e.get("rotation_days", 30),
            auto_rotate=bool(e.get("auto_rotate", True)),
            auto_rotate_supported=bool(e.get("auto_rotate_supported", False)),
            notes=e.get("notes"), last_rotated=last_rotated,
            next_rotation=next_rotation, rotation_status=e.get("rotation_status", "pending"),
            created_at=created_at, updated_at=updated_at
        ))
    
    return result

@api_router.get("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def get_password(password_id: str, current_user: dict = Depends(get_current_user)):
    e = await execute_query("SELECT * FROM passwords WHERE id = %s AND user_id = %s", (password_id, current_user["id"]), fetch="one")
    if not e:
        raise HTTPException(status_code=404, detail="Password not found")
    
    created_at = e["created_at"].isoformat() if isinstance(e["created_at"], datetime) else str(e["created_at"])
    updated_at = e["updated_at"].isoformat() if isinstance(e["updated_at"], datetime) else str(e["updated_at"])
    last_rotated = e["last_rotated"].isoformat() if e.get("last_rotated") and isinstance(e["last_rotated"], datetime) else e.get("last_rotated")
    next_rotation = e["next_rotation"].isoformat() if e.get("next_rotation") and isinstance(e["next_rotation"], datetime) else e.get("next_rotation")
    
    return PasswordEntryResponse(
        id=e["id"], title=e["title"], url=e["url"], username=e["username"],
        password=decrypt_password(e["encrypted_password"]),
        folder_id=e.get("folder_id"), rotation_days=e.get("rotation_days", 30),
        auto_rotate=bool(e.get("auto_rotate", True)),
        auto_rotate_supported=bool(e.get("auto_rotate_supported", False)),
        notes=e.get("notes"), last_rotated=last_rotated,
        next_rotation=next_rotation, rotation_status=e.get("rotation_status", "pending"),
        created_at=created_at, updated_at=updated_at
    )

@api_router.put("/passwords/{password_id}", response_model=PasswordEntryResponse)
async def update_password(password_id: str, update: PasswordEntryUpdate, current_user: dict = Depends(get_current_user)):
    e = await execute_query("SELECT * FROM passwords WHERE id = %s AND user_id = %s", (password_id, current_user["id"]), fetch="one")
    if not e:
        raise HTTPException(status_code=404, detail="Password not found")
    
    updates = []
    params = []
    
    for k, v in update.model_dump().items():
        if v is not None:
            if k == "password":
                updates.append("encrypted_password = %s")
                params.append(encrypt_password(v))
            elif k == "url":
                updates.append("url = %s")
                params.append(v)
                updates.append("auto_rotate_supported = %s")
                params.append(is_site_supported(v))
            else:
                updates.append(f"{k} = %s")
                params.append(v)
    
    updates.append("updated_at = %s")
    params.append(datetime.now(timezone.utc).isoformat())
    
    if updates:
        params.extend([password_id, current_user["id"]])
        await execute_query(f"UPDATE passwords SET {', '.join(updates)} WHERE id = %s AND user_id = %s", tuple(params))
    
    return await get_password(password_id, current_user)

@api_router.delete("/passwords/{password_id}")
async def delete_password(password_id: str, current_user: dict = Depends(get_current_user)):
    await execute_query("DELETE FROM passwords WHERE id = %s AND user_id = %s", (password_id, current_user["id"]))
    return {"message": "Password deleted"}

# ============== DASHBOARD ==============

@api_router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(current_user: dict = Depends(get_current_user)):
    user_id = current_user["id"]
    
    total_passwords = await execute_query("SELECT COUNT(*) as c FROM passwords WHERE user_id = %s", (user_id,), fetch="one")
    total_folders = await execute_query("SELECT COUNT(*) as c FROM folders WHERE user_id = %s", (user_id,), fetch="one")
    
    month_start = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    rotated = await execute_query(
        "SELECT COUNT(*) as c FROM rotation_logs WHERE user_id = %s AND timestamp >= %s AND status = 'success'",
        (user_id, month_start.isoformat()), fetch="one"
    )
    
    pending = await execute_query("SELECT COUNT(*) as c FROM passwords WHERE user_id = %s AND rotation_status = 'pending'", (user_id,), fetch="one")
    failed = await execute_query("SELECT COUNT(*) as c FROM passwords WHERE user_id = %s AND rotation_status IN ('failed', 'manual_required')", (user_id,), fetch="one")
    supported = await execute_query("SELECT COUNT(*) as c FROM passwords WHERE user_id = %s AND auto_rotate_supported = TRUE", (user_id,), fetch="one")
    
    next_pwd = await execute_query(
        "SELECT next_rotation FROM passwords WHERE user_id = %s AND auto_rotate = TRUE AND next_rotation IS NOT NULL ORDER BY next_rotation ASC LIMIT 1",
        (user_id,), fetch="one"
    )
    
    score = 50
    if current_user.get("totp_secret"):
        score += 20
    if (failed.get("c") or 0) == 0:
        score += 20
    if (pending.get("c") or 0) > 0:
        score += 10
    
    next_rotation_date = None
    if next_pwd and next_pwd.get("next_rotation"):
        nr = next_pwd["next_rotation"]
        next_rotation_date = nr.isoformat() if isinstance(nr, datetime) else str(nr)
    
    return DashboardStats(
        total_passwords=total_passwords.get("c") or 0,
        total_folders=total_folders.get("c") or 0,
        passwords_rotated_this_month=rotated.get("c") or 0,
        pending_rotations=pending.get("c") or 0,
        failed_rotations=failed.get("c") or 0,
        security_score=min(100, score),
        next_rotation_date=next_rotation_date,
        supported_sites_count=supported.get("c") or 0
    )

@api_router.get("/rotation-logs", response_model=List[RotationLogResponse])
async def get_all_rotation_logs(current_user: dict = Depends(get_current_user)):
    logs = await execute_query(
        "SELECT * FROM rotation_logs WHERE user_id = %s ORDER BY timestamp DESC LIMIT 100",
        (current_user["id"],), fetch="all"
    )
    result = []
    for log in logs:
        timestamp = log["timestamp"].isoformat() if isinstance(log["timestamp"], datetime) else str(log["timestamp"])
        result.append(RotationLogResponse(
            id=log["id"], password_id=log["password_id"], user_id=log["user_id"],
            timestamp=timestamp, status=log["status"], method=log.get("method") or "",
            message=log.get("message") or "", old_password_hint=log.get("old_password_hint") or "***",
            new_password_hint=log.get("new_password_hint") or "***"
        ))
    return result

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

@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "database": "mysql"}

@api_router.get("/")
async def root():
    return {"message": "LockInPass API - MySQL Version", "version": "3.0"}

app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
