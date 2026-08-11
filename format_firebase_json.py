"""
Helper script to format Firebase service account JSON for .env file.

Usage:
    python format_firebase_json.py

This will output the separate Firebase environment variables that can be
pasted into your .env file.
"""

import json
import os


def format_firebase_json():
    """Format Firebase service account JSON into separate .env values."""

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
        with open(file_path, 'r') as f:
            creds = json.load(f)

        print("\n" + "=" * 80)
        print("✅ Successfully read Firebase credentials!")
        print("=" * 80)
        print("\nCopy the values below into your .env file:")
        print("=" * 80)
        print("\nFIREBASE_TYPE=service_account")
        print(f"FIREBASE_PROJECT_ID={creds.get('project_id', '')}")
        print(f"FIREBASE_PRIVATE_KEY_ID={creds.get('private_key_id', '')}")
        print(f"FIREBASE_PRIVATE_KEY=\"{creds.get('private_key', '').replace(chr(10), '\\n')}\"")
        print(f"FIREBASE_CLIENT_EMAIL={creds.get('client_email', '')}")
        print(f"FIREBASE_CLIENT_ID={creds.get('client_id', '')}")
        print(f"FIREBASE_AUTH_URI={creds.get('auth_uri', 'https://accounts.google.com/o/oauth2/auth')}")
        print(f"FIREBASE_TOKEN_URI={creds.get('token_uri', 'https://oauth2.googleapis.com/token')}")
        print(f"FIREBASE_AUTH_PROVIDER_X509_CERT_URL={creds.get('auth_provider_x509_cert_url', 'https://www.googleapis.com/oauth2/v1/certs')}")
        print(f"FIREBASE_CLIENT_X509_CERT_URL={creds.get('client_x509_cert_url', '')}")
        print(f"FIREBASE_UNIVERSE_DOMAIN={creds.get('universe_domain', 'googleapis.com')}\n")
        print("=" * 80)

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
    import sys

    if len(sys.argv) > 1:
        custom_path = sys.argv[1]
        if os.path.exists(custom_path):
            possible_paths = [custom_path]
            format_firebase_json()
        else:
            print(f"❌ File not found: {custom_path}")
    else:
        format_firebase_json()