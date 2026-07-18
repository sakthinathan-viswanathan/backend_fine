import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

print("🔧 Testing Firestore Connection")
print("=" * 50)

# Check if the file exists
file_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_FILE")
print(f"Looking for file: {file_path}")

if file_path and os.path.exists(file_path):
    print(f"✅ File found: {file_path}")
else:
    print(f"❌ File not found: {file_path}")
    print(f"Current directory: {os.getcwd()}")
    print("Files in directory:")
    for f in os.listdir('.'):
        print(f"  - {f}")

try:
    from firebase_config import get_db
    
    print("\n📡 Connecting to Firebase...")
    db = get_db()
    print("✅ Firebase connected successfully!")
    
    # Test write
    test_ref = db.collection("test_collection").document("test_doc")
    test_ref.set({"message": "Hello from Python!", "timestamp": "2026-07-18"})
    print("✅ Write successful!")
    
    # Test read
    doc = test_ref.get()
    if doc.exists:
        print(f"✅ Read successful: {doc.to_dict()}")
    
    # Clean up
    test_ref.delete()
    print("✅ Cleanup successful!")
    print("\n🎉 Firestore is working perfectly!")
    
except FileNotFoundError as e:
    print(f"❌ File not found: {e}")
except Exception as e:
    print(f"❌ Error: {e}")
    print("\nMake sure:")
    print("1. finereader.json exists in the current directory")
    print("2. Firestore API is enabled in Google Cloud Console")
    print("3. Firestore database is created")