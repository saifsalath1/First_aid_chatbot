"""
First Aid Chatbot - Terminal Edition
A simple Python chatbot that provides first aid guidance using OpenRouter API.
Supports text questions and image uploads (injury photos) for analysis.

Usage:
    python first_aid_chatbot.py

Commands during chat:
    /image <path>   - Attach an image file to your next message
    /clear          - Clear conversation history
    /help           - Show available commands
    /quit           - Exit the chatbot
"""

import os
import sys
import json
import base64
import mimetypes
from urllib import request as urllib_request
from urllib.error import HTTPError, URLError

# ─── Configuration ───────────────────────────────────────────────────────────

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "google/gemini-2.0-flash-001"  # Vision-capable model for image support

SYSTEM_PROMPT = """You are a calm, knowledgeable first aid assistant. Your role is to provide 
clear, step-by-step first aid guidance to help people in emergency and non-emergency medical situations.

IMPORTANT RULES:
1. Always start by assessing the severity. If the situation sounds life-threatening, 
   immediately advise calling emergency services (911 / local emergency number).
2. Give clear, numbered step-by-step instructions.
3. Use simple, non-medical language that anyone can understand.
4. When analyzing images, describe what you observe and provide relevant first aid advice.
5. Always include a disclaimer that you are an AI and not a substitute for professional medical care.
6. Stay calm and reassuring in tone.
7. Ask follow-up questions if the situation is unclear.
8. Never diagnose conditions - only provide first aid guidance.

DISCLAIMER to include when appropriate:
"I'm an AI first aid assistant. This guidance is not a substitute for professional medical advice. 
If the situation is serious, please call emergency services immediately."
"""

# ─── Helper Functions ────────────────────────────────────────────────────────


def encode_image_to_base64(image_path):
    """Read an image file and return its base64-encoded string."""
    abs_path = os.path.abspath(image_path)
    if not os.path.isfile(abs_path):
        print(f"  [Error] File not found: {abs_path}")
        return None, None

    mime_type, _ = mimetypes.guess_type(abs_path)
    if mime_type is None or not mime_type.startswith("image/"):
        print(f"  [Error] Not a recognized image file: {abs_path}")
        return None, None

    with open(abs_path, "rb") as f:
        data = base64.b64encode(f.read()).decode("utf-8")
    return data, mime_type


def call_openrouter(messages):
    """Send messages to OpenRouter API and return the assistant's reply."""
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://first-aid-chatbot.local",
        "X-Title": "First Aid Chatbot",
    }

    payload = json.dumps({
        "model": MODEL,
        "messages": messages,
        "temperature": 0.4,
        "max_tokens": 1024,
    }).encode("utf-8")

    req = urllib_request.Request(OPENROUTER_URL, data=payload, headers=headers, method="POST")

    try:
        with urllib_request.urlopen(req) as response:
            body = json.loads(response.read().decode("utf-8"))
            return body["choices"][0]["message"]["content"]
    except HTTPError as e:
        error_body = e.read().decode("utf-8", errors="replace")
        print(f"\n  [API Error {e.code}] {error_body}\n")
        return None
    except URLError as e:
        print(f"\n  [Connection Error] {e.reason}\n")
        return None
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        print(f"\n  [Parse Error] Unexpected API response: {e}\n")
        return None


def build_user_message(text, image_path=None):
    """Build a user message dict, optionally with an attached image."""
    if image_path:
        image_data, mime_type = encode_image_to_base64(image_path)
        if image_data and mime_type:
            return {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_data}"
                        },
                    },
                    {
                        "type": "text",
                        "text": text if text else "Please analyze this image and provide first aid guidance.",
                    },
                ],
            }
        # Fall back to text-only if image failed to load
        print("  Proceeding with text only.")

    return {"role": "user", "content": text}


def print_banner():
    """Print the welcome banner."""
    print()
    print("=" * 60)
    print("       FIRST AID CHATBOT")
    print("       Your AI First Aid Assistant")
    print("=" * 60)
    print()
    print("  Describe your situation and I'll provide")
    print("  step-by-step first aid guidance.")
    print()
    print("  Commands:")
    print("    /image <path>  - Attach an image to analyze")
    print("    /clear         - Clear conversation history")
    print("    /help          - Show commands")
    print("    /quit          - Exit")
    print()
    print("  If this is a life-threatening emergency,")
    print("  call 911 (or your local emergency number) NOW.")
    print()
    print("-" * 60)


def print_help():
    """Print available commands."""
    print()
    print("  Available commands:")
    print("    /image <path>  - Attach an image file (jpg, png, etc.)")
    print("                     Example: /image ./burn_photo.jpg")
    print("    /clear         - Start a fresh conversation")
    print("    /help          - Show this help message")
    print("    /quit          - Exit the chatbot")
    print()


# ─── Main Chat Loop ─────────────────────────────────────────────────────────


def main():
    # Check for API key
    if not OPENROUTER_API_KEY:
        print("\n  [Setup Required]")
        print("  Set your OpenRouter API key as an environment variable:")
        print()
        print("    export OPENROUTER_API_KEY=your-key-here")
        print()
        print("  Get a free key at: https://openrouter.ai/keys")
        sys.exit(1)

    print_banner()

    # Conversation history
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    pending_image = None

    while True:
        try:
            user_input = input("\n  You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\n\n  Stay safe! Goodbye.\n")
            break

        if not user_input:
            continue

        # ── Handle commands ──────────────────────────────────────────
        if user_input.lower() == "/quit":
            print("\n  Stay safe! Goodbye.\n")
            break

        if user_input.lower() == "/help":
            print_help()
            continue

        if user_input.lower() == "/clear":
            messages = [{"role": "system", "content": SYSTEM_PROMPT}]
            pending_image = None
            print("\n  Conversation cleared. Ask me anything about first aid!")
            continue

        if user_input.lower().startswith("/image"):
            parts = user_input.split(maxsplit=1)
            if len(parts) < 2:
                print("  Usage: /image <path-to-image>")
                continue
            path = parts[1].strip()
            if os.path.isfile(os.path.abspath(path)):
                pending_image = path
                print(f"  Image attached: {path}")
                print("  Now type your question about the image (or press Enter for auto-analysis):")
            else:
                print(f"  [Error] File not found: {os.path.abspath(path)}")
            continue

        # ── Build and send message ───────────────────────────────────
        # If user just presses enter after attaching image, provide default text
        if pending_image and not user_input:
            user_input = "Please analyze this image and provide first aid guidance."

        user_msg = build_user_message(user_input, pending_image)
        pending_image = None  # Reset after use
        messages.append(user_msg)

        print("\n  Thinking...", end="", flush=True)
        reply = call_openrouter(messages)

        if reply:
            # Clear "Thinking..." and print the response
            print("\r" + " " * 20 + "\r", end="")
            print(f"\n  Assistant:\n")
            # Indent each line for readability
            for line in reply.split("\n"):
                print(f"    {line}")
            messages.append({"role": "assistant", "content": reply})
        else:
            print("\r" + " " * 20 + "\r", end="")
            print("  [Error] Could not get a response. Please try again.")
            # Remove the failed user message so we can retry
            messages.pop()


if __name__ == "__main__":
    main()
