"""
Helper script to format Firebase service account JSON for .env file.

Usage:
    python format_firebase_json.py
    
This will output the JSON as a single line that you can paste into your .env file.
"""

import json
import os

def format_firebase_json():
    """Format Firebase service account JSON for .env file."""
    
    # Look for the service account file in common locations
    possible_paths = [
        'serviceAccountKey.json',
        'firebase-credentials.json',
        'firebase-adminsdk.json',
        './serviceAccountKey.json',
        './firebase-credentials.json',
    ]
    
    file_path = None
    for path in possible_paths:
        if os.path.exists(path):
            file_path = path
            break
    
    if not file_path:
        print("❌ Could not find Firebase service account JSON file.")
        print("Please make sure you have downloaded the JSON file from Firebase Console.")
        print("Looking for files named: " + ", ".join(possible_paths))
        print("\nIf your file has a different name, specify it:")
        print("python format_firebase_json.py your-file-name.json")
        return
    
    try:
        # Load the JSON file
        with open(file_path, 'r') as f:
            creds = json.load(f)
        
        # Convert to single-line JSON string
        json_string = json.dumps(creds)
        
        print("\n" + "="*80)
        print("✅ Successfully formatted Firebase credentials!")
        print("="*80)
        print("\nCopy the line below and paste it into your .env file:")
        print("="*80)
        print(f"\nFIREBASE_SERVICE_ACCOUNT_JSON={json_string}\n")
        print("="*80)
        
        # Also show project info
        print(f"\n📁 Project ID: {creds.get('project_id', 'Unknown')}")
        print(f"📧 Client Email: {creds.get('client_email', 'Unknown')}")
        print("\n💡 Security Tips:")
        print("1. Never commit your .env file to version control")
        print("2. Keep your service account JSON secure")
        print("3. Use environment variables in production")
        
    except json.JSONDecodeError as e:
        print(f"❌ Error: Invalid JSON format in {file_path}")
        print(f"   Details: {e}")
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # Check if a custom file path was provided
    import sys
    if len(sys.argv) > 1:
        custom_path = sys.argv[1]
        if os.path.exists(custom_path):
            # Temporarily override the possible_paths
            possible_paths = [custom_path]
            format_firebase_json()
        else:
            print(f"❌ File not found: {custom_path}")
    else:
        format_firebase_json()