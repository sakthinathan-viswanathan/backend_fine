"""
Firebase Admin initialization.

Supports two ways of supplying credentials (checked in this order):

1. FIREBASE_SERVICE_ACCOUNT_JSON - the full service account JSON as a
   single-line string (handy for platforms like Render/Railway where you
   paste secrets into an env var).
2. FIREBASE_CREDENTIALS - alternative name for the JSON string
3. FIREBASE_SERVICE_ACCOUNT_FILE - a path to a service-account .json file
   on disk (handy for local development).
4. FIREBASE_CREDENTIALS_PATH - alternative name for the file path

Get this file from:
Firebase Console -> Project Settings -> Service Accounts -> Generate new
private key.
"""

import json
import os
import sys

import firebase_admin
from firebase_admin import credentials, firestore

_app = None
_db = None


def init_firebase():
    """Initialize Firebase Admin SDK and return Firestore client."""
    global _app, _db

    if _app is not None:
        return _db

    # Try multiple environment variable names for flexibility
    raw_json = (
        os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON") or 
        os.environ.get("FIREBASE_CREDENTIALS")
    )
    
    file_path = (
        os.environ.get("FIREBASE_SERVICE_ACCOUNT_FILE") or 
        os.environ.get("FIREBASE_CREDENTIALS_PATH") or 
        "serviceAccountKey.json"
    )

    cred = None
    
    # Method 1: JSON string from environment variable
    if raw_json:
        try:
            # Remove any whitespace/newlines that might break parsing
            raw_json = raw_json.strip()
            cred_dict = json.loads(raw_json)
            cred = credentials.Certificate(cred_dict)
            print("✅ Firebase initialized using JSON from environment variable")
        except json.JSONDecodeError as e:
            print(f"❌ Error parsing Firebase JSON: {e}")
            print("Make sure the JSON is properly formatted as a single-line string")
            print("Check that all keys and values use double quotes (\")\"")
            raise
        except Exception as e:
            print(f"❌ Error creating Firebase credentials from JSON: {e}")
            raise
    
    # Method 2: File path
    elif os.path.exists(file_path):
        try:
            cred = credentials.Certificate(file_path)
            print(f"✅ Firebase initialized using file: {file_path}")
        except Exception as e:
            print(f"❌ Error loading Firebase credentials from {file_path}: {e}")
            raise
    else:
        raise ValueError(
            "❌ Firebase credentials not found!\n\n"
            "Please set ONE of the following in your .env file:\n"
            "1. FIREBASE_SERVICE_ACCOUNT_JSON - Paste the full service account JSON as a single line\n"
            "2. FIREBASE_CREDENTIALS - Alternative name for the JSON string\n"
            "3. FIREBASE_SERVICE_ACCOUNT_FILE - Path to the service account JSON file\n"
            "4. FIREBASE_CREDENTIALS_PATH - Alternative name for the file path\n\n"
            f"Checked file path: {file_path}\n\n"
            "To get credentials:\n"
            "1. Go to Firebase Console > Project Settings > Service Accounts\n"
            "2. Click 'Generate New Private Key'\n"
            "3. Download the JSON file\n"
            "4. Either paste the content as a single line in .env or save the file"
        )

    try:
        _app = firebase_admin.initialize_app(cred)
        _db = firestore.client()
        print("✅ Firebase Firestore client created successfully!")
        return _db
    except Exception as e:
        print(f"❌ Error initializing Firebase app: {e}")
        raise


def get_db():
    """Get the Firestore database instance."""
    if _db is None:
        return init_firebase()
    return _db


def get_firebase_app():
    """Get the Firebase app instance."""
    if _app is None:
        init_firebase()
    return _app


# Optional: Test function
def test_connection():
    """Test the Firebase connection."""
    try:
        db = get_db()
        # Try a simple write/read to verify connection
        test_ref = db.collection("_test_connection").document("test")
        test_ref.set({"status": "success", "timestamp": firestore.SERVER_TIMESTAMP})
        doc = test_ref.get()
        if doc.exists:
            print("✅ Firebase connection test successful!")
            test_ref.delete()
            return True
        return False
    except Exception as e:
        print(f"❌ Firebase connection test failed: {e}")
        return False


if __name__ == "__main__":
    # Run test when script is executed directly
    print("Testing Firebase connection...")
    test_connection()