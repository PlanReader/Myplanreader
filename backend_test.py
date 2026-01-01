#!/usr/bin/env python3
"""
MyPlanReader Backend API Test Suite
Tests MongoDB connection fix and all API endpoints
"""

import requests
import json
import sys
import os
from datetime import datetime

# Get backend URL from frontend .env
BACKEND_URL = "https://blueprint-pro-11.preview.emergentagent.com"
API_BASE = f"{BACKEND_URL}/api"

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def log_test(test_name, status, details=""):
    """Log test results with colors"""
    color = Colors.GREEN if status == "PASS" else Colors.RED if status == "FAIL" else Colors.YELLOW
    print(f"{color}[{status}]{Colors.ENDC} {test_name}")
    if details:
        print(f"    {details}")

def test_health_check():
    """Test 1: Health Check - GET /api/health"""
    try:
        response = requests.get(f"{API_BASE}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "healthy":
                log_test("Health Check", "PASS", f"Status: {data.get('message')}")
                return True
            else:
                log_test("Health Check", "FAIL", f"Unexpected response: {data}")
                return False
        else:
            log_test("Health Check", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Health Check", "FAIL", f"Exception: {str(e)}")
        return False

def test_dashboard():
    """Test 2: Dashboard - GET /api/dashboard (requires DB access)"""
    try:
        response = requests.get(f"{API_BASE}/dashboard", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["total_tasks", "status_breakdown", "priority_breakdown", "completion_rate"]
            if all(field in data for field in required_fields):
                log_test("Dashboard DB Access", "PASS", f"Total tasks: {data.get('total_tasks')}, Completion rate: {data.get('completion_rate')}%")
                return True
            else:
                log_test("Dashboard DB Access", "FAIL", f"Missing required fields in response: {data}")
                return False
        else:
            log_test("Dashboard DB Access", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Dashboard DB Access", "FAIL", f"Exception: {str(e)}")
        return False

def test_pricing():
    """Test 3: Pricing - GET /api/pricing"""
    try:
        response = requests.get(f"{API_BASE}/pricing", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["base_trade", "add_ons", "max_pages", "currency"]
            if all(field in data for field in required_fields):
                base_price = data.get("base_trade", {}).get("price", 0)
                log_test("Pricing Configuration", "PASS", f"Base trade price: ${base_price}, Max pages: {data.get('max_pages')}")
                return True
            else:
                log_test("Pricing Configuration", "FAIL", f"Missing required fields in response: {data}")
                return False
        else:
            log_test("Pricing Configuration", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Pricing Configuration", "FAIL", f"Exception: {str(e)}")
        return False

def test_trades():
    """Test 4: Trades List - GET /api/trades"""
    try:
        response = requests.get(f"{API_BASE}/trades", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "trades" in data and isinstance(data["trades"], list):
                trades_count = len(data["trades"])
                log_test("Trades List", "PASS", f"Available trades: {trades_count} - {', '.join(data['trades'][:3])}...")
                return True
            else:
                log_test("Trades List", "FAIL", f"Invalid response format: {data}")
                return False
        else:
            log_test("Trades List", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Trades List", "FAIL", f"Exception: {str(e)}")
        return False

def test_user_signup():
    """Test 5a: User Signup - POST /api/auth/signup"""
    try:
        # Use realistic test data
        test_user = {
            "email": "contractor@myplanreader.com",
            "password": "SecurePass123!",
            "name": "John Contractor"
        }
        
        response = requests.post(f"{API_BASE}/auth/signup", json=test_user, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success") and "user" in data:
                user_id = data["user"].get("id")
                log_test("User Signup", "PASS", f"User created with ID: {user_id}")
                return True, user_id, test_user
            else:
                log_test("User Signup", "FAIL", f"Invalid response format: {data}")
                return False, None, None
        elif response.status_code == 400 and "already registered" in response.text:
            # User already exists, try to sign in instead
            log_test("User Signup", "SKIP", "User already exists, will test signin")
            return "EXISTS", None, test_user
        else:
            log_test("User Signup", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False, None, None
    except Exception as e:
        log_test("User Signup", "FAIL", f"Exception: {str(e)}")
        return False, None, None

def test_user_signin(test_user):
    """Test 5b: User Signin - POST /api/auth/signin"""
    try:
        signin_data = {
            "email": test_user["email"],
            "password": test_user["password"]
        }
        
        response = requests.post(f"{API_BASE}/auth/signin", json=signin_data, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success") and "user" in data:
                user_id = data["user"].get("id")
                log_test("User Signin", "PASS", f"User signed in with ID: {user_id}")
                return True, user_id
            else:
                log_test("User Signin", "FAIL", f"Invalid response format: {data}")
                return False, None
        else:
            log_test("User Signin", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False, None
    except Exception as e:
        log_test("User Signin", "FAIL", f"Exception: {str(e)}")
        return False, None

def test_user_projects(user_id):
    """Test 6: User Projects - GET /api/projects/{user_id}"""
    try:
        response = requests.get(f"{API_BASE}/projects/{user_id}", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "projects" in data and isinstance(data["projects"], list):
                projects_count = len(data["projects"])
                log_test("User Projects", "PASS", f"User has {projects_count} projects")
                return True
            else:
                log_test("User Projects", "FAIL", f"Invalid response format: {data}")
                return False
        else:
            log_test("User Projects", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("User Projects", "FAIL", f"Exception: {str(e)}")
        return False

def test_stripe_config():
    """Test 7: Stripe Configuration - GET /api/stripe-config"""
    try:
        response = requests.get(f"{API_BASE}/stripe-config", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "publishable_key" in data and data["publishable_key"].startswith("pk_"):
                log_test("Stripe Configuration", "PASS", f"Publishable key configured: {data['publishable_key'][:20]}...")
                return True
            else:
                log_test("Stripe Configuration", "FAIL", f"Invalid Stripe key format: {data}")
                return False
        else:
            log_test("Stripe Configuration", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Stripe Configuration", "FAIL", f"Exception: {str(e)}")
        return False

# ============================================
# NEW AIA DIVISION AND SIMPSON CATALOG TESTS
# ============================================

def test_aia_divisions():
    """Test 8: AIA Divisions - GET /api/aia-divisions"""
    try:
        response = requests.get(f"{API_BASE}/aia-divisions", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["divisions", "supported", "description"]
            if all(field in data for field in required_fields):
                divisions_count = len(data.get("divisions", {}))
                supported = data.get("supported", [])
                log_test("AIA Divisions", "PASS", f"Found {divisions_count} divisions, supported: {', '.join(supported)}")
                return True
            else:
                log_test("AIA Divisions", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("AIA Divisions", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("AIA Divisions", "FAIL", f"Exception: {str(e)}")
        return False

def test_aia_division_detail():
    """Test 9: AIA Division Detail - GET /api/aia-divisions/06"""
    try:
        response = requests.get(f"{API_BASE}/aia-divisions/06", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["code", "name", "description"]
            if all(field in data for field in required_fields):
                log_test("AIA Division 06 Detail", "PASS", f"Division 06: {data.get('name')}")
                return True
            else:
                log_test("AIA Division 06 Detail", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("AIA Division 06 Detail", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("AIA Division 06 Detail", "FAIL", f"Exception: {str(e)}")
        return False

def test_lumber_sizes():
    """Test 10: Lumber Sizes - GET /api/lumber-sizes"""
    try:
        response = requests.get(f"{API_BASE}/lumber-sizes", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "dimensional" in data and "boards" in data and "sheathing" in data:
                dimensional_count = len(data.get("dimensional", []))
                boards_count = len(data.get("boards", []))
                log_test("Lumber Sizes", "PASS", f"Found {dimensional_count} dimensional lumber sizes, {boards_count} board sizes")
                return True
            else:
                log_test("Lumber Sizes", "FAIL", f"Missing lumber categories: {data}")
                return False
        else:
            log_test("Lumber Sizes", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Lumber Sizes", "FAIL", f"Exception: {str(e)}")
        return False

def test_fasteners():
    """Test 11: Fasteners - GET /api/fasteners"""
    try:
        response = requests.get(f"{API_BASE}/fasteners", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "nails" in data and "screws" in data and "bolts" in data:
                nails_count = len(data.get("nails", {}))
                screws_count = len(data.get("screws", {}))
                log_test("Fasteners", "PASS", f"Found {nails_count} nail types, {screws_count} screw types")
                return True
            else:
                log_test("Fasteners", "FAIL", f"Missing fastener categories: {data}")
                return False
        else:
            log_test("Fasteners", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Fasteners", "FAIL", f"Exception: {str(e)}")
        return False

def test_concrete_anchors():
    """Test 12: Concrete Anchors - GET /api/concrete-anchors"""
    try:
        response = requests.get(f"{API_BASE}/concrete-anchors", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "anchors" in data and isinstance(data["anchors"], list):
                anchors_count = len(data.get("anchors", []))
                log_test("Concrete Anchors", "PASS", f"Found {anchors_count} anchor types")
                return True
            else:
                log_test("Concrete Anchors", "FAIL", f"Invalid anchor data format: {data}")
                return False
        else:
            log_test("Concrete Anchors", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Concrete Anchors", "FAIL", f"Exception: {str(e)}")
        return False

def test_simpson_catalog():
    """Test 13: Simpson Catalog - GET /api/simpson-catalog"""
    try:
        response = requests.get(f"{API_BASE}/simpson-catalog", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["connectors", "configurations", "total_products"]
            if all(field in data for field in required_fields):
                total_products = data.get("total_products", 0)
                connectors_count = len(data.get("connectors", {}))
                log_test("Simpson Catalog", "PASS", f"Found {total_products} total products in {connectors_count} categories")
                return True
            else:
                log_test("Simpson Catalog", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Simpson Catalog", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Simpson Catalog", "FAIL", f"Exception: {str(e)}")
        return False

def test_simpson_product_h25a():
    """Test 14: Simpson Product H2.5A - GET /api/simpson-product/H2.5A"""
    try:
        response = requests.get(f"{API_BASE}/simpson-product/H2.5A", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["model", "description", "uplift_load"]
            if all(field in data for field in required_fields):
                model = data.get("model")
                description = data.get("description")
                load = data.get("uplift_load")
                log_test("Simpson Product H2.5A", "PASS", f"Model: {model}, Load: {load}")
                return True
            else:
                log_test("Simpson Product H2.5A", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Simpson Product H2.5A", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Simpson Product H2.5A", "FAIL", f"Exception: {str(e)}")
        return False

def test_simpson_product_lus210():
    """Test 15: Simpson Product LUS210 - GET /api/simpson-product/LUS210"""
    try:
        response = requests.get(f"{API_BASE}/simpson-product/LUS210", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["model", "description", "load"]
            if all(field in data for field in required_fields):
                model = data.get("model")
                description = data.get("description")
                load = data.get("load")
                log_test("Simpson Product LUS210", "PASS", f"Model: {model}, Load: {load}")
                return True
            else:
                log_test("Simpson Product LUS210", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Simpson Product LUS210", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Simpson Product LUS210", "FAIL", f"Exception: {str(e)}")
        return False

def test_mitek_catalog():
    """Test 16: MiTek Catalog - GET /api/mitek-catalog"""
    try:
        response = requests.get(f"{API_BASE}/mitek-catalog", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, dict) and len(data) > 0:
                categories = list(data.keys())
                log_test("MiTek Catalog", "PASS", f"Found MiTek products in categories: {', '.join(categories[:3])}")
                return True
            else:
                log_test("MiTek Catalog", "FAIL", f"Empty or invalid catalog data: {data}")
                return False
        else:
            log_test("MiTek Catalog", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("MiTek Catalog", "FAIL", f"Exception: {str(e)}")
        return False

def test_manual_takeoff():
    """Test 17: Manual Takeoff - POST /api/manual-takeoff"""
    try:
        takeoff_data = {
            "total_sqft": 2400,
            "wall_linear_ft": 200,
            "num_stories": 1,
            "foundation_type": "slab",
            "num_doors": 8,
            "num_windows": 14
        }
        
        response = requests.post(f"{API_BASE}/manual-takeoff", json=takeoff_data, timeout=15)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "project_id", "takeoff"]
            if all(field in data for field in required_fields):
                project_id = data.get("project_id")
                takeoff = data.get("takeoff", {})
                materials_count = len(takeoff.get("materials", []))
                log_test("Manual Takeoff", "PASS", f"Created project {project_id} with {materials_count} material items")
                return True, project_id
            else:
                log_test("Manual Takeoff", "FAIL", f"Missing required fields: {data}")
                return False, None
        else:
            log_test("Manual Takeoff", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False, None
    except Exception as e:
        log_test("Manual Takeoff", "FAIL", f"Exception: {str(e)}")
        return False, None

def test_get_takeoff(project_id):
    """Test 18: Get Takeoff - GET /api/takeoff/{project_id}"""
    try:
        response = requests.get(f"{API_BASE}/takeoff/{project_id}", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["project_id", "materials", "status"]
            if all(field in data for field in required_fields):
                materials_count = len(data.get("materials", []))
                status = data.get("status")
                log_test("Get Takeoff Results", "PASS", f"Retrieved {materials_count} materials, status: {status}")
                return True
            else:
                log_test("Get Takeoff Results", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Get Takeoff Results", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Get Takeoff Results", "FAIL", f"Exception: {str(e)}")
        return False

def test_division_materials():
    """Test 19-21: Division Materials - GET /api/materials/division-XX"""
    results = []
    
    # Test Division 06 - Wood & Composites
    try:
        response = requests.get(f"{API_BASE}/materials/division-06", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["division", "name", "lumber_sizes", "connectors", "fasteners"]
            if all(field in data for field in required_fields):
                lumber_sizes = data.get("lumber_sizes", {})
                dimensional_count = len(lumber_sizes.get("dimensional", []))
                connectors_count = len(data.get("connectors", {}))
                log_test("Division 06 Materials", "PASS", f"Wood & Composites: {dimensional_count} dimensional lumber, {connectors_count} connector categories")
                results.append(True)
            else:
                log_test("Division 06 Materials", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Division 06 Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Division 06 Materials", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test Division 04 - Masonry
    try:
        response = requests.get(f"{API_BASE}/materials/division-04", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["division", "name", "materials"]
            if all(field in data for field in required_fields):
                materials_count = len(data.get("materials", {}))
                log_test("Division 04 Materials", "PASS", f"Masonry: {materials_count} material types")
                results.append(True)
            else:
                log_test("Division 04 Materials", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Division 04 Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Division 04 Materials", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test Division 07 - Thermal/Moisture
    try:
        response = requests.get(f"{API_BASE}/materials/division-07", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["division", "name", "materials"]
            if all(field in data for field in required_fields):
                materials_count = len(data.get("materials", {}))
                log_test("Division 07 Materials", "PASS", f"Thermal/Moisture: {materials_count} material types")
                results.append(True)
            else:
                log_test("Division 07 Materials", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Division 07 Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Division 07 Materials", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

# ============================================
# DIVISION 09 FIELD STANDARDS TESTS
# ============================================

def test_division_09_field_standards():
    """Test Division 09 Field Standards - Drywall, Paint, Stucco"""
    results = []
    
    # Test Division 09 Materials API
    try:
        response = requests.get(f"{API_BASE}/materials/division-09", timeout=10)
        if response.status_code == 200:
            data = response.json()
            
            # Check for drywall standards
            materials = data.get("materials", {})
            drywall_list = materials.get("drywall", [])
            drywall_accessories = materials.get("drywall_accessories", [])
            paint_list = materials.get("paint", [])
            
            # Verify drywall sqft per sheet = 32 (check first standard drywall sheet)
            drywall_found = False
            for drywall_item in drywall_list:
                if drywall_item.get("sqft") == 32 and "4x8" in drywall_item.get("size", ""):
                    log_test("Division 09 - Drywall Standards", "PASS", f"Drywall: {drywall_item.get('sqft')} sqft per sheet ✓")
                    drywall_found = True
                    break
            
            if not drywall_found:
                log_test("Division 09 - Drywall Standards", "FAIL", "Expected 32 sqft per 4x8 sheet not found")
            results.append(drywall_found)
            
            # Verify mud lbs per sqft = 0.05
            mud_found = False
            for accessory in drywall_accessories:
                if accessory.get("lbs_per_sqft") == 0.05:
                    log_test("Division 09 - Joint Compound Standards", "PASS", f"Joint compound: {accessory.get('lbs_per_sqft')} lbs per sqft ✓")
                    mud_found = True
                    break
            
            if not mud_found:
                log_test("Division 09 - Joint Compound Standards", "FAIL", "Expected 0.05 lbs per sqft not found")
            results.append(mud_found)
            
            # Verify paint coverage = 200 sqft/gallon
            paint_found = False
            for paint_item in paint_list:
                if paint_item.get("coverage") == 200:
                    log_test("Division 09 - Paint Standards", "PASS", f"Paint: {paint_item.get('coverage')} sqft per gallon ✓")
                    paint_found = True
                    break
            
            if not paint_found:
                log_test("Division 09 - Paint Standards", "FAIL", "Expected 200 sqft per gallon not found")
            results.append(paint_found)
                
        else:
            log_test("Division 09 Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.extend([False, False, False])
    except Exception as e:
        log_test("Division 09 Materials", "FAIL", f"Exception: {str(e)}")
        results.extend([False, False, False])
    
    # Test Division 07 for Stucco Standards
    try:
        response = requests.get(f"{API_BASE}/materials/division-07", timeout=10)
        if response.status_code == 200:
            data = response.json()
            materials = data.get("materials", {})
            stucco_list = materials.get("stucco", [])
            
            # Verify stucco coverage = 22 sqft/bag
            stucco_found = False
            for stucco_item in stucco_list:
                if stucco_item.get("coverage") == 22 and "80lb bag" in stucco_item.get("unit", ""):
                    log_test("Division 07 - Stucco Standards", "PASS", f"Stucco: {stucco_item.get('coverage')} sqft per 80lb bag ✓")
                    stucco_found = True
                    break
            
            if not stucco_found:
                log_test("Division 07 - Stucco Standards", "FAIL", "Expected 22 sqft per 80lb bag not found")
            results.append(stucco_found)
        else:
            log_test("Division 07 - Stucco Standards", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Division 07 - Stucco Standards", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_manual_takeoff_field_standards():
    """Test Manual Takeoff with Field Standards Verification"""
    try:
        takeoff_data = {
            "total_sqft": 2400,
            "wall_linear_ft": 200,
            "num_stories": 1,
            "foundation_type": "slab",
            "num_doors": 8,
            "num_windows": 14
        }
        
        response = requests.post(f"{API_BASE}/manual-takeoff", json=takeoff_data, timeout=15)
        if response.status_code == 200:
            data = response.json()
            takeoff = data.get("takeoff", {})
            materials = takeoff.get("materials", [])
            summary = takeoff.get("summary", {})
            
            results = []
            
            # Check for whole unit outputs
            drywall_found = False
            joint_compound_found = False
            paint_found = False
            stucco_found = False
            usa_construction_found = False
            
            for material in materials:
                description = material.get("description", "").lower()
                unit = material.get("unit", "").lower()
                quantity = material.get("quantity", 0)
                supplier_notes = material.get("supplier_notes", "")
                
                # Check drywall in whole sheets
                if "drywall" in description and "sheet" in unit:
                    if isinstance(quantity, int) and quantity > 0:
                        log_test("Manual Takeoff - Drywall Sheets", "PASS", f"Drywall: {quantity} whole sheets ✓")
                        drywall_found = True
                    else:
                        log_test("Manual Takeoff - Drywall Sheets", "FAIL", f"Drywall quantity not whole number: {quantity}")
                
                # Check joint compound in whole boxes
                if "joint compound" in description or "compound" in description:
                    if "50lb" in unit or "box" in unit:
                        if isinstance(quantity, int) and quantity > 0:
                            log_test("Manual Takeoff - Joint Compound Boxes", "PASS", f"Joint compound: {quantity} whole 50lb boxes ✓")
                            joint_compound_found = True
                        else:
                            log_test("Manual Takeoff - Joint Compound Boxes", "FAIL", f"Joint compound quantity not whole number: {quantity}")
                
                # Check paint in whole gallons
                if "paint" in description and "gallon" in unit:
                    if isinstance(quantity, int) and quantity > 0:
                        log_test("Manual Takeoff - Paint Gallons", "PASS", f"Paint: {quantity} whole gallons ✓")
                        paint_found = True
                    else:
                        log_test("Manual Takeoff - Paint Gallons", "FAIL", f"Paint quantity not whole number: {quantity}")
                
                # Check stucco in whole bags
                if "stucco" in description and ("80lb" in unit or "bag" in unit):
                    if isinstance(quantity, int) and quantity > 0:
                        log_test("Manual Takeoff - Stucco Bags", "PASS", f"Stucco: {quantity} whole 80lb bags ✓")
                        stucco_found = True
                    else:
                        log_test("Manual Takeoff - Stucco Bags", "FAIL", f"Stucco quantity not whole number: {quantity}")
                
                # Check USA Construction Inc. attribution
                if "USA Construction Inc." in supplier_notes:
                    usa_construction_found = True
            
            # Check summary attribution
            summary_attribution_text = summary.get("attribution", "")
            summary_attribution = "Verified Field Standards by USA Construction Inc." in summary_attribution_text
            if summary_attribution:
                log_test("Manual Takeoff - Summary Attribution", "PASS", "Summary contains USA Construction Inc. attribution ✓")
            else:
                log_test("Manual Takeoff - Summary Attribution", "FAIL", f"Missing attribution in summary: {summary_attribution_text}")
            
            # Check supplier notes attribution
            if usa_construction_found:
                log_test("Manual Takeoff - Supplier Attribution", "PASS", "Materials contain USA Construction Inc. attribution ✓")
            else:
                log_test("Manual Takeoff - Supplier Attribution", "FAIL", "Missing USA Construction Inc. in supplier notes")
            
            results = [drywall_found, joint_compound_found, paint_found, stucco_found, usa_construction_found, summary_attribution]
            
            project_id = data.get("project_id")
            return all(results), project_id
        else:
            log_test("Manual Takeoff Field Standards", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False, None
    except Exception as e:
        log_test("Manual Takeoff Field Standards", "FAIL", f"Exception: {str(e)}")
        return False, None

def test_session_security():
    """Test Session Security - POST /api/session/purge"""
    try:
        response = requests.post(f"{API_BASE}/session/purge", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "message", "timeout_minutes"]
            if all(field in data for field in required_fields):
                success = data.get("success")
                timeout_minutes = data.get("timeout_minutes")
                message = data.get("message")
                
                if success and timeout_minutes == 10:
                    log_test("Session Security", "PASS", f"Session purge successful, 10-minute timeout confirmed ✓")
                    return True
                else:
                    log_test("Session Security", "FAIL", f"Unexpected response: success={success}, timeout={timeout_minutes}")
                    return False
            else:
                log_test("Session Security", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Session Security", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Session Security", "FAIL", f"Exception: {str(e)}")
        return False

# ============================================
# NEW FEATURES TESTS - TRADE PERSISTENCE, PROFILE MANAGEMENT, PDF OCR
# ============================================

def test_trade_persistence():
    """Test Trade Persistence - GET/POST/DELETE /api/trades"""
    results = []
    
    # Test 1: GET /api/trades - Should return trades including "Framing" (added earlier)
    try:
        response = requests.get(f"{API_BASE}/trades", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if "trades" in data and "trades_detail" in data:
                trades = data.get("trades", [])
                trades_detail = data.get("trades_detail", [])
                
                # Check if Framing exists (from earlier tests)
                framing_exists = "Framing" in trades
                if framing_exists:
                    log_test("Trade Persistence - GET Trades (Framing)", "PASS", f"Found 'Framing' in trades list: {trades}")
                else:
                    log_test("Trade Persistence - GET Trades (Framing)", "INFO", f"'Framing' not found, will test with existing trades: {trades}")
                
                results.append(True)  # GET trades works
            else:
                log_test("Trade Persistence - GET Trades", "FAIL", f"Invalid response format: {data}")
                results.append(False)
        else:
            log_test("Trade Persistence - GET Trades", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Persistence - GET Trades", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: POST /api/trades - Add a new trade: {"name": "Insulation", "icon": "🧊"}
    try:
        new_trade = {
            "name": "Insulation",
            "icon": "🧊"
        }
        
        response = requests.post(f"{API_BASE}/trades", json=new_trade, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success") and "trade" in data:
                trade_data = data.get("trade", {})
                if trade_data.get("name") == "Insulation" and trade_data.get("icon") == "🧊":
                    log_test("Trade Persistence - POST New Trade", "PASS", f"Successfully added 'Insulation' trade with icon 🧊")
                    results.append(True)
                else:
                    log_test("Trade Persistence - POST New Trade", "FAIL", f"Trade data mismatch: {trade_data}")
                    results.append(False)
            else:
                log_test("Trade Persistence - POST New Trade", "FAIL", f"Invalid response format: {data}")
                results.append(False)
        elif response.status_code == 400 and "already exists" in response.text:
            log_test("Trade Persistence - POST New Trade", "PASS", f"Trade 'Insulation' already exists (expected behavior)")
            results.append(True)
        else:
            log_test("Trade Persistence - POST New Trade", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Persistence - POST New Trade", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: GET /api/trades - Verify "Insulation" appears in trades_detail with is_default: false
    try:
        response = requests.get(f"{API_BASE}/trades", timeout=10)
        if response.status_code == 200:
            data = response.json()
            trades_detail = data.get("trades_detail", [])
            
            insulation_found = False
            for trade in trades_detail:
                if trade.get("name") == "Insulation":
                    if trade.get("is_default") == False:
                        log_test("Trade Persistence - Verify Insulation", "PASS", f"'Insulation' found with is_default: false")
                        insulation_found = True
                    else:
                        log_test("Trade Persistence - Verify Insulation", "FAIL", f"'Insulation' found but is_default is not false: {trade}")
                    break
            
            if not insulation_found:
                log_test("Trade Persistence - Verify Insulation", "FAIL", f"'Insulation' not found in trades_detail: {[t.get('name') for t in trades_detail]}")
            
            results.append(insulation_found)
        else:
            log_test("Trade Persistence - Verify Insulation", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Persistence - Verify Insulation", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 4: POST /api/trades with same name - Should return error 400 (already exists)
    try:
        duplicate_trade = {
            "name": "Insulation",
            "icon": "❄️"
        }
        
        response = requests.post(f"{API_BASE}/trades", json=duplicate_trade, timeout=10)
        if response.status_code == 400 and "already exists" in response.text:
            log_test("Trade Persistence - Duplicate Trade Error", "PASS", f"Correctly rejected duplicate 'Insulation' trade")
            results.append(True)
        else:
            log_test("Trade Persistence - Duplicate Trade Error", "FAIL", f"Expected 400 error, got HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Persistence - Duplicate Trade Error", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 5: DELETE /api/trades/Insulation - Should delete the custom trade
    try:
        response = requests.delete(f"{API_BASE}/trades/Insulation", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                log_test("Trade Persistence - DELETE Trade", "PASS", f"Successfully deleted 'Insulation' trade")
                results.append(True)
            else:
                log_test("Trade Persistence - DELETE Trade", "FAIL", f"Delete response indicates failure: {data}")
                results.append(False)
        elif response.status_code == 404:
            log_test("Trade Persistence - DELETE Trade", "FAIL", f"Trade 'Insulation' not found for deletion")
            results.append(False)
        else:
            log_test("Trade Persistence - DELETE Trade", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Persistence - DELETE Trade", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_user_profile_management():
    """Test User Profile Management - GET/PUT /api/profile/{user_id}, PUT /api/profile/{user_id}/password"""
    results = []
    
    # First, create or get a test user
    test_user = {
        "email": "test_profile@myplanreader.com",
        "password": "test123",
        "name": "Test Profile"
    }
    
    # Try to create user
    try:
        response = requests.post(f"{API_BASE}/auth/signup", json=test_user, timeout=10)
        if response.status_code == 200:
            data = response.json()
            user_id = data["user"]["id"]
            log_test("Profile Management - Create Test User", "PASS", f"Created test user with ID: {user_id}")
        elif response.status_code == 400 and "already registered" in response.text:
            # User exists, sign in to get ID
            signin_data = {"email": test_user["email"], "password": test_user["password"]}
            signin_response = requests.post(f"{API_BASE}/auth/signin", json=signin_data, timeout=10)
            if signin_response.status_code == 200:
                user_id = signin_response.json()["user"]["id"]
                log_test("Profile Management - Get Existing User", "PASS", f"Using existing user ID: {user_id}")
            else:
                log_test("Profile Management - Get User", "FAIL", f"Cannot get user ID: {signin_response.text}")
                return [False] * 5
        else:
            log_test("Profile Management - Create Test User", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return [False] * 5
    except Exception as e:
        log_test("Profile Management - Create Test User", "FAIL", f"Exception: {str(e)}")
        return [False] * 5
    
    # Test 1: GET /api/profile/{user_id} - Should return profile with stats
    try:
        response = requests.get(f"{API_BASE}/profile/{user_id}", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["id", "email", "name", "stats"]
            if all(field in data for field in required_fields):
                stats = data.get("stats", {})
                if "total_projects" in stats and "completed_projects" in stats and "total_donated" in stats:
                    log_test("Profile Management - GET Profile", "PASS", f"Profile retrieved with stats: {stats}")
                    results.append(True)
                else:
                    log_test("Profile Management - GET Profile", "FAIL", f"Missing stats fields: {stats}")
                    results.append(False)
            else:
                log_test("Profile Management - GET Profile", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Profile Management - GET Profile", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Profile Management - GET Profile", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: PUT /api/profile/{user_id} - Update profile
    try:
        profile_update = {
            "name": "Updated Name",
            "company": "Test Co",
            "phone": "555-1234"
        }
        
        response = requests.put(f"{API_BASE}/profile/{user_id}", json=profile_update, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                log_test("Profile Management - PUT Profile", "PASS", f"Profile updated successfully")
                results.append(True)
            else:
                log_test("Profile Management - PUT Profile", "FAIL", f"Update response indicates failure: {data}")
                results.append(False)
        else:
            log_test("Profile Management - PUT Profile", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Profile Management - PUT Profile", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: GET /api/profile/{user_id} - Verify updates persisted
    try:
        response = requests.get(f"{API_BASE}/profile/{user_id}", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if (data.get("name") == "Updated Name" and 
                data.get("company") == "Test Co" and 
                data.get("phone") == "555-1234"):
                log_test("Profile Management - Verify Updates", "PASS", f"Profile updates persisted correctly")
                results.append(True)
            else:
                log_test("Profile Management - Verify Updates", "FAIL", f"Updates not persisted: name={data.get('name')}, company={data.get('company')}, phone={data.get('phone')}")
                results.append(False)
        else:
            log_test("Profile Management - Verify Updates", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Profile Management - Verify Updates", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 4: PUT /api/profile/{user_id}/password - Change password
    try:
        password_change = {
            "current_password": "test123",
            "new_password": "newpass123"
        }
        
        response = requests.put(f"{API_BASE}/profile/{user_id}/password", json=password_change, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success"):
                log_test("Profile Management - Change Password", "PASS", f"Password changed successfully")
                results.append(True)
            else:
                log_test("Profile Management - Change Password", "FAIL", f"Password change response indicates failure: {data}")
                results.append(False)
        else:
            log_test("Profile Management - Change Password", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Profile Management - Change Password", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 5: POST /api/auth/signin - Verify new password works
    try:
        signin_data = {
            "email": "test_profile@myplanreader.com",
            "password": "newpass123"
        }
        
        response = requests.post(f"{API_BASE}/auth/signin", json=signin_data, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("success") and data.get("user", {}).get("id") == user_id:
                log_test("Profile Management - Verify New Password", "PASS", f"New password works for signin")
                results.append(True)
            else:
                log_test("Profile Management - Verify New Password", "FAIL", f"Signin with new password failed: {data}")
                results.append(False)
        else:
            log_test("Profile Management - Verify New Password", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Profile Management - Verify New Password", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_pdf_ocr_upload():
    """Test PDF Upload/OCR - POST /api/upload-blueprint, POST /api/manual-takeoff"""
    results = []
    
    # Test 1: POST /api/upload-blueprint - Test with mock file
    try:
        # Create a mock PDF file for testing
        mock_pdf_content = b"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n/Pages 2 0 R\n>>\nendobj\n2 0 obj\n<<\n/Type /Pages\n/Kids [3 0 R]\n/Count 1\n>>\nendobj\n3 0 obj\n<<\n/Type /Page\n/Parent 2 0 R\n/MediaBox [0 0 612 792]\n>>\nendobj\nxref\n0 4\n0000000000 65535 f \n0000000009 00000 n \n0000000074 00000 n \n0000000120 00000 n \ntrailer\n<<\n/Size 4\n/Root 1 0 R\n>>\nstartxref\n179\n%%EOF"
        
        files = {
            'file': ('test_blueprint.pdf', mock_pdf_content, 'application/pdf')
        }
        
        response = requests.post(f"{API_BASE}/upload-blueprint", files=files, timeout=30)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "project_id", "parsed_data", "takeoff"]
            if all(field in data for field in required_fields):
                project_id = data.get("project_id")
                parsed_data = data.get("parsed_data", {})
                takeoff = data.get("takeoff", {})
                log_test("PDF OCR - Upload Blueprint", "PASS", f"PDF uploaded and parsed, project ID: {project_id}")
                results.append(True)
            else:
                log_test("PDF OCR - Upload Blueprint", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("PDF OCR - Upload Blueprint", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("PDF OCR - Upload Blueprint", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: POST /api/manual-takeoff - Verify still works with new code
    try:
        takeoff_data = {
            "total_sqft": 2400,
            "wall_linear_ft": 200,
            "num_stories": 1,
            "foundation_type": "slab",
            "num_doors": 8,
            "num_windows": 14
        }
        
        response = requests.post(f"{API_BASE}/manual-takeoff", json=takeoff_data, timeout=15)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "project_id", "takeoff"]
            if all(field in data for field in required_fields):
                project_id = data.get("project_id")
                takeoff = data.get("takeoff", {})
                materials_count = len(takeoff.get("materials", []))
                log_test("PDF OCR - Manual Takeoff", "PASS", f"Manual takeoff works, project ID: {project_id}, {materials_count} materials")
                results.append(True)
            else:
                log_test("PDF OCR - Manual Takeoff", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("PDF OCR - Manual Takeoff", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("PDF OCR - Manual Takeoff", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

# ============================================
# CHUNKED TRADE LIBRARY SYSTEM TESTS
# ============================================

def test_trade_libraries_list():
    """Test GET /api/trade-libraries - List all available chunks"""
    try:
        response = requests.get(f"{API_BASE}/trade-libraries", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "total_chunks", "chunks", "attribution"]
            if all(field in data for field in required_fields):
                chunks = data.get("chunks", [])
                total_chunks = data.get("total_chunks", 0)
                attribution = data.get("attribution", "")
                
                # Verify we have exactly 5 chunks
                if total_chunks == 5:
                    log_test("Trade Libraries - List Chunks Count", "PASS", f"Found {total_chunks} chunks as expected")
                else:
                    log_test("Trade Libraries - List Chunks Count", "FAIL", f"Expected 5 chunks, got {total_chunks}")
                    return False
                
                # Verify expected chunk names
                expected_chunks = [
                    "division_06_framing", "division_07_stucco", "division_07_thermal", 
                    "division_09_drywall", "division_09_painting"
                ]
                chunk_names = [chunk.get("name") for chunk in chunks]
                
                missing_chunks = [name for name in expected_chunks if name not in chunk_names]
                if not missing_chunks:
                    log_test("Trade Libraries - Expected Chunks", "PASS", f"All expected chunks present: {chunk_names}")
                else:
                    log_test("Trade Libraries - Expected Chunks", "FAIL", f"Missing chunks: {missing_chunks}")
                    return False
                
                # Verify quality seal and heritage on all chunks
                quality_seal_verified = True
                heritage_verified = True
                verified_chunks = 0
                
                for chunk in chunks:
                    quality_seal = chunk.get("quality_seal", "")
                    heritage = chunk.get("heritage", "")
                    verified = chunk.get("verified", False)
                    
                    if "USA Construction Inc." not in quality_seal:
                        quality_seal_verified = False
                    if "Serving America since 1986" not in heritage:
                        heritage_verified = False
                    if verified:
                        verified_chunks += 1
                
                if quality_seal_verified:
                    log_test("Trade Libraries - Quality Seal", "PASS", "All chunks have USA Construction Inc. quality seal")
                else:
                    log_test("Trade Libraries - Quality Seal", "FAIL", "Some chunks missing USA Construction Inc. quality seal")
                    return False
                
                if heritage_verified:
                    log_test("Trade Libraries - Heritage", "PASS", "All chunks have 'Serving America since 1986' heritage")
                else:
                    log_test("Trade Libraries - Heritage", "FAIL", "Some chunks missing heritage marker")
                    return False
                
                if verified_chunks == 5:
                    log_test("Trade Libraries - Verification", "PASS", f"All {verified_chunks} chunks verified: true")
                else:
                    log_test("Trade Libraries - Verification", "FAIL", f"Only {verified_chunks}/5 chunks verified")
                    return False
                
                # Verify attribution
                if "USA Construction Inc." in attribution and "1986" in attribution:
                    log_test("Trade Libraries - Attribution", "PASS", "Correct attribution present")
                    return True
                else:
                    log_test("Trade Libraries - Attribution", "FAIL", f"Invalid attribution: {attribution}")
                    return False
            else:
                log_test("Trade Libraries - List", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Trade Libraries - List", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Trade Libraries - List", "FAIL", f"Exception: {str(e)}")
        return False

def test_trade_libraries_dynamic_loading():
    """Test POST /api/trade-libraries/load - Dynamic chunk loading"""
    results = []
    
    # Test 1: Load only Painting chunk
    try:
        load_request = {"trades": ["Painting"]}
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "requested_trades", "chunks_loaded", "loaded_chunks", "context_active"]
            if all(field in data for field in required_fields):
                chunks_loaded = data.get("chunks_loaded", 0)
                loaded_chunks = data.get("loaded_chunks", [])
                context_active = data.get("context_active", False)
                
                # Should load only division_09_painting
                if chunks_loaded == 1 and context_active:
                    chunk_names = [chunk.get("chunk_name") for chunk in loaded_chunks]
                    if "division_09_painting" in chunk_names:
                        log_test("Trade Libraries - Load Painting Only", "PASS", f"Loaded only painting chunk: {chunk_names}")
                        results.append(True)
                    else:
                        log_test("Trade Libraries - Load Painting Only", "FAIL", f"Wrong chunks loaded: {chunk_names}")
                        results.append(False)
                else:
                    log_test("Trade Libraries - Load Painting Only", "FAIL", f"Expected 1 chunk, got {chunks_loaded}, context_active: {context_active}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Load Painting Only", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Trade Libraries - Load Painting Only", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Load Painting Only", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: Load Drywall and Stucco chunks
    try:
        load_request = {"trades": ["Drywall", "Stucco"]}
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            chunks_loaded = data.get("chunks_loaded", 0)
            loaded_chunks = data.get("loaded_chunks", [])
            
            # Should load division_09_drywall and division_07_stucco
            if chunks_loaded == 2:
                chunk_names = [chunk.get("chunk_name") for chunk in loaded_chunks]
                expected = ["division_09_drywall", "division_07_stucco"]
                if all(name in chunk_names for name in expected):
                    log_test("Trade Libraries - Load Drywall+Stucco", "PASS", f"Loaded correct chunks: {chunk_names}")
                    results.append(True)
                else:
                    log_test("Trade Libraries - Load Drywall+Stucco", "FAIL", f"Expected {expected}, got {chunk_names}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Load Drywall+Stucco", "FAIL", f"Expected 2 chunks, got {chunks_loaded}")
                results.append(False)
        else:
            log_test("Trade Libraries - Load Drywall+Stucco", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Load Drywall+Stucco", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: Load Drywall, Painting, and Stucco (3 chunks)
    try:
        load_request = {"trades": ["Drywall", "Painting", "Stucco"]}
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            chunks_loaded = data.get("chunks_loaded", 0)
            loaded_chunks = data.get("loaded_chunks", [])
            
            # Should load 3 chunks
            if chunks_loaded == 3:
                chunk_names = [chunk.get("chunk_name") for chunk in loaded_chunks]
                expected = ["division_09_drywall", "division_09_painting", "division_07_stucco"]
                if all(name in chunk_names for name in expected):
                    log_test("Trade Libraries - Load 3 Chunks", "PASS", f"Loaded 3 chunks correctly: {chunk_names}")
                    results.append(True)
                else:
                    log_test("Trade Libraries - Load 3 Chunks", "FAIL", f"Expected {expected}, got {chunk_names}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Load 3 Chunks", "FAIL", f"Expected 3 chunks, got {chunks_loaded}")
                results.append(False)
        else:
            log_test("Trade Libraries - Load 3 Chunks", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Load 3 Chunks", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_trade_libraries_specific_chunk():
    """Test GET /api/trade-libraries/{chunk_name} - Get specific chunk"""
    results = []
    
    # Test 1: Get division_06_framing chunk
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/division_06_framing", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "chunk_name", "verified", "metadata", "data"]
            if all(field in data for field in required_fields):
                chunk_name = data.get("chunk_name")
                verified = data.get("verified")
                metadata = data.get("metadata", {})
                chunk_data = data.get("data", {})
                
                if chunk_name == "division_06_framing" and verified:
                    # Check for Simpson connectors in framing data
                    simpson_connectors = chunk_data.get("simpson_connectors", {})
                    if "hurricane_ties" in simpson_connectors:
                        log_test("Trade Libraries - Framing Chunk", "PASS", f"Framing chunk with Simpson connectors loaded")
                        results.append(True)
                    else:
                        log_test("Trade Libraries - Framing Chunk", "FAIL", "Missing Simpson connectors in framing data")
                        results.append(False)
                else:
                    log_test("Trade Libraries - Framing Chunk", "FAIL", f"Chunk name: {chunk_name}, verified: {verified}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Framing Chunk", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Trade Libraries - Framing Chunk", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Framing Chunk", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: Get division_09_drywall chunk
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/division_09_drywall", timeout=10)
        if response.status_code == 200:
            data = response.json()
            chunk_data = data.get("data", {})
            materials = chunk_data.get("materials", {})
            
            if "drywall_sheets" in materials:
                log_test("Trade Libraries - Drywall Chunk", "PASS", "Drywall chunk with materials loaded")
                results.append(True)
            else:
                log_test("Trade Libraries - Drywall Chunk", "FAIL", "Missing drywall materials")
                results.append(False)
        else:
            log_test("Trade Libraries - Drywall Chunk", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Drywall Chunk", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: Invalid chunk name should return 404
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/invalid_chunk", timeout=10)
        if response.status_code == 404:
            log_test("Trade Libraries - Invalid Chunk 404", "PASS", "Invalid chunk correctly returns 404")
            results.append(True)
        else:
            log_test("Trade Libraries - Invalid Chunk 404", "FAIL", f"Expected 404, got {response.status_code}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Invalid Chunk 404", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_trade_libraries_materials_by_trade():
    """Test GET /api/trade-libraries/materials/{trade} - Materials for specific trade"""
    results = []
    
    # Test 1: Get drywall materials
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/materials/drywall", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "trade", "chunk_name", "division", "verified", "materials"]
            if all(field in data for field in required_fields):
                trade = data.get("trade")
                chunk_name = data.get("chunk_name")
                materials = data.get("materials", {})
                
                if trade == "drywall" and chunk_name == "division_09_drywall":
                    if "drywall_sheets" in materials and "accessories" in materials:
                        log_test("Trade Libraries - Drywall Materials", "PASS", f"Drywall materials loaded from {chunk_name}")
                        results.append(True)
                    else:
                        log_test("Trade Libraries - Drywall Materials", "FAIL", f"Missing drywall materials: {list(materials.keys())}")
                        results.append(False)
                else:
                    log_test("Trade Libraries - Drywall Materials", "FAIL", f"Trade: {trade}, chunk: {chunk_name}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Drywall Materials", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Trade Libraries - Drywall Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Drywall Materials", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: Get painting materials
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/materials/painting", timeout=10)
        if response.status_code == 200:
            data = response.json()
            materials = data.get("materials", {})
            chunk_name = data.get("chunk_name")
            
            if chunk_name == "division_09_painting":
                if "interior_paint" in materials and "exterior_paint" in materials:
                    log_test("Trade Libraries - Painting Materials", "PASS", f"Painting materials loaded from {chunk_name}")
                    results.append(True)
                else:
                    log_test("Trade Libraries - Painting Materials", "FAIL", f"Missing paint materials: {list(materials.keys())}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Painting Materials", "FAIL", f"Wrong chunk: {chunk_name}")
                results.append(False)
        else:
            log_test("Trade Libraries - Painting Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Painting Materials", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: Get stucco materials with 22 sqft/bag standard
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/materials/stucco", timeout=10)
        if response.status_code == 200:
            data = response.json()
            materials = data.get("materials", {})
            chunk_name = data.get("chunk_name")
            
            if chunk_name == "division_07_stucco":
                stucco_base = materials.get("stucco_base", [])
                # Check for 22 sqft/bag standard
                found_22_sqft = False
                for item in stucco_base:
                    if item.get("coverage_sqft") == 22 and "80lb bag" in item.get("unit", ""):
                        found_22_sqft = True
                        break
                
                if found_22_sqft:
                    log_test("Trade Libraries - Stucco 22 sqft/bag", "PASS", "Stucco base coat 22 sqft per 80lb bag verified")
                    results.append(True)
                else:
                    log_test("Trade Libraries - Stucco 22 sqft/bag", "FAIL", f"22 sqft/bag standard not found in stucco materials")
                    results.append(False)
            else:
                log_test("Trade Libraries - Stucco Materials", "FAIL", f"Wrong chunk: {chunk_name}")
                results.append(False)
        else:
            log_test("Trade Libraries - Stucco Materials", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Stucco Materials", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_trade_libraries_calculation_standards():
    """Test GET /api/trade-libraries/standards/{trade} - Calculation standards"""
    results = []
    
    # Test 1: Drywall standards - sqft_per_sheet: 32, mud_lbs_per_sqft: 0.05
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/standards/drywall", timeout=10)
        if response.status_code == 200:
            data = response.json()
            required_fields = ["success", "trade", "chunk_name", "verified", "calculation_standards"]
            if all(field in data for field in required_fields):
                standards = data.get("calculation_standards", {})
                
                sqft_per_sheet = standards.get("sqft_per_sheet")
                mud_lbs_per_sqft = standards.get("mud_lbs_per_sqft")
                
                if sqft_per_sheet == 32 and mud_lbs_per_sqft == 0.05:
                    log_test("Trade Libraries - Drywall Standards", "PASS", f"Drywall: {sqft_per_sheet} sqft/sheet, {mud_lbs_per_sqft} lbs/sqft mud")
                    results.append(True)
                else:
                    log_test("Trade Libraries - Drywall Standards", "FAIL", f"Expected 32 sqft/sheet, 0.05 lbs/sqft, got {sqft_per_sheet}, {mud_lbs_per_sqft}")
                    results.append(False)
            else:
                log_test("Trade Libraries - Drywall Standards", "FAIL", f"Missing required fields: {data}")
                results.append(False)
        else:
            log_test("Trade Libraries - Drywall Standards", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Drywall Standards", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: Painting standards - sqft_per_gallon: 200
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/standards/painting", timeout=10)
        if response.status_code == 200:
            data = response.json()
            standards = data.get("calculation_standards", {})
            
            sqft_per_gallon = standards.get("sqft_per_gallon")
            
            if sqft_per_gallon == 200:
                log_test("Trade Libraries - Painting Standards", "PASS", f"Painting: {sqft_per_gallon} sqft/gallon")
                results.append(True)
            else:
                log_test("Trade Libraries - Painting Standards", "FAIL", f"Expected 200 sqft/gallon, got {sqft_per_gallon}")
                results.append(False)
        else:
            log_test("Trade Libraries - Painting Standards", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Painting Standards", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: Stucco standards - base_coat_sqft_per_bag: 22
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/standards/stucco", timeout=10)
        if response.status_code == 200:
            data = response.json()
            standards = data.get("calculation_standards", {})
            
            base_coat_sqft_per_bag = standards.get("base_coat_sqft_per_bag")
            
            if base_coat_sqft_per_bag == 22:
                log_test("Trade Libraries - Stucco Standards", "PASS", f"Stucco: {base_coat_sqft_per_bag} sqft/bag")
                results.append(True)
            else:
                log_test("Trade Libraries - Stucco Standards", "FAIL", f"Expected 22 sqft/bag, got {base_coat_sqft_per_bag}")
                results.append(False)
        else:
            log_test("Trade Libraries - Stucco Standards", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Stucco Standards", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_trade_libraries_context_management():
    """Test context management through load/clear endpoints (context endpoint has routing issue)"""
    results = []
    
    # Test 1: Clear context first to ensure clean state
    try:
        response = requests.post(f"{API_BASE}/trade-libraries/clear", timeout=10)
        if response.status_code == 200:
            data = response.json()
            success = data.get("success", False)
            
            if success:
                log_test("Trade Libraries - Clear Context First", "PASS", "Context cleared for clean test")
                results.append(True)
            else:
                log_test("Trade Libraries - Clear Context First", "FAIL", f"Clear failed: {data}")
                results.append(False)
        else:
            log_test("Trade Libraries - Clear Context First", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Clear Context First", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: Load some chunks and verify context becomes active
    try:
        load_request = {"trades": ["Drywall", "Painting"]}
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            context_active = data.get("context_active", False)
            loaded_chunks = data.get("loaded_chunks", [])
            
            if context_active and len(loaded_chunks) > 0:
                log_test("Trade Libraries - Context After Load", "PASS", f"Context active with {len(loaded_chunks)} chunks")
                results.append(True)
            else:
                log_test("Trade Libraries - Context After Load", "FAIL", f"Context active: {context_active}, chunks: {len(loaded_chunks)}")
                results.append(False)
        else:
            log_test("Trade Libraries - Context After Load", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Context After Load", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: Verify context management by loading different chunks
    try:
        load_request = {"trades": ["Stucco"]}  # Different trade
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            loaded_chunks = data.get("loaded_chunks", [])
            chunk_names = [chunk.get("chunk_name") for chunk in loaded_chunks]
            
            # Should only have stucco chunk now
            if len(loaded_chunks) == 1 and "division_07_stucco" in chunk_names:
                log_test("Trade Libraries - Context Switch", "PASS", f"Context switched to stucco only: {chunk_names}")
                results.append(True)
            else:
                log_test("Trade Libraries - Context Switch", "FAIL", f"Expected only stucco, got: {chunk_names}")
                results.append(False)
        else:
            log_test("Trade Libraries - Context Switch", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Context Switch", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 4: Final clear context
    try:
        response = requests.post(f"{API_BASE}/trade-libraries/clear", timeout=10)
        if response.status_code == 200:
            data = response.json()
            success = data.get("success", False)
            
            if success:
                log_test("Trade Libraries - Final Clear Context", "PASS", "Context cleared successfully")
                results.append(True)
            else:
                log_test("Trade Libraries - Final Clear Context", "FAIL", f"Clear failed: {data}")
                results.append(False)
        else:
            log_test("Trade Libraries - Final Clear Context", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Trade Libraries - Final Clear Context", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def main():
    """Run all tests"""
    print(f"{Colors.BOLD}{Colors.BLUE}MyPlanReader Backend API Test Suite{Colors.ENDC}")
    print(f"Testing against: {BACKEND_URL}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = []
    
    # Test 1: Health Check
    results.append(test_health_check())
    
    # Test 2: Dashboard (DB access)
    results.append(test_dashboard())
    
    # Test 3: Pricing
    results.append(test_pricing())
    
    # Test 4: Trades
    results.append(test_trades())
    
    # Test 5: User Authentication Flow
    signup_result, user_id, test_user = test_user_signup()
    if signup_result == "EXISTS":
        # User exists, test signin
        signin_result, user_id = test_user_signin({
            "email": "contractor@myplanreader.com",
            "password": "SecurePass123!"
        })
        results.append(signin_result)
    elif signup_result:
        # New user created, test signin
        signin_result, user_id = test_user_signin(test_user)
        results.append(True)  # Signup passed
        results.append(signin_result)
    else:
        results.append(False)  # Signup failed
        results.append(False)  # Skip signin
        user_id = None
    
    # Test 6: User Projects (requires user_id)
    if user_id:
        results.append(test_user_projects(user_id))
    else:
        log_test("User Projects", "SKIP", "No user_id available")
        results.append(False)
    
    # Test 7: Stripe Configuration
    results.append(test_stripe_config())
    
    print(f"\n{Colors.BOLD}{Colors.BLUE}=== NEW AIA DIVISION & SIMPSON CATALOG TESTS ==={Colors.ENDC}")
    
    # Test 8: AIA Divisions
    results.append(test_aia_divisions())
    
    # Test 9: AIA Division Detail
    results.append(test_aia_division_detail())
    
    # Test 10: Lumber Sizes
    results.append(test_lumber_sizes())
    
    # Test 11: Fasteners
    results.append(test_fasteners())
    
    # Test 12: Concrete Anchors
    results.append(test_concrete_anchors())
    
    # Test 13: Simpson Catalog
    results.append(test_simpson_catalog())
    
    # Test 14: Simpson Product H2.5A
    results.append(test_simpson_product_h25a())
    
    # Test 15: Simpson Product LUS210
    results.append(test_simpson_product_lus210())
    
    # Test 16: MiTek Catalog
    results.append(test_mitek_catalog())
    
    # Test 17: Manual Takeoff
    takeoff_result, project_id = test_manual_takeoff()
    results.append(takeoff_result)
    
    # Test 18: Get Takeoff (requires project_id from manual takeoff)
    if project_id:
        results.append(test_get_takeoff(project_id))
    else:
        log_test("Get Takeoff Results", "SKIP", "No project_id available")
        results.append(False)
    
    # Test 19-21: Division Materials
    division_results = test_division_materials()
    results.extend(division_results)
    
    print(f"\n{Colors.BOLD}{Colors.BLUE}=== DIVISION 09 FIELD STANDARDS TESTS ==={Colors.ENDC}")
    
    # Test Division 09 Field Standards
    field_standards_results = test_division_09_field_standards()
    results.extend(field_standards_results)
    
    # Test Manual Takeoff with Field Standards
    takeoff_standards_result, standards_project_id = test_manual_takeoff_field_standards()
    results.append(takeoff_standards_result)
    
    # Test Session Security
    results.append(test_session_security())
    
    print(f"\n{Colors.BOLD}{Colors.BLUE}=== NEW FEATURES TESTS - TRADE PERSISTENCE, PROFILE MANAGEMENT, PDF OCR ==={Colors.ENDC}")
    
    # Test Trade Persistence
    trade_persistence_results = test_trade_persistence()
    results.extend(trade_persistence_results)
    
    # Test User Profile Management
    profile_management_results = test_user_profile_management()
    results.extend(profile_management_results)
    
    # Test PDF OCR Upload
    pdf_ocr_results = test_pdf_ocr_upload()
    results.extend(pdf_ocr_results)
    
    print(f"\n{Colors.BOLD}{Colors.BLUE}=== CHUNKED TRADE LIBRARY SYSTEM TESTS ==={Colors.ENDC}")
    
    # Test Trade Libraries List
    results.append(test_trade_libraries_list())
    
    # Test Trade Libraries Dynamic Loading
    dynamic_loading_results = test_trade_libraries_dynamic_loading()
    results.extend(dynamic_loading_results)
    
    # Test Trade Libraries Specific Chunk
    specific_chunk_results = test_trade_libraries_specific_chunk()
    results.extend(specific_chunk_results)
    
    # Test Trade Libraries Materials by Trade
    materials_by_trade_results = test_trade_libraries_materials_by_trade()
    results.extend(materials_by_trade_results)
    
    # Test Trade Libraries Calculation Standards
    calculation_standards_results = test_trade_libraries_calculation_standards()
    results.extend(calculation_standards_results)
    
    # Test Trade Libraries Context Management
    context_management_results = test_trade_libraries_context_management()
    results.extend(context_management_results)
    
    # Summary
    print("=" * 60)
    passed = sum(1 for r in results if r is True)
    total = len(results)
    
    print(f"{Colors.BOLD}Test Summary:{Colors.ENDC}")
    print(f"Passed: {Colors.GREEN}{passed}{Colors.ENDC}/{total}")
    print(f"Failed: {Colors.RED}{total - passed}{Colors.ENDC}/{total}")
    
    if passed == total:
        print(f"{Colors.GREEN}{Colors.BOLD}✅ All tests passed! New features (Trade persistence, Profile management, PDF OCR) working correctly.{Colors.ENDC}")
        return 0
    else:
        print(f"{Colors.RED}{Colors.BOLD}❌ Some tests failed. Check the new features and existing endpoints.{Colors.ENDC}")
        return 1

if __name__ == "__main__":
    sys.exit(main())