"""
Firebase Admin initialization.

Supports supplying credentials in two ways:

1. Individual environment variables (preferred):
   FIREBASE_TYPE
   FIREBASE_PROJECT_ID
   FIREBASE_PRIVATE_KEY_ID
   FIREBASE_PRIVATE_KEY
   FIREBASE_CLIENT_EMAIL
   FIREBASE_CLIENT_ID
   FIREBASE_AUTH_URI
   FIREBASE_TOKEN_URI
   FIREBASE_AUTH_PROVIDER_X509_CERT_URL
   FIREBASE_CLIENT_X509_CERT_URL
   FIREBASE_UNIVERSE_DOMAIN

2. Legacy JSON string/file variables for compatibility:
   FIREBASE_SERVICE_ACCOUNT_JSON / FIREBASE_CREDENTIALS
   FIREBASE_SERVICE_ACCOUNT_FILE / FIREBASE_CREDENTIALS_PATH

Get these values from:
Firebase Console -> Project Settings -> Service Accounts -> Generate new
private key.
"""

import json
import os

from dotenv import load_dotenv

import firebase_admin
from firebase_admin import credentials, firestore

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

_app = None
_db = None


def _get_env_var(name):
    """Read a trimmed environment variable."""
    value = os.environ.get(name)
    if value is None:
        return None
    value = value.strip()
    return value or None


def _build_service_account_dict():
    """Build a Firebase service account dictionary from individual env vars."""
    values = {
        "type": _get_env_var("FIREBASE_TYPE") or "service_account",
        "project_id": _get_env_var("FIREBASE_PROJECT_ID"),
        "private_key_id": _get_env_var("FIREBASE_PRIVATE_KEY_ID"),
        "private_key": _get_env_var("FIREBASE_PRIVATE_KEY"),
        "client_email": _get_env_var("FIREBASE_CLIENT_EMAIL"),
        "client_id": _get_env_var("FIREBASE_CLIENT_ID"),
        "auth_uri": _get_env_var("FIREBASE_AUTH_URI"),
        "token_uri": _get_env_var("FIREBASE_TOKEN_URI"),
        "auth_provider_x509_cert_url": _get_env_var("FIREBASE_AUTH_PROVIDER_X509_CERT_URL"),
        "client_x509_cert_url": _get_env_var("FIREBASE_CLIENT_X509_CERT_URL"),
        "universe_domain": _get_env_var("FIREBASE_UNIVERSE_DOMAIN") or "googleapis.com",
    }

    required_keys = [
        "project_id",
        "private_key_id",
        "private_key",
        "client_email",
        "client_id",
        "auth_uri",
        "token_uri",
        "auth_provider_x509_cert_url",
        "client_x509_cert_url",
    ]

    if all(values[key] for key in required_keys):
        values["private_key"] = values["private_key"].replace("\\n", "\n")
        return values

    return None


def init_firebase():
    """Initialize Firebase Admin SDK and return Firestore client."""
    global _app, _db

    if _app is not None:
        return _db

    cred = None
    cred_dict = _build_service_account_dict()

    if cred_dict:
        try:
            cred = credentials.Certificate(cred_dict)
            print("✅ Firebase initialized using individual environment values")
        except Exception as e:
            print(f"❌ Error creating Firebase credentials from environment values: {e}")
            raise
    else:
        raw_json = (
            os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
            or os.environ.get("FIREBASE_CREDENTIALS")
        )

        file_path = (
            os.environ.get("FIREBASE_SERVICE_ACCOUNT_FILE")
            or os.environ.get("FIREBASE_CREDENTIALS_PATH")
        )

        if raw_json:
            try:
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
        elif file_path and os.path.exists(file_path):
            try:
                cred = credentials.Certificate(file_path)
                print(f"✅ Firebase initialized using file: {file_path}")
            except Exception as e:
                print(f"❌ Error loading Firebase credentials from {file_path}: {e}")
                raise
        else:
            raise ValueError(
                "❌ Firebase credentials not found!\n\n"
                "Please set the individual FIREBASE_* values in your .env file.\n\n"
                "Example:\n"
                "FIREBASE_TYPE=service_account\n"
                "FIREBASE_PROJECT_ID=your-project-id\n"
                "FIREBASE_PRIVATE_KEY_ID=your-private-key-id\n"
                "FIREBASE_PRIVATE_KEY=-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----\\n\n"
                "FIREBASE_CLIENT_EMAIL=firebase-adminsdk@your-project.iam.gserviceaccount.com\n"
                "FIREBASE_CLIENT_ID=your-client-id\n"
                "FIREBASE_AUTH_URI=https://accounts.google.com/o/oauth2/auth\n"
                "FIREBASE_TOKEN_URI=https://oauth2.googleapis.com/token\n"
                "FIREBASE_AUTH_PROVIDER_X509_CERT_URL=https://www.googleapis.com/oauth2/v1/certs\n"
                "FIREBASE_CLIENT_X509_CERT_URL=https://www.googleapis.com/robot/v1/metadata/x509/your-service-account\n"
                "FIREBASE_UNIVERSE_DOMAIN=googleapis.com"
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