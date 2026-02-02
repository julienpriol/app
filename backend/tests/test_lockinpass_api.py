"""
LockInPass API Tests - Comprehensive Backend Testing
Tests all CRUD operations for passwords, folders, auth, and settings
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://passrotate.preview.emergentagent.com').rstrip('/')

# Test user credentials
TEST_EMAIL = f"test_{uuid.uuid4().hex[:8]}@lockinpass.com"
TEST_PASSWORD = "TestPassword123!"
TEST_NAME = "Test User"

# Store tokens and IDs for tests
test_data = {
    "token": None,
    "user_id": None,
    "password_id": None,
    "folder_id": None
}


class TestAPIRoot:
    """Test API root endpoint"""
    
    def test_api_root(self):
        """Test API root returns correct version"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "LockInPass" in data["message"]
        print(f"PASS: API root returns: {data}")


class TestUserRegistration:
    """Test user registration flow"""
    
    def test_register_new_user(self):
        """Test registering a new user"""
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
        test_data["token"] = data["access_token"]
        test_data["user_id"] = data["user"]["id"]
        print(f"PASS: User registered: {TEST_EMAIL}")
    
    def test_register_duplicate_email(self):
        """Test duplicate email registration is rejected"""
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
            "name": TEST_NAME
        })
        assert response.status_code == 400
        print("PASS: Duplicate email rejected")


class TestUserLogin:
    """Test user login flow"""
    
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
        test_data["token"] = data["access_token"]
        print("PASS: Login successful")
    
    def test_login_invalid_password(self):
        """Test login with invalid password"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": "WrongPassword123!"
        })
        assert response.status_code == 401
        print("PASS: Invalid password rejected")
    
    def test_login_nonexistent_user(self):
        """Test login with non-existent user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "nonexistent@test.com",
            "password": TEST_PASSWORD
        })
        assert response.status_code == 401
        print("PASS: Non-existent user rejected")


class TestAuthenticatedEndpoints:
    """Test authenticated endpoints"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_get_current_user(self):
        """Test getting current user info"""
        response = requests.get(f"{BASE_URL}/api/auth/me", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == TEST_EMAIL
        print(f"PASS: Current user: {data['email']}")
    
    def test_unauthorized_access(self):
        """Test unauthorized access is rejected"""
        response = requests.get(f"{BASE_URL}/api/auth/me")
        assert response.status_code == 401
        print("PASS: Unauthorized access rejected")


class TestFoldersCRUD:
    """Test folders CRUD operations"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_create_folder(self):
        """Test creating a folder"""
        response = requests.post(f"{BASE_URL}/api/folders", 
            headers=self.get_headers(),
            json={
                "name": "TEST_Work Passwords",
                "rotation_days": 30,
                "icon": "work"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "TEST_Work Passwords"
        assert data["rotation_days"] == 30
        test_data["folder_id"] = data["id"]
        print(f"PASS: Folder created: {data['name']}")
    
    def test_get_folders(self):
        """Test getting all folders"""
        response = requests.get(f"{BASE_URL}/api/folders", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Got {len(data)} folders")
    
    def test_update_folder(self):
        """Test updating a folder"""
        response = requests.put(
            f"{BASE_URL}/api/folders/{test_data['folder_id']}", 
            headers=self.get_headers(),
            json={"name": "TEST_Updated Folder", "rotation_days": 60}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "TEST_Updated Folder"
        assert data["rotation_days"] == 60
        print("PASS: Folder updated")


class TestPasswordsCRUD:
    """Test passwords CRUD operations"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_create_password(self):
        """Test creating a password entry"""
        response = requests.post(f"{BASE_URL}/api/passwords", 
            headers=self.get_headers(),
            json={
                "title": "TEST_Gmail Account",
                "url": "https://gmail.com",
                "username": "testuser@gmail.com",
                "password": "SecurePassword123!",
                "folder_id": test_data["folder_id"],
                "auto_rotate": True,
                "notes": "Test password entry"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "TEST_Gmail Account"
        assert data["username"] == "testuser@gmail.com"
        assert data["password"] == "SecurePassword123!"  # Should be decrypted in response
        assert data["auto_rotate_supported"] == True  # Gmail is supported
        test_data["password_id"] = data["id"]
        print(f"PASS: Password created: {data['title']}")
    
    def test_get_passwords(self):
        """Test getting all passwords"""
        response = requests.get(f"{BASE_URL}/api/passwords", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        # Verify password is decrypted
        found = False
        for pwd in data:
            if pwd["id"] == test_data["password_id"]:
                assert pwd["password"] == "SecurePassword123!"
                found = True
                break
        assert found, "Created password not found in list"
        print(f"PASS: Got {len(data)} passwords")
    
    def test_get_single_password(self):
        """Test getting a single password"""
        response = requests.get(
            f"{BASE_URL}/api/passwords/{test_data['password_id']}", 
            headers=self.get_headers()
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "TEST_Gmail Account"
        assert data["password"] == "SecurePassword123!"
        print("PASS: Got single password")
    
    def test_update_password(self):
        """Test updating a password"""
        response = requests.put(
            f"{BASE_URL}/api/passwords/{test_data['password_id']}", 
            headers=self.get_headers(),
            json={
                "title": "TEST_Updated Gmail",
                "password": "NewSecurePassword456!"
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["title"] == "TEST_Updated Gmail"
        assert data["password"] == "NewSecurePassword456!"
        print("PASS: Password updated")
    
    def test_search_passwords(self):
        """Test searching passwords"""
        response = requests.get(
            f"{BASE_URL}/api/passwords?search=Gmail", 
            headers=self.get_headers()
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Search returned {len(data)} results")
    
    def test_filter_by_folder(self):
        """Test filtering passwords by folder"""
        response = requests.get(
            f"{BASE_URL}/api/passwords?folder_id={test_data['folder_id']}", 
            headers=self.get_headers()
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Folder filter returned {len(data)} results")


class TestDashboard:
    """Test dashboard endpoints"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_get_dashboard_stats(self):
        """Test getting dashboard stats"""
        response = requests.get(f"{BASE_URL}/api/dashboard/stats", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert "total_passwords" in data
        assert "total_folders" in data
        assert "security_score" in data
        assert "pending_rotations" in data
        print(f"PASS: Dashboard stats - {data['total_passwords']} passwords, score: {data['security_score']}")


class TestPasswordGenerator:
    """Test password generator"""
    
    def test_generate_default_password(self):
        """Test generating password with defaults"""
        response = requests.post(f"{BASE_URL}/api/generate-password")
        assert response.status_code == 200
        data = response.json()
        assert "password" in data
        assert "strength" in data
        assert len(data["password"]) == 20  # Default length
        print(f"PASS: Generated password: {data['password'][:5]}... (strength: {data['strength_label']})")
    
    def test_generate_custom_password(self):
        """Test generating password with custom options"""
        response = requests.post(
            f"{BASE_URL}/api/generate-password",
            params={
                "length": 32,
                "include_uppercase": True,
                "include_lowercase": True,
                "include_numbers": True,
                "include_symbols": True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["password"]) == 32
        print(f"PASS: Generated 32-char password")


class TestSettings:
    """Test settings endpoints"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_get_notification_settings(self):
        """Test getting notification settings"""
        response = requests.get(f"{BASE_URL}/api/settings/notifications", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert "email_on_rotation_success" in data
        assert "email_on_rotation_failure" in data
        print(f"PASS: Got notification settings")
    
    def test_update_notification_settings(self):
        """Test updating notification settings"""
        response = requests.put(
            f"{BASE_URL}/api/settings/notifications", 
            headers=self.get_headers(),
            json={
                "email_on_rotation_success": False,
                "email_on_rotation_failure": True,
                "email_on_manual_required": True
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email_on_rotation_success"] == False
        print("PASS: Notification settings updated")


class TestRotationLogs:
    """Test rotation logs"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_get_rotation_logs(self):
        """Test getting rotation logs"""
        response = requests.get(f"{BASE_URL}/api/rotation-logs", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"PASS: Got {len(data)} rotation logs")


class TestSupportedSites:
    """Test supported sites endpoint"""
    
    def test_get_supported_sites(self):
        """Test getting list of supported sites"""
        response = requests.get(f"{BASE_URL}/api/supported-sites")
        assert response.status_code == 200
        data = response.json()
        assert "sites" in data
        assert "count" in data
        assert len(data["sites"]) > 0
        print(f"PASS: {data['count']} supported sites")


class Test2FASetup:
    """Test 2FA setup (without completing)"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_setup_2fa(self):
        """Test initiating 2FA setup"""
        response = requests.post(f"{BASE_URL}/api/auth/setup-2fa", headers=self.get_headers())
        assert response.status_code == 200
        data = response.json()
        assert "secret" in data
        assert "qr_code" in data
        assert "backup_codes" in data
        assert len(data["backup_codes"]) == 10
        print(f"PASS: 2FA setup initiated with {len(data['backup_codes'])} backup codes")


class TestForgotPassword:
    """Test forgot password flow"""
    
    def test_forgot_password_existing_email(self):
        """Test forgot password with existing email"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": TEST_EMAIL
        })
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print("PASS: Forgot password request accepted")
    
    def test_forgot_password_nonexistent_email(self):
        """Test forgot password with non-existent email (should not reveal)"""
        response = requests.post(f"{BASE_URL}/api/auth/forgot-password", json={
            "email": "nonexistent@test.com"
        })
        assert response.status_code == 200  # Should not reveal if email exists
        print("PASS: Forgot password doesn't reveal email existence")


class TestCleanup:
    """Cleanup test data"""
    
    def get_headers(self):
        return {"Authorization": f"Bearer {test_data['token']}"}
    
    def test_delete_password(self):
        """Test deleting a password"""
        if test_data["password_id"]:
            response = requests.delete(
                f"{BASE_URL}/api/passwords/{test_data['password_id']}", 
                headers=self.get_headers()
            )
            assert response.status_code == 200
            print("PASS: Password deleted")
    
    def test_delete_folder(self):
        """Test deleting a folder"""
        if test_data["folder_id"]:
            response = requests.delete(
                f"{BASE_URL}/api/folders/{test_data['folder_id']}", 
                headers=self.get_headers()
            )
            assert response.status_code == 200
            print("PASS: Folder deleted")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
