"""
LockInPass API Tests - Server-side Encryption Architecture
Tests: Auth, Passwords CRUD, Folders CRUD, Dashboard, 2FA, Password Generator
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials
TEST_EMAIL = f"test_{uuid.uuid4().hex[:8]}@lockinpass.com"
TEST_PASSWORD = "TestSecure123!"
TEST_NAME = "Test User"


class TestHealthAndRoot:
    """Basic API health checks"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "LockInPass" in data["message"]
        print(f"✓ API root working: {data}")


class TestUserRegistration:
    """User registration flow tests"""
    
    def test_register_new_user(self):
        """Test user registration with valid data"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        assert data["user"]["name"] == TEST_NAME
        assert "id" in data["user"]
        print(f"✓ User registered: {data['user']['email']}")
        
        # Store token for later tests
        pytest.test_token = data["access_token"]
        pytest.test_user_id = data["user"]["id"]
    
    def test_register_duplicate_email(self):
        """Test registration with existing email fails"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        assert response.status_code == 400
        data = response.json()
        assert "detail" in data
        print(f"✓ Duplicate email rejected: {data['detail']}")


class TestUserLogin:
    """User login flow tests"""
    
    def test_login_valid_credentials(self):
        """Test login with valid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        assert data["requires_2fa"] == False
        print(f"✓ Login successful: {data['user']['email']}")
        
        # Update token
        pytest.test_token = data["access_token"]
    
    def test_login_invalid_password(self):
        """Test login with wrong password fails"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": "WrongPassword123!"
        })
        assert response.status_code == 401
        data = response.json()
        assert "detail" in data
        print(f"✓ Invalid password rejected: {data['detail']}")
    
    def test_login_nonexistent_user(self):
        """Test login with non-existent email fails"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "nonexistent@test.com",
            "password": TEST_PASSWORD
        })
        assert response.status_code == 401
        print("✓ Non-existent user rejected")


class TestAuthenticatedEndpoints:
    """Tests requiring authentication"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        if not hasattr(pytest, 'test_token'):
            # Login to get token
            response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": f"test_{uuid.uuid4().hex[:8]}@lockinpass.com",
                "password": TEST_PASSWORD,
                "name": TEST_NAME
            })
            if response.status_code == 200:
                pytest.test_token = response.json()["access_token"]
        
        self.headers = {"Authorization": f"Bearer {pytest.test_token}"}
    
    def test_get_me(self):
        """Test get current user endpoint"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert "email" in data
        assert "name" in data
        assert "id" in data
        print(f"✓ Get me successful: {data['email']}")
    
    def test_unauthorized_access(self):
        """Test endpoints without auth token"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401
        print("✓ Unauthorized access rejected")


class TestPasswordsCRUD:
    """Password CRUD operations with server-side encryption"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        if not hasattr(pytest, 'test_token'):
            response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": f"test_{uuid.uuid4().hex[:8]}@lockinpass.com",
                "password": TEST_PASSWORD,
                "name": TEST_NAME
            })
            if response.status_code == 200:
                pytest.test_token = response.json()["access_token"]
        
        self.headers = {"Authorization": f"Bearer {pytest.test_token}"}
    
    def test_create_password_entry(self):
        """Test creating a password entry - sends plaintext, server encrypts"""
        test_password = "MySecretPassword123!"
        response = requests.post(f"{BASE_URL}/api/passwords", headers=self.headers, json={
            "title": "TEST_Gmail Account",
            "url": "https://gmail.com",
            "username": "testuser@gmail.com",
            "password": test_password,  # Plaintext - server encrypts
            "notes": "Test account",
            "auto_rotate": True
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "id" in data
        assert data["title"] == "TEST_Gmail Account"
        assert data["url"] == "https://gmail.com"
        assert data["username"] == "testuser@gmail.com"
        assert data["password"] == test_password  # Server returns decrypted
        assert data["auto_rotate"] == True
        assert data["auto_rotate_supported"] == True  # Gmail is supported
        assert "rotation_status" in data
        assert "created_at" in data
        
        print(f"✓ Password created: {data['title']}")
        pytest.test_password_id = data["id"]
        pytest.test_password_value = test_password
    
    def test_get_all_passwords(self):
        """Test getting all passwords - returns decrypted"""
        response = requests.get(f"{BASE_URL}/api/passwords", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        
        if len(data) > 0:
            entry = data[0]
            assert "id" in entry
            assert "title" in entry
            assert "password" in entry  # Should be decrypted
            assert entry["password"] != ""  # Not empty
            print(f"✓ Got {len(data)} passwords, first: {entry['title']}")
    
    def test_get_single_password(self):
        """Test getting a single password by ID"""
        if not hasattr(pytest, 'test_password_id'):
            pytest.skip("No password ID available")
        
        response = requests.get(f"{BASE_URL}/api/passwords/{pytest.test_password_id}", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert data["id"] == pytest.test_password_id
        assert data["password"] == pytest.test_password_value  # Decrypted
        print(f"✓ Got password: {data['title']}")
    
    def test_update_password_entry(self):
        """Test updating a password entry"""
        if not hasattr(pytest, 'test_password_id'):
            pytest.skip("No password ID available")
        
        new_password = "UpdatedPassword456!"
        response = requests.put(f"{BASE_URL}/api/passwords/{pytest.test_password_id}", 
                               headers=self.headers, json={
            "title": "TEST_Gmail Account Updated",
            "password": new_password
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["title"] == "TEST_Gmail Account Updated"
        assert data["password"] == new_password  # Updated and decrypted
        print(f"✓ Password updated: {data['title']}")
        
        # Verify persistence with GET
        get_response = requests.get(f"{BASE_URL}/api/passwords/{pytest.test_password_id}", headers=self.headers)
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["password"] == new_password
        print("✓ Password update persisted")
    
    def test_search_passwords(self):
        """Test password search functionality"""
        response = requests.get(f"{BASE_URL}/api/passwords?search=Gmail", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Search returned {len(data)} results")
    
    def test_delete_password_entry(self):
        """Test deleting a password entry"""
        # Create a password to delete
        create_response = requests.post(f"{BASE_URL}/api/passwords", headers=self.headers, json={
            "title": "TEST_ToDelete",
            "url": "https://example.com",
            "username": "delete@test.com",
            "password": "DeleteMe123!",
            "auto_rotate": False
        })
        assert create_response.status_code == 200
        delete_id = create_response.json()["id"]
        
        # Delete it
        delete_response = requests.delete(f"{BASE_URL}/api/passwords/{delete_id}", headers=self.headers)
        assert delete_response.status_code == 200
        
        # Verify deletion
        get_response = requests.get(f"{BASE_URL}/api/passwords/{delete_id}", headers=self.headers)
        assert get_response.status_code == 404
        print("✓ Password deleted and verified")


class TestFoldersCRUD:
    """Folder CRUD operations"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        if not hasattr(pytest, 'test_token'):
            response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": f"test_{uuid.uuid4().hex[:8]}@lockinpass.com",
                "password": TEST_PASSWORD,
                "name": TEST_NAME
            })
            if response.status_code == 200:
                pytest.test_token = response.json()["access_token"]
        
        self.headers = {"Authorization": f"Bearer {pytest.test_token}"}
    
    def test_create_folder(self):
        """Test creating a folder"""
        response = requests.post(f"{BASE_URL}/api/folders", headers=self.headers, json={
            "name": "TEST_Work Accounts",
            "rotation_days": 30,
            "icon": "briefcase"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert "id" in data
        assert data["name"] == "TEST_Work Accounts"
        assert data["rotation_days"] == 30
        assert data["icon"] == "briefcase"
        print(f"✓ Folder created: {data['name']}")
        pytest.test_folder_id = data["id"]
    
    def test_get_all_folders(self):
        """Test getting all folders"""
        response = requests.get(f"{BASE_URL}/api/folders", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} folders")
    
    def test_update_folder(self):
        """Test updating a folder"""
        if not hasattr(pytest, 'test_folder_id'):
            pytest.skip("No folder ID available")
        
        response = requests.put(f"{BASE_URL}/api/folders/{pytest.test_folder_id}", 
                               headers=self.headers, json={
            "name": "TEST_Work Accounts Updated",
            "rotation_days": 60
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["name"] == "TEST_Work Accounts Updated"
        assert data["rotation_days"] == 60
        print(f"✓ Folder updated: {data['name']}")
    
    def test_delete_folder(self):
        """Test deleting a folder"""
        # Create a folder to delete
        create_response = requests.post(f"{BASE_URL}/api/folders", headers=self.headers, json={
            "name": "TEST_ToDeleteFolder",
            "rotation_days": 30
        })
        assert create_response.status_code == 200
        delete_id = create_response.json()["id"]
        
        # Delete it
        delete_response = requests.delete(f"{BASE_URL}/api/folders/{delete_id}", headers=self.headers)
        assert delete_response.status_code == 200
        print("✓ Folder deleted")


class TestDashboard:
    """Dashboard statistics tests"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        if not hasattr(pytest, 'test_token'):
            response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": f"test_{uuid.uuid4().hex[:8]}@lockinpass.com",
                "password": TEST_PASSWORD,
                "name": TEST_NAME
            })
            if response.status_code == 200:
                pytest.test_token = response.json()["access_token"]
        
        self.headers = {"Authorization": f"Bearer {pytest.test_token}"}
    
    def test_get_dashboard_stats(self):
        """Test getting dashboard statistics"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        # Verify all expected fields
        assert "total_passwords" in data
        assert "total_folders" in data
        assert "passwords_rotated_this_month" in data
        assert "pending_rotations" in data
        assert "failed_rotations" in data
        assert "security_score" in data
        assert "supported_sites_count" in data
        
        assert isinstance(data["total_passwords"], int)
        assert isinstance(data["security_score"], int)
        print(f"✓ Dashboard stats: {data['total_passwords']} passwords, score: {data['security_score']}")


class TestPasswordGenerator:
    """Password generator tests"""
    
    def test_generate_default_password(self):
        """Test generating password with default options"""
        response = requests.post(f"{BASE_URL}/api/generate-password")
        assert response.status_code == 200
        data = response.json()
        
        assert "password" in data
        assert "strength" in data
        assert "strength_label" in data
        assert "length" in data
        assert len(data["password"]) == 20  # Default length
        print(f"✓ Generated password: {data['password'][:5]}... (strength: {data['strength_label']})")
    
    def test_generate_custom_password(self):
        """Test generating password with custom options"""
        response = requests.post(f"{BASE_URL}/api/generate-password", params={
            "length": 32,
            "include_uppercase": True,
            "include_lowercase": True,
            "include_numbers": True,
            "include_symbols": True
        })
        assert response.status_code == 200
        data = response.json()
        
        assert len(data["password"]) == 32
        assert data["strength"] >= 4  # Should be strong
        print(f"✓ Generated custom password: {data['password'][:5]}... (length: {data['length']})")


class Test2FASetup:
    """2FA setup flow tests"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        # Create a fresh user for 2FA tests
        self.test_email = f"test_2fa_{uuid.uuid4().hex[:8]}@lockinpass.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": self.test_email,
            "password": TEST_PASSWORD,
            "name": "2FA Test User"
        })
        if response.status_code == 200:
            self.token = response.json()["access_token"]
        else:
            pytest.skip("Could not create test user for 2FA")
        
        self.headers = {"Authorization": f"Bearer {self.token}"}
    
    def test_setup_2fa_generates_qr(self):
        """Test 2FA setup generates QR code and secret"""
        response = requests.post(f"{BASE_URL}/api/auth/setup-2fa", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "secret" in data
        assert "qr_code" in data
        assert "backup_codes" in data
        assert data["qr_code"].startswith("data:image/png;base64,")
        assert len(data["backup_codes"]) == 10
        print(f"✓ 2FA setup: secret generated, QR code created, {len(data['backup_codes'])} backup codes")


class TestSupportedSites:
    """Supported sites endpoint tests"""
    
    def test_get_supported_sites(self):
        """Test getting list of supported sites for auto-rotation"""
        response = requests.get(f"{BASE_URL}/api/supported-sites")
        assert response.status_code == 200
        data = response.json()
        
        assert "sites" in data
        assert "count" in data
        assert isinstance(data["sites"], list)
        assert len(data["sites"]) > 0
        assert "google.com" in data["sites"]
        assert "github.com" in data["sites"]
        print(f"✓ Supported sites: {data['count']} sites available")


class TestNotificationSettings:
    """Notification settings tests"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        if not hasattr(pytest, 'test_token'):
            response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": f"test_{uuid.uuid4().hex[:8]}@lockinpass.com",
                "password": TEST_PASSWORD,
                "name": TEST_NAME
            })
            if response.status_code == 200:
                pytest.test_token = response.json()["access_token"]
        
        self.headers = {"Authorization": f"Bearer {pytest.test_token}"}
    
    def test_get_notification_settings(self):
        """Test getting notification settings"""
        response = requests.get(f"{BASE_URL}/api/settings/notifications", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        
        assert "email_on_rotation_success" in data
        assert "email_on_rotation_failure" in data
        assert "email_on_manual_required" in data
        print(f"✓ Notification settings retrieved")
    
    def test_update_notification_settings(self):
        """Test updating notification settings"""
        response = requests.put(f"{BASE_URL}/api/settings/notifications", headers=self.headers, json={
            "email_on_rotation_success": False,
            "email_on_rotation_failure": True,
            "email_on_manual_required": True
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["email_on_rotation_success"] == False
        print("✓ Notification settings updated")


class TestRotationLogs:
    """Rotation logs tests"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        if not hasattr(pytest, 'test_token'):
            response = requests.post(f"{BASE_URL}/api/auth/register", json={
                "email": f"test_{uuid.uuid4().hex[:8]}@lockinpass.com",
                "password": TEST_PASSWORD,
                "name": TEST_NAME
            })
            if response.status_code == 200:
                pytest.test_token = response.json()["access_token"]
        
        self.headers = {"Authorization": f"Bearer {pytest.test_token}"}
    
    def test_get_all_rotation_logs(self):
        """Test getting all rotation logs"""
        response = requests.get(f"{BASE_URL}/api/rotation-logs", headers=self.headers)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Got {len(data)} rotation logs")


class TestForgotPassword:
    """Forgot password flow tests"""
    
    def test_forgot_password_existing_email(self):
        """Test forgot password with existing email"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": TEST_EMAIL
        })
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ Forgot password: {data['message']}")
    
    def test_forgot_password_nonexistent_email(self):
        """Test forgot password with non-existent email (should not reveal)"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": "nonexistent@test.com"
        })
        # Should return 200 to not reveal if email exists
        assert response.status_code == 200
        print("✓ Forgot password doesn't reveal email existence")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
