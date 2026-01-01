#!/usr/bin/env python3
"""
Trade Libraries System Test Suite
=================================
VERIFIED FIELD STANDARDS BY USA CONSTRUCTION INC.
Serving America Since 1986

Comprehensive testing of the new Chunked Trade Library System for MyPlanReader™.
Tests all endpoints and verifies field standards compliance.
"""

import requests
import json
import sys
import os
from datetime import datetime

# Get backend URL from environment
BACKEND_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://blueprint-pro-11.preview.emergentagent.com')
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
                if total_chunks != 5:
                    log_test("Trade Libraries - List Chunks Count", "FAIL", f"Expected 5 chunks, got {total_chunks}")
                    return False
                
                # Verify expected chunk names
                expected_chunks = [
                    "division_06_framing", "division_07_stucco", "division_07_thermal", 
                    "division_09_drywall", "division_09_painting"
                ]
                chunk_names = [chunk.get("name") for chunk in chunks]
                
                missing_chunks = [name for name in expected_chunks if name not in chunk_names]
                if missing_chunks:
                    log_test("Trade Libraries - Expected Chunks", "FAIL", f"Missing chunks: {missing_chunks}")
                    return False
                
                # Verify quality seal and heritage on all chunks
                for chunk in chunks:
                    quality_seal = chunk.get("quality_seal", "")
                    heritage = chunk.get("heritage", "")
                    verified = chunk.get("verified", False)
                    
                    if "USA Construction Inc." not in quality_seal:
                        log_test("Trade Libraries - Quality Seal", "FAIL", f"Chunk {chunk.get('name')} missing USA Construction Inc. quality seal")
                        return False
                    if "Serving America since 1986" not in heritage:
                        log_test("Trade Libraries - Heritage", "FAIL", f"Chunk {chunk.get('name')} missing heritage marker")
                        return False
                    if not verified:
                        log_test("Trade Libraries - Verification", "FAIL", f"Chunk {chunk.get('name')} not verified")
                        return False
                
                # Verify attribution
                if "USA Construction Inc." not in attribution or "1986" not in attribution:
                    log_test("Trade Libraries - Attribution", "FAIL", f"Invalid attribution: {attribution}")
                    return False
                
                log_test("Trade Libraries - List All Checks", "PASS", f"All 5 chunks verified with correct quality seals and heritage")
                return True
            else:
                log_test("Trade Libraries - List", "FAIL", f"Missing required fields: {data}")
                return False
        else:
            log_test("Trade Libraries - List", "FAIL", f"HTTP {response.status_code}: {response.text}")
            return False
    except Exception as e:
        log_test("Trade Libraries - List", "FAIL", f"Exception: {str(e)}")
        return False

def test_dynamic_loading():
    """Test POST /api/trade-libraries/load - Dynamic chunk loading"""
    test_cases = [
        {
            "name": "Load Painting Only",
            "trades": ["Painting"],
            "expected_chunks": ["division_09_painting"],
            "expected_count": 1
        },
        {
            "name": "Load Drywall and Stucco",
            "trades": ["Drywall", "Stucco"],
            "expected_chunks": ["division_09_drywall", "division_07_stucco"],
            "expected_count": 2
        },
        {
            "name": "Load Three Trades",
            "trades": ["Drywall", "Painting", "Stucco"],
            "expected_chunks": ["division_09_drywall", "division_09_painting", "division_07_stucco"],
            "expected_count": 3
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        try:
            load_request = {"trades": test_case["trades"]}
            response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                chunks_loaded = data.get("chunks_loaded", 0)
                loaded_chunks = data.get("loaded_chunks", [])
                context_active = data.get("context_active", False)
                
                if chunks_loaded == test_case["expected_count"] and context_active:
                    chunk_names = [chunk.get("chunk_name") for chunk in loaded_chunks]
                    if all(name in chunk_names for name in test_case["expected_chunks"]):
                        log_test(f"Dynamic Loading - {test_case['name']}", "PASS", f"Loaded {chunks_loaded} chunks: {chunk_names}")
                        results.append(True)
                    else:
                        log_test(f"Dynamic Loading - {test_case['name']}", "FAIL", f"Expected {test_case['expected_chunks']}, got {chunk_names}")
                        results.append(False)
                else:
                    log_test(f"Dynamic Loading - {test_case['name']}", "FAIL", f"Expected {test_case['expected_count']} chunks, got {chunks_loaded}, context_active: {context_active}")
                    results.append(False)
            else:
                log_test(f"Dynamic Loading - {test_case['name']}", "FAIL", f"HTTP {response.status_code}: {response.text}")
                results.append(False)
        except Exception as e:
            log_test(f"Dynamic Loading - {test_case['name']}", "FAIL", f"Exception: {str(e)}")
            results.append(False)
    
    return results

def test_specific_chunks():
    """Test GET /api/trade-libraries/{chunk_name} - Get specific chunk"""
    test_cases = [
        {
            "chunk_name": "division_06_framing",
            "expected_data": "simpson_connectors",
            "description": "Framing chunk with Simpson connectors"
        },
        {
            "chunk_name": "division_09_drywall",
            "expected_data": "drywall_sheets",
            "description": "Drywall chunk with materials"
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        try:
            response = requests.get(f"{API_BASE}/trade-libraries/{test_case['chunk_name']}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                chunk_data = data.get("data", {})
                verified = data.get("verified", False)
                
                if verified and test_case["expected_data"] in chunk_data:
                    log_test(f"Specific Chunk - {test_case['chunk_name']}", "PASS", test_case["description"])
                    results.append(True)
                else:
                    log_test(f"Specific Chunk - {test_case['chunk_name']}", "FAIL", f"Missing {test_case['expected_data']} or not verified")
                    results.append(False)
            else:
                log_test(f"Specific Chunk - {test_case['chunk_name']}", "FAIL", f"HTTP {response.status_code}: {response.text}")
                results.append(False)
        except Exception as e:
            log_test(f"Specific Chunk - {test_case['chunk_name']}", "FAIL", f"Exception: {str(e)}")
            results.append(False)
    
    # Test invalid chunk name (should return 404)
    try:
        response = requests.get(f"{API_BASE}/trade-libraries/invalid_chunk", timeout=10)
        if response.status_code == 404:
            log_test("Specific Chunk - Invalid 404", "PASS", "Invalid chunk correctly returns 404")
            results.append(True)
        else:
            log_test("Specific Chunk - Invalid 404", "FAIL", f"Expected 404, got {response.status_code}")
            results.append(False)
    except Exception as e:
        log_test("Specific Chunk - Invalid 404", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def test_materials_by_trade():
    """Test GET /api/trade-libraries/materials/{trade} - Materials for specific trade"""
    test_cases = [
        {
            "trade": "drywall",
            "expected_chunk": "division_09_drywall",
            "expected_materials": ["drywall_sheets", "accessories"]
        },
        {
            "trade": "painting",
            "expected_chunk": "division_09_painting",
            "expected_materials": ["interior_paint", "exterior_paint"]
        },
        {
            "trade": "stucco",
            "expected_chunk": "division_07_stucco",
            "expected_materials": ["stucco_base"],
            "verify_22_sqft": True
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        try:
            response = requests.get(f"{API_BASE}/trade-libraries/materials/{test_case['trade']}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                chunk_name = data.get("chunk_name")
                materials = data.get("materials", {})
                verified = data.get("verified", False)
                
                if chunk_name == test_case["expected_chunk"] and verified:
                    if all(mat in materials for mat in test_case["expected_materials"]):
                        # Special check for stucco 22 sqft/bag standard
                        if test_case.get("verify_22_sqft"):
                            stucco_base = materials.get("stucco_base", [])
                            found_22_sqft = any(item.get("coverage_sqft") == 22 and "80lb bag" in item.get("unit", "") for item in stucco_base)
                            if found_22_sqft:
                                log_test(f"Materials - {test_case['trade']} (22 sqft/bag)", "PASS", f"Stucco 22 sqft per 80lb bag verified")
                                results.append(True)
                            else:
                                log_test(f"Materials - {test_case['trade']} (22 sqft/bag)", "FAIL", "22 sqft/bag standard not found")
                                results.append(False)
                        else:
                            log_test(f"Materials - {test_case['trade']}", "PASS", f"Materials loaded from {chunk_name}")
                            results.append(True)
                    else:
                        log_test(f"Materials - {test_case['trade']}", "FAIL", f"Missing materials: {test_case['expected_materials']}")
                        results.append(False)
                else:
                    log_test(f"Materials - {test_case['trade']}", "FAIL", f"Wrong chunk: {chunk_name} or not verified")
                    results.append(False)
            else:
                log_test(f"Materials - {test_case['trade']}", "FAIL", f"HTTP {response.status_code}: {response.text}")
                results.append(False)
        except Exception as e:
            log_test(f"Materials - {test_case['trade']}", "FAIL", f"Exception: {str(e)}")
            results.append(False)
    
    return results

def test_calculation_standards():
    """Test GET /api/trade-libraries/standards/{trade} - Calculation standards"""
    test_cases = [
        {
            "trade": "drywall",
            "expected_standards": {"sqft_per_sheet": 32, "mud_lbs_per_sqft": 0.05}
        },
        {
            "trade": "painting",
            "expected_standards": {"sqft_per_gallon": 200}
        },
        {
            "trade": "stucco",
            "expected_standards": {"base_coat_sqft_per_bag": 22}
        }
    ]
    
    results = []
    
    for test_case in test_cases:
        try:
            response = requests.get(f"{API_BASE}/trade-libraries/standards/{test_case['trade']}", timeout=10)
            if response.status_code == 200:
                data = response.json()
                standards = data.get("calculation_standards", {})
                verified = data.get("verified", False)
                
                if verified:
                    all_standards_match = True
                    for key, expected_value in test_case["expected_standards"].items():
                        if standards.get(key) != expected_value:
                            all_standards_match = False
                            break
                    
                    if all_standards_match:
                        standards_str = ", ".join([f"{k}: {v}" for k, v in test_case["expected_standards"].items()])
                        log_test(f"Standards - {test_case['trade']}", "PASS", f"Verified standards: {standards_str}")
                        results.append(True)
                    else:
                        log_test(f"Standards - {test_case['trade']}", "FAIL", f"Standards mismatch: expected {test_case['expected_standards']}, got {standards}")
                        results.append(False)
                else:
                    log_test(f"Standards - {test_case['trade']}", "FAIL", "Not verified")
                    results.append(False)
            else:
                log_test(f"Standards - {test_case['trade']}", "FAIL", f"HTTP {response.status_code}: {response.text}")
                results.append(False)
        except Exception as e:
            log_test(f"Standards - {test_case['trade']}", "FAIL", f"Exception: {str(e)}")
            results.append(False)
    
    return results

def test_context_management():
    """Test context management through load/clear endpoints"""
    results = []
    
    # Test 1: Clear context first
    try:
        response = requests.post(f"{API_BASE}/trade-libraries/clear", timeout=10)
        if response.status_code == 200 and response.json().get("success"):
            log_test("Context - Clear", "PASS", "Context cleared")
            results.append(True)
        else:
            log_test("Context - Clear", "FAIL", f"Clear failed: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Context - Clear", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 2: Load chunks and verify context
    try:
        load_request = {"trades": ["Drywall", "Painting"]}
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            context_active = data.get("context_active", False)
            loaded_chunks = data.get("loaded_chunks", [])
            
            if context_active and len(loaded_chunks) == 2:
                log_test("Context - Load and Activate", "PASS", f"Context active with {len(loaded_chunks)} chunks")
                results.append(True)
            else:
                log_test("Context - Load and Activate", "FAIL", f"Context active: {context_active}, chunks: {len(loaded_chunks)}")
                results.append(False)
        else:
            log_test("Context - Load and Activate", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Context - Load and Activate", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    # Test 3: Context switching
    try:
        load_request = {"trades": ["Stucco"]}  # Different trade
        response = requests.post(f"{API_BASE}/trade-libraries/load", json=load_request, timeout=10)
        if response.status_code == 200:
            data = response.json()
            loaded_chunks = data.get("loaded_chunks", [])
            chunk_names = [chunk.get("chunk_name") for chunk in loaded_chunks]
            
            if len(loaded_chunks) == 1 and "division_07_stucco" in chunk_names:
                log_test("Context - Switch", "PASS", "Context switched to stucco only")
                results.append(True)
            else:
                log_test("Context - Switch", "FAIL", f"Expected only stucco, got: {chunk_names}")
                results.append(False)
        else:
            log_test("Context - Switch", "FAIL", f"HTTP {response.status_code}: {response.text}")
            results.append(False)
    except Exception as e:
        log_test("Context - Switch", "FAIL", f"Exception: {str(e)}")
        results.append(False)
    
    return results

def main():
    """Run all trade library tests"""
    print(f"{Colors.BOLD}{Colors.BLUE}Trade Libraries System Test Suite{Colors.ENDC}")
    print(f"Testing against: {BACKEND_URL}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    results = []
    
    # Test 1: List all chunks
    print(f"\n{Colors.BOLD}1. Testing Trade Libraries List API{Colors.ENDC}")
    results.append(test_trade_libraries_list())
    
    # Test 2: Dynamic loading
    print(f"\n{Colors.BOLD}2. Testing Dynamic Chunk Loading{Colors.ENDC}")
    dynamic_results = test_dynamic_loading()
    results.extend(dynamic_results)
    
    # Test 3: Specific chunks
    print(f"\n{Colors.BOLD}3. Testing Specific Chunk Access{Colors.ENDC}")
    chunk_results = test_specific_chunks()
    results.extend(chunk_results)
    
    # Test 4: Materials by trade
    print(f"\n{Colors.BOLD}4. Testing Materials by Trade{Colors.ENDC}")
    materials_results = test_materials_by_trade()
    results.extend(materials_results)
    
    # Test 5: Calculation standards
    print(f"\n{Colors.BOLD}5. Testing Calculation Standards{Colors.ENDC}")
    standards_results = test_calculation_standards()
    results.extend(standards_results)
    
    # Test 6: Context management
    print(f"\n{Colors.BOLD}6. Testing Context Management{Colors.ENDC}")
    context_results = test_context_management()
    results.extend(context_results)
    
    # Summary
    print("=" * 60)
    passed = sum(1 for r in results if r is True)
    total = len(results)
    
    print(f"{Colors.BOLD}Test Summary:{Colors.ENDC}")
    print(f"Passed: {Colors.GREEN}{passed}{Colors.ENDC}/{total}")
    print(f"Failed: {Colors.RED}{total - passed}{Colors.ENDC}/{total}")
    
    if passed == total:
        print(f"{Colors.GREEN}{Colors.BOLD}✅ All trade library tests passed!{Colors.ENDC}")
        print(f"{Colors.GREEN}Chunked Trade Library System fully functional with verified field standards.{Colors.ENDC}")
        return 0
    else:
        print(f"{Colors.RED}{Colors.BOLD}❌ Some tests failed. Check the trade library implementation.{Colors.ENDC}")
        return 1

if __name__ == "__main__":
    sys.exit(main())