#!/usr/bin/env python3
"""
Quick test to verify the application components work correctly
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_fii_data():
    print("Testing FII data generation...")
    try:
        from src.data.fii_data import generate_mock_fii_data, upsert_fii_data
        from src.db import init_db
        
        # Initialize database
        init_db()
        
        # Generate test data
        df = generate_mock_fii_data('RELIANCE', 8)
        print(f"✓ Generated FII data: {df.shape}")
        
        # Test upsert
        rows = upsert_fii_data('RELIANCE', df)
        print(f"✓ Upserted {rows} rows successfully")
        
        return True
    except Exception as e:
        print(f"✗ FII data test failed: {e}")
        return False

def test_fii_analysis():
    print("Testing FII analysis...")
    try:
        from src.data.fii_data import generate_mock_fii_data
        from src.signals.fii_analysis import analyze_fii_investment
        
        df = generate_mock_fii_data('RELIANCE', 8)
        result = analyze_fii_investment(df)
        print(f"✓ FII analysis: {result.category} {result.arrow}")
        return True
    except Exception as e:
        print(f"✗ FII analysis test failed: {e}")
        return False

def test_business_analysis():
    print("Testing business analysis...")
    try:
        from src.signals.business_analysis import analyze_business
        
        # Mock company info
        company_info = {
            'sector': 'Technology',
            'industry': 'Software',
            'debtToEquity': 0.3,
            'currentRatio': 2.0,
            'returnOnEquity': 0.15,
            'operatingMargins': 0.20,
            'freeCashflow': 1000000000
        }
        
        result = analyze_business(company_info)
        print(f"✓ Business analysis score: {result.overall_score:.1f}/100")
        return True
    except Exception as e:
        print(f"✗ Business analysis test failed: {e}")
        return False

if __name__ == "__main__":
    print("Running application tests...\n")
    
    tests = [
        test_fii_data,
        test_fii_analysis,
        test_business_analysis
    ]
    
    passed = 0
    for test in tests:
        if test():
            passed += 1
        print()
    
    print(f"Tests completed: {passed}/{len(tests)} passed")
    
    if passed == len(tests):
        print("🎉 All tests passed! Application should work correctly.")
    else:
        print("❌ Some tests failed. Check the errors above.")


