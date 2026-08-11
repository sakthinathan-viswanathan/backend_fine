import hashlib
import os
import threading
import time
import traceback
import uuid

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, g, jsonify, request
from flask_cors import CORS

from auth_utils import (
    get_current_user,
    hash_password,
    issue_token,
    new_id,
    require_auth,
    verify_password,
)
from email_utils import send_password_reset_email
from firebase_config import get_db

from google.cloud.firestore_v1 import SERVER_TIMESTAMP
from google.cloud.firestore_v1.base_query import FieldFilter

app = Flask(__name__)
CORS(app)

# Model configuration with fallback options
MODEL_NAME = os.environ.get("SUMMARY_MODEL", "sshleifer/distilbart-cnn-12-6")
# Alternative faster models if the primary one fails
FALLBACK_MODELS = [
    "sshleifer/distilbart-cnn-6-6",  # Faster, slightly lower quality
    "facebook/bart-large-cnn",       # Higher quality, slower
]
MAX_INPUT_WORDS = int(os.environ.get("MAX_INPUT_WORDS", 512))
PORT = int(os.environ.get("PORT", 10000))
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")
RESET_TOKEN_TTL_SECONDS = int(os.environ.get("RESET_TOKEN_TTL_SECONDS", 60 * 60))  # 1 hour
HISTORY_PAGE_SIZE = int(os.environ.get("HISTORY_PAGE_SIZE", 50))

# ---------------- Model ---------------- #

_summarizer = None
_model_lock = threading.Lock()
_current_model_name = None

def get_summarizer():
    """Load the summarization model only once with fallback options."""
    global _summarizer, _current_model_name

    if _summarizer is None:
        with _model_lock:
            if _summarizer is None:
                import torch
                from transformers import pipeline
                
                device = 0 if torch.cuda.is_available() else -1
                
                # Try primary model first
                models_to_try = [MODEL_NAME] + FALLBACK_MODELS
                
                for model_name in models_to_try:
                    try:
                        print(f"🔄 Attempting to load model: {model_name}")
                        _summarizer = pipeline(
                            task="summarization",
                            model=model_name,
                            framework="pt",
                            device=device,
                            model_kwargs={"use_auth_token": None}  # Explicitly disable token
                        )
                        _current_model_name = model_name
                        print(f"✅ Successfully loaded model: {model_name}")
                        break
                    except Exception as e:
                        print(f"⚠️ Failed to load {model_name}: {str(e)}")
                        continue
                
                # If all models fail, raise an exception
                if _summarizer is None:
                    raise RuntimeError("Failed to load any summarization model. Please check your internet connection and try again.")

    return _summarizer

# ---------------- Helpers ---------------- #

def users_collection():
    return get_db().collection("users")

def resets_collection():
    return get_db().collection("password_resets")

def summaries_collection():
    return get_db().collection("summaries")

def find_user_by_email(email: str):
    email = email.strip().lower()
    query = users_collection().where(filter=FieldFilter("email", "==", email)).limit(1)
    docs = list(query.stream())
    if not docs:
        return None, None
    return docs[0].id, docs[0].to_dict()

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def public_user(uid: str, data: dict) -> dict:
    return {
        "id": uid,
        "email": data.get("email"),
        "name": data.get("name", ""),
        "created_at": str(data.get("created_at", "")),
    }

# ---------------- Routes: info ---------------- #

@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to the Text Summarizer API",
        "model": _current_model_name or MODEL_NAME,
        "status": "loaded" if _summarizer else "loading",
        "endpoints": {
            "GET /": "API information",
            "GET /health": "Health check",
            "POST /auth/register": {"body": {"name": "str", "email": "str", "password": "str"}},
            "POST /auth/login": {"body": {"email": "str", "password": "str"}},
            "GET /auth/me": "Current user profile (requires Bearer token)",
            "POST /auth/forgot-password": {"body": {"email": "str"}},
            "POST /auth/reset-password": {"body": {"token": "str", "password": "str"}},
            "POST /summarize": {
                "body": {"text": "Enter text to summarize"},
                "note": "Saved to history automatically if logged in (Bearer token).",
            },
            "GET /history": "List the logged-in user's past summaries",
            "DELETE /history/<id>": "Delete one history entry",
        },
    })

@app.route("/health")
def health():
    return jsonify({
        "status": "ok" if _summarizer else "loading",
        "model_loaded": _summarizer is not None,
        "model_name": _current_model_name or MODEL_NAME,
    })

# ---------------- Routes: auth ---------------- #

@app.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    name = (data.get("name") or "").strip()

    if not email or "@" not in email:
        return jsonify({"error": "A valid email is required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    existing_id, _ = find_user_by_email(email)
    if existing_id:
        return jsonify({"error": "An account with this email already exists."}), 409

    uid = new_id()
    user_doc = {
        "email": email,
        "name": name,
        "password_hash": hash_password(password),
        "created_at": SERVER_TIMESTAMP,
    }
    users_collection().document(uid).set(user_doc)

    token = issue_token(uid, email)
    return jsonify({
        "token": token,
        "user": {"id": uid, "email": email, "name": name},
    }), 201

@app.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    uid, user = find_user_by_email(email)
    if not uid or not verify_password(password, user.get("password_hash", "")):
        return jsonify({"error": "Invalid email or password."}), 401

    token = issue_token(uid, email)
    return jsonify({"token": token, "user": public_user(uid, user)})

@app.route("/auth/me")
@require_auth
def me():
    uid = g.user["sub"]
    doc = users_collection().document(uid).get()
    if not doc.exists:
        return jsonify({"error": "User not found."}), 404
    return jsonify({"user": public_user(uid, doc.to_dict())})

@app.route("/auth/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()

    if not email:
        return jsonify({"error": "Email is required."}), 400

    generic_response = jsonify({
        "message": "If an account exists for that email, a reset link has been sent."
    })

    uid, user = find_user_by_email(email)
    if not uid:
        return generic_response

    raw_token = uuid.uuid4().hex
    resets_collection().document(hash_token(raw_token)).set({
        "user_id": uid,
        "email": email,
        "created_at": SERVER_TIMESTAMP,
        "expires_at": time.time() + RESET_TOKEN_TTL_SECONDS,
        "used": False,
    })

    reset_link = f"{FRONTEND_URL}/reset-password?token={raw_token}"

    try:
        send_password_reset_email(email, reset_link)
    except Exception:
        traceback.print_exc()
        return jsonify({"error": "Failed to send reset email. Check SMTP configuration."}), 500

    return generic_response

@app.route("/auth/reset-password", methods=["POST"])
def reset_password():
    data = request.get_json(silent=True) or {}
    token = data.get("token") or ""
    password = data.get("password") or ""

    if not token:
        return jsonify({"error": "Reset token is required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    reset_ref = resets_collection().document(hash_token(token))
    reset_doc = reset_ref.get()

    if not reset_doc.exists:
        return jsonify({"error": "This reset link is invalid or has expired."}), 400

    reset_data = reset_doc.to_dict()
    if reset_data.get("used"):
        return jsonify({"error": "This reset link has already been used."}), 400
    if reset_data.get("expires_at", 0) < time.time():
        return jsonify({"error": "This reset link has expired."}), 400

    uid = reset_data["user_id"]
    users_collection().document(uid).update({"password_hash": hash_password(password)})
    reset_ref.update({"used": True})

    return jsonify({"message": "Password updated successfully. You can now log in."})

# ---------------- Routes: summarize + history ---------------- #

@app.route("/summarize", methods=["POST"])
def summarize():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Missing JSON body."}), 400

    text = data.get("text")

    if text is None:
        return jsonify({"error": "Missing 'text' field."}), 400
    if not isinstance(text, str):
        return jsonify({"error": "'text' must be a string."}), 400

    text = text.strip()
    if not text:
        return jsonify({"error": "Text cannot be empty."}), 400

    word_count = len(text.split())
    if word_count > MAX_INPUT_WORDS:
        return jsonify({
            "error": f"Input too long. Maximum {MAX_INPUT_WORDS} words allowed."
        }), 400

    try:
        summarizer = get_summarizer()

        max_len = min(80, max(20, word_count // 2))
        min_len = max(10, max_len // 2)

        result = summarizer(text, max_length=max_len, min_length=min_len, do_sample=False)
        summary = result[0]["summary_text"]

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"Failed to generate summary: {str(e)}"}), 500

    summary_word_count = len(summary.split())
    response = {
        "summary": summary,
        "input_word_count": word_count,
        "summary_word_count": summary_word_count,
        "saved_to_history": False,
        "model_used": _current_model_name or MODEL_NAME,
    }

    # If the request carries a valid Bearer token, persist this result to
    # the user's history. Guests still get a summary, just not saved.
    user = get_current_user()
    if user:
        uid = user["sub"]
        entry_id = new_id()
        summaries_collection().document(entry_id).set({
            "user_id": uid,
            "input_text": text,
            "summary": summary,
            "input_word_count": word_count,
            "summary_word_count": summary_word_count,
            "created_at": SERVER_TIMESTAMP,
        })
        response["saved_to_history"] = True
        response["history_id"] = entry_id

    return jsonify(response)

@app.route("/history", methods=["GET"])
@require_auth
def history():
    uid = g.user["sub"]
    query = (
        summaries_collection()
        .where(filter=FieldFilter("user_id", "==", uid))
        .order_by("created_at", direction="DESCENDING")
        .limit(HISTORY_PAGE_SIZE)
    )
    items = []
    for doc in query.stream():
        d = doc.to_dict()
        items.append({
            "id": doc.id,
            "input_text": d.get("input_text", ""),
            "summary": d.get("summary", ""),
            "input_word_count": d.get("input_word_count"),
            "summary_word_count": d.get("summary_word_count"),
            "created_at": str(d.get("created_at", "")),
        })
    return jsonify({"history": items})

@app.route("/history/<entry_id>", methods=["DELETE"])
@require_auth
def delete_history_item(entry_id):
    uid = g.user["sub"]
    ref = summaries_collection().document(entry_id)
    doc = ref.get()

    if not doc.exists or doc.to_dict().get("user_id") != uid:
        return jsonify({"error": "History entry not found."}), 404

    ref.delete()
    return jsonify({"message": "Deleted."})

# ---------------- Main ---------------- #

if __name__ == "__main__":
    print(f"🚀 Starting Flask app on port {PORT}")
    print(f"📝 Primary model: {MODEL_NAME}")
    print(f"🔄 Fallback models: {FALLBACK_MODELS}")
    print("⏳ Loading model on first request...")
    app.run(host="0.0.0.0", port=PORT, debug=False)