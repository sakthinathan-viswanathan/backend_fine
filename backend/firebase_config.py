"""
Firebase Admin initialization.

Supports two ways of supplying credentials (checked in this order):

1. FIREBASE_SERVICE_ACCOUNT_JSON  - the full service account JSON as a
   single-line string (handy for platforms like Render/Railway where you
   paste secrets into an env var).
2. FIREBASE_SERVICE_ACCOUNT_FILE  - a path to a service-account .json file
   on disk (handy for local development).

Get this file from:
Firebase Console -> Project Settings -> Service Accounts -> Generate new
private key.
"""

import json
import os

import firebase_admin
from firebase_admin import credentials, firestore

_app = None
_db = None


def init_firebase():
    global _app, _db

    if _app is not None:
        return _db

    raw_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
    file_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT_FILE", "serviceAccountKey.json")

    if raw_json:
        cred_dict = json.loads(raw_json)
        cred = credentials.Certificate(cred_dict)
    elif os.path.exists(file_path):
        cred = credentials.Certificate(file_path)
    else:
        raise RuntimeError(
            "Firebase credentials not found. Set FIREBASE_SERVICE_ACCOUNT_JSON "
            "or FIREBASE_SERVICE_ACCOUNT_FILE (see backend/.env.example)."
        )

    _app = firebase_admin.initialize_app(cred)
    _db = firestore.client()
    return _db


def get_db():
    if _db is None:
        return init_firebase()
    return _db