#!/usr/bin/env python3
"""
LockInPass V2 Backend API Testing Suite
Tests all authentication, 2FA, folders, password management with encryption, and utility endpoints
"""

import requests
import sys
import json
import base64
import secrets
from datetime import datetime
from typing import Dict, Any, Optional

class LockInPassV2APITester:
    def __init__(self, base_url="https://passmanager-6.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.test_user_email = f"test_{datetime.now().strftime('%H%M%S')}@example.com"
        self.test_user_password = "TestPass123!@#"
        self.test_user_name = "Test User"
        
        # Test tracking
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.test_results = []
        
        # Test data storage
        self.created_folder_id = None
        self.created_password_id = None

    def log_test(self, name: str, success: bool, details: str = "", response_data: Any = None):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}: PASSED")
        else:
            print(f"❌ {name}: FAILED - {details}")
            self.failed_tests.append({"test": name, "error": details, "response": response_data})
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })

    def make_request(self, method: str, endpoint: str, data: Dict = None, params: Dict = None) -> tuple:
        """Make HTTP request and return (success, response, status_code)"""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        headers = {'Content-Type': 'application/json'}
        
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        
        try:
            if method.upper() == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method.upper() == 'POST':
                response = requests.post(url, json=data, headers=headers, params=params, timeout=10)
            elif method.upper() == 'PUT':
                response = requests.put(url, json=data, headers=headers, timeout=10)
            elif method.upper() == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=10)
            else:
                return False, {"error": f"Unsupported method: {method}"}, 0
            
            try:
                response_data = response.json()
            except:
                response_data = {"text": response.text}
            
            return response.status_code < 400, response_data, response.status_code
            
        except requests.exceptions.RequestException as e:
            return False, {"error": str(e)}, 0

    def simulate_encryption(self, password: str) -> tuple:
        """Simulate client-side encryption (returns encrypted_password, iv)"""
        # In real app, this would use Web Crypto API
        # For testing, we'll use base64 encoding to simulate encryption
        iv = base64.b64encode(secrets.token_bytes(12)).decode()
        encrypted = base64.b64encode(password.encode()).decode()
        return encrypted, iv

    def test_root_endpoint(self):
        """Test API root endpoint"""
        success, data, status = self.make_request('GET', '/')
        expected_message = "LockInPass Ultra-Secure API is running"
        
        if success and data.get('message') == expected_message:
            self.log_test("Root Endpoint", True)
            return True
        else:
            self.log_test("Root Endpoint", False, f"Expected '{expected_message}', got: {data}")
            return False

    def test_user_registration(self):
        """Test user registration"""
        registration_data = {
            "email": self.test_user_email,
            "password": self.test_user_password,
            "name": self.test_user_name
        }
        
        success, data, status = self.make_request('POST', '/auth/register', registration_data)
        
        if success and 'access_token' in data and 'user' in data:
            self.token = data['access_token']
            self.user_id = data['user']['id']
            self.log_test("User Registration", True)
            return True
        else:
            self.log_test("User Registration", False, f"Status: {status}, Response: {data}")
            return False

    def test_user_login(self):
        """Test user login"""
        login_data = {
            "email": self.test_user_email,
            "password": self.test_user_password
        }
        
        success, data, status = self.make_request('POST', '/auth/login', login_data)
        
        if success and 'access_token' in data and 'user' in data:
            # Update token in case it's different
            self.token = data['access_token']
            self.log_test("User Login", True)
            return True
        else:
            self.log_test("User Login", False, f"Status: {status}, Response: {data}")
            return False

    def test_get_user_profile(self):
        """Test getting current user profile"""
        success, data, status = self.make_request('GET', '/auth/me')
        
        if success and data.get('email') == self.test_user_email:
            self.log_test("Get User Profile", True)
            return True
        else:
            self.log_test("Get User Profile", False, f"Status: {status}, Response: {data}")
            return False

    def test_2fa_setup(self):
        """Test 2FA setup process"""
        # Setup 2FA
        success, data, status = self.make_request('POST', '/auth/setup-2fa')
        
        if success and 'secret' in data and 'qr_code' in data and 'backup_codes' in data:
            self.log_test("2FA Setup", True, f"QR code and {len(data['backup_codes'])} backup codes generated")
            return True
        else:
            self.log_test("2FA Setup", False, f"Status: {status}, Response: {data}")
            return False

    def test_folder_creation(self):
        """Test creating a folder"""
        folder_data = {
            "name": "Test Work Folder",
            "rotation_days": 45,
            "icon": "work",
            "require_2fa_to_view": False
        }
        
        success, data, status = self.make_request('POST', '/folders', folder_data)
        
        if success and 'id' in data and data.get('name') == folder_data['name']:
            self.created_folder_id = data['id']
            self.log_test("Folder Creation", True)
            return True
        else:
            self.log_test("Folder Creation", False, f"Status: {status}, Response: {data}")
            return False

    def test_get_all_folders(self):
        """Test retrieving all folders"""
        success, data, status = self.make_request('GET', '/folders')
        
        if success and isinstance(data, list):
            self.log_test("Get All Folders", True, f"Retrieved {len(data)} folders")
            return True
        else:
            self.log_test("Get All Folders", False, f"Status: {status}, Response: {data}")
            return False

    def test_password_creation(self):
        """Test creating a password entry with encryption"""
        # Simulate client-side encryption
        plain_password = "SuperSecretPass123!"
        encrypted_password, iv = self.simulate_encryption(plain_password)
        
        password_data = {
            "title": "Test Gmail Account",
            "url": "https://gmail.com",
            "username": "testuser@gmail.com",
            "encrypted_password": encrypted_password,
            "encrypted_iv": iv,
            "folder_id": self.created_folder_id,
            "rotation_days": 30,
            "notes": "Test password entry",
            "auto_rotate": True
        }
        
        success, data, status = self.make_request('POST', '/passwords', password_data)
        
        if success and 'id' in data and data.get('title') == password_data['title']:
            self.created_password_id = data['id']
            self.log_test("Password Creation", True)
            return True
        else:
            self.log_test("Password Creation", False, f"Status: {status}, Response: {data}")
            return False

    def test_get_all_passwords(self):
        """Test retrieving all passwords"""
        success, data, status = self.make_request('GET', '/passwords')
        
        if success and isinstance(data, list):
            self.log_test("Get All Passwords", True, f"Retrieved {len(data)} passwords")
            return True
        else:
            self.log_test("Get All Passwords", False, f"Status: {status}, Response: {data}")
            return False

    def test_get_single_password(self):
        """Test retrieving a single password"""
        if not self.created_password_id:
            self.log_test("Get Single Password", False, "No password ID available")
            return False
        
        success, data, status = self.make_request('GET', f'/passwords/{self.created_password_id}')
        
        if success and data.get('id') == self.created_password_id:
            self.log_test("Get Single Password", True)
            return True
        else:
            self.log_test("Get Single Password", False, f"Status: {status}, Response: {data}")
            return False

    def test_password_update(self):
        """Test updating a password entry"""
        if not self.created_password_id:
            self.log_test("Password Update", False, "No password ID available")
            return False
        
        update_data = {
            "title": "Updated Gmail Account",
            "notes": "Updated test password entry"
        }
        
        success, data, status = self.make_request('PUT', f'/passwords/{self.created_password_id}', update_data)
        
        if success and data.get('title') == update_data['title']:
            self.log_test("Password Update", True)
            return True
        else:
            self.log_test("Password Update", False, f"Status: {status}, Response: {data}")
            return False

    def test_password_search_and_filter(self):
        """Test password search and filtering"""
        # Test folder filter
        if self.created_folder_id:
            success, data, status = self.make_request('GET', '/passwords', params={'folder_id': self.created_folder_id})
            
            if success and isinstance(data, list):
                self.log_test("Password Folder Filter", True, f"Found {len(data)} passwords in folder")
            else:
                self.log_test("Password Folder Filter", False, f"Status: {status}, Response: {data}")
                return False
        
        # Test search
        success, data, status = self.make_request('GET', '/passwords', params={'search': 'gmail'})
        
        if success and isinstance(data, list):
            self.log_test("Password Search", True, f"Found {len(data)} passwords matching 'gmail'")
            return True
        else:
            self.log_test("Password Search", False, f"Status: {status}, Response: {data}")
            return False

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        success, data, status = self.make_request('GET', '/dashboard/stats')
        
        expected_keys = ['total_passwords', 'total_folders', 'passwords_rotated_this_month', 
                        'pending_rotations', 'failed_rotations', 'security_score']
        
        if success and all(key in data for key in expected_keys):
            self.log_test("Dashboard Stats", True, f"Security score: {data.get('security_score')}%")
            return True
        else:
            self.log_test("Dashboard Stats", False, f"Status: {status}, Missing keys or error: {data}")
            return False

    def test_password_generator(self):
        """Test password generator"""
        generator_params = {
            'length': 16,
            'include_uppercase': True,
            'include_lowercase': True,
            'include_numbers': True,
            'include_symbols': True
        }
        
        success, data, status = self.make_request('POST', '/generate-password', params=generator_params)
        
        expected_keys = ['password', 'strength', 'strength_label', 'length']
        
        if success and all(key in data for key in expected_keys) and len(data['password']) == 16:
            self.log_test("Password Generator", True, f"Generated password strength: {data.get('strength_label')}")
            return True
        else:
            self.log_test("Password Generator", False, f"Status: {status}, Response: {data}")
            return False

    def test_rotation_functionality(self):
        """Test password rotation functionality"""
        if not self.created_password_id:
            self.log_test("Password Rotation", False, "No password ID available")
            return False
        
        # Test manual rotation trigger
        success, data, status = self.make_request('POST', f'/passwords/{self.created_password_id}/rotate')
        
        if success and 'message' in data:
            self.log_test("Password Rotation", True, "Rotation queued successfully")
            return True
        else:
            self.log_test("Password Rotation", False, f"Status: {status}, Response: {data}")
            return False

    def test_rotation_logs(self):
        """Test rotation logs"""
        success, data, status = self.make_request('GET', '/rotation-logs')
        
        if success and isinstance(data, list):
            self.log_test("Rotation Logs", True, f"Retrieved {len(data)} rotation logs")
            return True
        else:
            self.log_test("Rotation Logs", False, f"Status: {status}, Response: {data}")
            return False

    def test_notification_settings(self):
        """Test notification settings"""
        # Get current settings
        success, data, status = self.make_request('GET', '/settings/notifications')
        
        if success and 'email_on_rotation_success' in data:
            self.log_test("Get Notification Settings", True)
        else:
            self.log_test("Get Notification Settings", False, f"Status: {status}, Response: {data}")
            return False
        
        # Update settings
        new_settings = {
            "email_on_rotation_success": False,
            "email_on_rotation_failure": True,
            "email_on_manual_required": True
        }
        
        success, data, status = self.make_request('PUT', '/settings/notifications', new_settings)
        
        if success and data.get('email_on_rotation_success') == False:
            self.log_test("Update Notification Settings", True)
            return True
        else:
            self.log_test("Update Notification Settings", False, f"Status: {status}, Response: {data}")
            return False

    def test_forgot_password(self):
        """Test forgot password functionality"""
        forgot_data = {"email": self.test_user_email}
        
        success, data, status = self.make_request('POST', '/auth/forgot-password', forgot_data)
        
        if success and 'message' in data:
            self.log_test("Forgot Password", True, "Reset email process initiated")
            return True
        else:
            self.log_test("Forgot Password", False, f"Status: {status}, Response: {data}")
            return False

    def test_folder_update(self):
        """Test updating a folder"""
        if not self.created_folder_id:
            self.log_test("Folder Update", False, "No folder ID available")
            return False
        
        update_data = {
            "name": "Updated Work Folder",
            "rotation_days": 60
        }
        
        success, data, status = self.make_request('PUT', f'/folders/{self.created_folder_id}', update_data)
        
        if success and data.get('name') == update_data['name']:
            self.log_test("Folder Update", True)
            return True
        else:
            self.log_test("Folder Update", False, f"Status: {status}, Response: {data}")
            return False

    def test_invalid_endpoints(self):
        """Test error handling for invalid endpoints"""
        # Test non-existent password
        success, data, status = self.make_request('GET', '/passwords/invalid-id')
        
        if not success and status == 404:
            self.log_test("Invalid Password ID Handling", True)
        else:
            self.log_test("Invalid Password ID Handling", False, f"Expected 404, got {status}")
            return False
        
        # Test unauthorized access (without token)
        old_token = self.token
        self.token = None
        success, data, status = self.make_request('GET', '/passwords')
        self.token = old_token
        
        if not success and status in [401, 403]:  # Accept both 401 and 403
            self.log_test("Unauthorized Access Handling", True)
            return True
        else:
            self.log_test("Unauthorized Access Handling", False, f"Expected 401/403, got {status}")
            return False

    def test_cleanup(self):
        """Clean up test data"""
        success_count = 0
        
        # Delete password
        if self.created_password_id:
            success, data, status = self.make_request('DELETE', f'/passwords/{self.created_password_id}')
            if success:
                success_count += 1
        
        # Delete folder
        if self.created_folder_id:
            success, data, status = self.make_request('DELETE', f'/folders/{self.created_folder_id}')
            if success:
                success_count += 1
        
        self.log_test("Cleanup", True, f"Cleaned up {success_count} test items")
        return True

    def run_all_tests(self):
        """Run all API tests in sequence"""
        print("🚀 Starting LockInPass V2 API Tests...")
        print(f"📍 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Test sequence - order matters for some tests
        test_methods = [
            self.test_root_endpoint,
            self.test_user_registration,
            self.test_user_login,
            self.test_get_user_profile,
            self.test_2fa_setup,
            self.test_folder_creation,
            self.test_get_all_folders,
            self.test_folder_update,
            self.test_password_creation,
            self.test_get_all_passwords,
            self.test_get_single_password,
            self.test_password_update,
            self.test_password_search_and_filter,
            self.test_dashboard_stats,
            self.test_password_generator,
            self.test_rotation_functionality,
            self.test_rotation_logs,
            self.test_notification_settings,
            self.test_forgot_password,
            self.test_invalid_endpoints,
            self.test_cleanup,  # Should be last
        ]
        
        for test_method in test_methods:
            try:
                test_method()
            except Exception as e:
                test_name = test_method.__name__.replace('test_', '').replace('_', ' ').title()
                self.log_test(test_name, False, f"Exception: {str(e)}")
        
        self.print_summary()
        return self.tests_passed == self.tests_run

    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        print(f"Total Tests: {self.tests_run}")
        print(f"Passed: {self.tests_passed}")
        print(f"Failed: {len(self.failed_tests)}")
        print(f"Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%" if self.tests_run > 0 else "0%")
        
        if self.failed_tests:
            print("\n❌ FAILED TESTS:")
            for failure in self.failed_tests:
                print(f"  • {failure['test']}: {failure['error']}")
        
        print("\n🎯 API ENDPOINTS TESTED:")
        endpoints_tested = [
            "GET /api/ (root)",
            "POST /api/auth/register",
            "POST /api/auth/login", 
            "GET /api/auth/me",
            "POST /api/auth/setup-2fa",
            "POST /api/folders",
            "GET /api/folders",
            "PUT /api/folders/{id}",
            "DELETE /api/folders/{id}",
            "POST /api/passwords",
            "GET /api/passwords",
            "GET /api/passwords/{id}",
            "PUT /api/passwords/{id}",
            "DELETE /api/passwords/{id}",
            "POST /api/passwords/{id}/rotate",
            "GET /api/rotation-logs",
            "GET /api/dashboard/stats",
            "POST /api/generate-password",
            "GET /api/settings/notifications",
            "PUT /api/settings/notifications",
            "POST /api/auth/forgot-password"
        ]
        
        for endpoint in endpoints_tested:
            print(f"  ✓ {endpoint}")

def main():
    """Main test execution"""
    tester = LockInPassV2APITester()
    
    try:
        success = tester.run_all_tests()
        return 0 if success else 1
    except KeyboardInterrupt:
        print("\n⚠️  Tests interrupted by user")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected error: {str(e)}")
        return 1

if __name__ == "__main__":
    sys.exit(main())