"""
Quick script to test and setup Firebase connection.
Run this to verify your Firebase configuration is working.
"""

import os
import sys
from dotenv import load_dotenv

def main():
    print("🔧 Firebase Setup Check")
    print("="*50)
    
    # Load .env file
    load_dotenv()
    print("✅ .env file loaded")
    
    # Check environment variables
    print("\n📋 Checking environment variables:")
    
    json_var = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON") or os.environ.get("FIREBASE_CREDENTIALS")
    file_var = os.environ.get("FIREBASE_SERVICE_ACCOUNT_FILE") or os.environ.get("FIREBASE_CREDENTIALS_PATH")
    
    if json_var:
        print("✅ FIREBASE_SERVICE_ACCOUNT_JSON: Set")
        # Check if JSON is valid
        try:
            import json
            json.loads(json_var)
            print("   ✅ JSON is valid")
        except:
            print("   ❌ JSON is invalid - check formatting")
            print("   Make sure it's a single line with double quotes")
    
    if file_var:
        print(f"✅ FIREBASE_SERVICE_ACCOUNT_FILE: {file_var}")
        if os.path.exists(file_var):
            print(f"   ✅ File exists at: {file_var}")
        else:
            print(f"   ❌ File not found at: {file_var}")
            print(f"   Current directory: {os.getcwd()}")
    
    if not json_var and not file_var:
        print("❌ No Firebase credentials found!")
        print("\nPlease set either:")
        print("  - FIREBASE_SERVICE_ACCOUNT_JSON (recommended)")
        print("  - FIREBASE_SERVICE_ACCOUNT_FILE (path to file)")
        print("\nSee .env.example for details.")
        return
    
    print("\n🔗 Testing Firebase connection...")
    
    try:
        from firebase_config import get_db, test_connection
        
        db = get_db()
        print("✅ Firebase initialized!")
        
        # Run connection test
        if test_connection():
            print("✅ Firebase connection test passed!")
            print("\n🎉 Firebase is ready to use!")
        else:
            print("❌ Firebase connection test failed")
            
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure firebase_config.py is in the same directory")
    except Exception as e:
        print(f"❌ Error: {e}")
        print("\nCommon issues:")
        print("1. Invalid JSON format - make sure it's a single line")
        print("2. Wrong project ID or permissions")
        print("3. Service account doesn't have Firestore access")
        print("4. Internet connection issues")

if __name__ == "__main__":
    main()