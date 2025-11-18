"""
jarvis_gemini_server.py
Complete JARVIS server - Gemini-first, no hardcoded blocking

Usage:
  1) Install requirements:
     pip install google-genai fastapi uvicorn transformers torch websockets

     (If you only want the server and Gemini, transformers/torch are optional.
      If you plan to use local fallback, install transformers & torch.)

  2) Set environment variable (recommended):
     export GEMINI_API_KEY="YOUR_NEW_KEY"
     (Windows PowerShell: $env:GEMINI_API_KEY = "YOUR_NEW_KEY")

  3) Run:
     uvicorn jarvis_gemini_server:app --host 0.0.0.0 --port 8765 --reload

WebSocket endpoint:
  ws://<host>:8765/ws/jarvis
Send plain text messages (or JSON string with "text"). Server responds with JSON:
  {"type":"bot","text":"...","meta":{...}}
"""

import os
import json
import re
import time
import random
import traceback
from datetime import datetime
from typing import Optional

# Read API key from environment (recommended). Fall back to embedded key if not provided.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or "AIzaSyDjwlS6jpdSYwtNxJBACKpduIg8Ql-0"
GEMINI_PROJECT = os.getenv("GEMINI_PROJECT") or "projects/900616269561"
ASSISTANT_NAME = os.getenv("ASSISTANT_NAME") or "JARVIS"
DEFAULT_USER_NAME = os.getenv("DEFAULT_USER_NAME") or "Mehak"

# System prompt used for Gemini context
SYSTEM_PROMPT = (
    "You are JARVIS, an advanced AI assistant. "
    "You are efficient, professional, and precise. "
    "Respond concisely with clear information. "
    "Use a formal but friendly tone. "
    "Provide practical assistance and solutions."
)

# Optional: choose preferred Gemini model(s)
GEMINI_RANK = ["gemini-1.5-mini", "gemini-1.5-pro", "gemini-1.0"]  # try in order


class ResponseGenerator:
    def __init__(self, user_name: str = DEFAULT_USER_NAME, assistant_name: str = ASSISTANT_NAME):
        self.user_name = user_name
        self.assistant_name = assistant_name
        self.start_time = time.time()
        self.memory = {}  # simple memory store (expandable)
        self.gemini_client = None
        self.transformer_pipeline = None
        self.mode = "enhanced_fallback"  # updated after init
        self._init_gemini()
        self._init_transformer_background()

    # ------------------------
    # Gemini initialization
    # ------------------------
    def _init_gemini(self):
        try:
            from google import genai  # google-genai package
            # instantiate client
            self.gemini_client = genai.Client(api_key=GEMINI_API_KEY)
            self.mode = "gemini"
            print("⚡ Gemini client initialized (mode=gemini).")
        except Exception as e:
            print("⚠️ Gemini client not available or failed to initialize:", e)
            self.gemini_client = None
            # keep fallback mode until transformer loads
            if self.transformer_pipeline:
                self.mode = "ai"
            else:
                self.mode = "enhanced_fallback"

    # ------------------------
    # Transformer fallback (background)
    # ------------------------
    def _init_transformer_background(self):
        # load in background to avoid blocking
        import threading

        def loader():
            try:
                from transformers import pipeline
                model_options = ["distilgpt2", "gpt2", "microsoft/DialoGPT-small"]
                for m in model_options:
                    try:
                        print(f"🔄 Loading local transformer: {m}")
                        self.transformer_pipeline = pipeline("text-generation", model=m, device=-1)
                        # set mode only if gemini isn't active
                        if not self.gemini_client:
                            self.mode = "ai"
                        print(f"✅ Transformer loaded: {m}")
                        break
                    except Exception as ex:
                        print(f"❌ Failed to load {m}: {ex}")
                        continue
            except Exception as ex:
                print("⚠️ Transformers not available (skipping local fallback):", ex)

        thread = threading.Thread(target=loader, daemon=True)
        thread.start()

    # ------------------------
    # Top-level generate (always try Gemini first)
    # ------------------------
    def generate(self, user_message: str, user_details: Optional[dict] = None) -> dict:
        """
        Returns a dict:
          {"type":"bot","text": "...", "meta": {...}}
        This always attempts Gemini first (if available). If Gemini fails, it falls back to local transformer.
        """
        timestamp = datetime.utcnow().isoformat() + "Z"
        user_details = user_details or {}
        try:
            # Build the context payload to send to Gemini
            context = self._build_context(user_message, user_details)

            # 1) Gemini attempt (if client available)
            if self.gemini_client:
                try:
                    text = self._ask_gemini(context)
                    if text:
                        return self._format_reply(text, source="gemini", timestamp=timestamp)
                except Exception as e:
                    print("🚨 Gemini call failed:", e)
                    traceback.print_exc()

            # 2) Local transformer fallback (if loaded)
            if self.transformer_pipeline:
                try:
                    text = self._ask_transformer(context)
                    if text:
                        return self._format_reply(text, source="transformer", timestamp=timestamp)
                except Exception as e:
                    print("🚨 Transformer fallback failed:", e)
                    traceback.print_exc()

            # 3) Final enhanced fallback (canned responses)
            fallback_text = self._enhanced_fallback(user_message)
            return self._format_reply(fallback_text, source="fallback", timestamp=timestamp)
        except Exception as e:
            print("Unexpected error in generate():", e)
            traceback.print_exc()
            return self._format_reply("An internal error occurred.", source="error", timestamp=timestamp)

    # ------------------------
    # Build the context/prompt sent to Gemini/transformer
    # ------------------------
    def _build_context(self, user_message: str, user_details: dict) -> dict:
        """
        Build a structured context object to send to the model.
        We include system prompt, user details (memory), environment info, and the user message.
        """
        # Compose memory and details
        memory_text = json.dumps(self.memory) if self.memory else "No stored memory."
        user_info_text = json.dumps(user_details) if user_details else f'{{"name":"{self.user_name}"}}'
        now = datetime.now().strftime("%B %d, %Y %H:%M:%S")

        system_block = (
            f"{SYSTEM_PROMPT}\n\n"
            f"Assistant: {self.assistant_name}\n"
            f"User: {self.user_name}\n"
            f"Date: {now}\n"
            f"Memory: {memory_text}\n"
            f"User details: {user_info_text}\n\n"
            "Instructions: Answer clearly and concisely. If the user asks for calculations, show the steps and final result. "
            "If the user asks for actions (open files, run commands), respond with a JSON action object instead of taking it automatically.\n"
        )

        return {
            "system": system_block,
            "user_message": user_message
        }

    # ------------------------
    # Gemini call (robust to SDK differences)
    # ------------------------
    def _ask_gemini(self, context: dict) -> Optional[str]:
        """
        Try multiple common genai client call patterns to generate text.
        Returns the text or None.
        """
        if not self.gemini_client:
            raise RuntimeError("Gemini client not initialized")

        prompt = f"{context['system']}\nUser: {context['user_message']}\n{self.assistant_name}:"

        # Try several common client interfaces
        # 1) client.generate_text(...)
        try:
            if hasattr(self.gemini_client, "generate_text"):
                # some genai versions provide generate_text()
                result = self.gemini_client.generate_text(model=GEMINI_RANK[0], input=prompt, max_output_tokens=256)
                text = getattr(result, "text", None) or getattr(result, "output", None) or str(result)
                return self._clean_model_text(text)
        except Exception:
            # swallow and try next pattern
            pass

        # 2) client.responses.create(...)
        try:
            if hasattr(self.gemini_client, "responses") and hasattr(self.gemini_client.responses, "create"):
                r = self.gemini_client.responses.create(model=GEMINI_RANK[0], input=prompt)
                # many shapes: r.output_text or nested content
                if hasattr(r, "output_text") and r.output_text:
                    return self._clean_model_text(r.output_text)
                # dig into common nested structure
                try:
                    # r.output is list of message groups
                    out = r.output
                    if isinstance(out, (list, tuple)) and out:
                        # content can be in out[0].content
                        maybe = out[0]
                        if isinstance(maybe, dict):
                            # try multiple nested keys
                            for k in ("text", "content", "output_text"):
                                if k in maybe:
                                    return self._clean_model_text(maybe[k])
                        # fallback to string
                        return self._clean_model_text(str(out))
                except Exception:
                    pass

        except Exception:
            pass

        # 3) client.models.generate_content(...)
        try:
            if hasattr(self.gemini_client, "models") and hasattr(self.gemini_client.models, "generate_content"):
                r = self.gemini_client.models.generate_content(model=GEMINI_RANK[0], contents=prompt)
                # try common fields
                text = getattr(r, "text", None) or getattr(r, "output_text", None)
                if text:
                    return self._clean_model_text(text)
                return self._clean_model_text(str(r))
        except Exception:
            pass

        # If all attempts failed, raise to let caller fallback
        raise RuntimeError("Gemini call patterns exhausted or failed. Check genai SDK version and API key.")

    # ------------------------
    # Transformer local generation
    # ------------------------
    def _ask_transformer(self, context: dict) -> Optional[str]:
        if not self.transformer_pipeline:
            return None
        prompt = f"{context['system']}\nUser: {context['user_message']}\n{self.assistant_name}:"
        # generate short response
        output = self.transformer_pipeline(prompt, max_new_tokens=80, do_sample=True, temperature=0.4, top_p=0.9, num_return_sequences=1)
        if isinstance(output, list) and output:
            text = output[0].get("generated_text", "") or str(output[0])
        else:
            text = str(output)
        return self._clean_model_text(text)

    # ------------------------
    # Cleaning / formatting helpers
    # ------------------------
    def _clean_model_text(self, text: str) -> str:
        if not text:
            return ""
        # remove repeated system/prompt echoes, normalize spaces
        text = re.sub(r"\s+", " ", text).strip()
        # truncate very long replies (can be adjusted)
        if len(text) > 2000:
            text = text[:1997] + "..."
        return text

    def _format_reply(self, text: str, source: str = "gemini", timestamp: Optional[str] = None) -> dict:
        meta = {
            "source": source,
            "mode": self.mode,
            "timestamp": timestamp or datetime.utcnow().isoformat() + "Z",
            "uptime_seconds": int(time.time() - self.start_time)
        }
        return {"type": "bot", "text": text, "meta": meta}

    # ------------------------
    # Enhanced fallback (small canned set if everything else fails)
    # ------------------------
    def _enhanced_fallback(self, user_input: str) -> str:
        # Keep minimal canned responses as last-resort only
        t = user_input.strip().lower()
        if any(t.startswith(x) for x in ("hello", "hi", "hey")):
            return f"✅ {self.assistant_name} operational. Good day, {self.user_name}."
        if "time" in t or "date" in t:
            now = datetime.now().strftime("%B %d, %Y. Time: %H:%M")
            return f"📅 {now}"
        if "your name" in t or "who are you" in t:
            return f"I am {self.assistant_name}, your advanced AI assistant."
        return "Acknowledged. Please provide more details and I will assist."

    # ------------------------
    # Minimal memory helper (example)
    # ------------------------
    def remember(self, key: str, value):
        self.memory[key] = value

    def recall(self, key: str):
        return self.memory.get(key)

# ------------------------
# FastAPI WebSocket server
# ------------------------
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
import uvicorn

app = FastAPI(title="JARVIS Gemini WebSocket Server")
assistant = ResponseGenerator()

@app.get("/")
def root():
    return {"status": "jarvis websocket ready", "mode": assistant.mode}

@app.websocket("/ws/jarvis")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    # send initial system report
    start_meta = {
        "mode": assistant.mode,
        "time": datetime.utcnow().isoformat() + "Z",
        "assistant": assistant.assistant_name
    }
    await ws.send_text(json.dumps({"type": "bot", "text": assistant._format_reply("Connected. How can I help?", source="system")["text"], "meta": start_meta}))

    try:
        while True:
            data = await ws.receive_text()
            # Allow input to be either plain text or a JSON object with "text" and optional "user_details"
            user_text = None
            user_details = None
            try:
                parsed = json.loads(data)
                if isinstance(parsed, dict):
                    user_text = parsed.get("text") or parsed.get("message") or ""
                    user_details = parsed.get("user_details") or parsed.get("meta") or {}
                else:
                    user_text = str(parsed)
            except json.JSONDecodeError:
                # not JSON, treat as plain text
                user_text = data

            user_text = (user_text or "").strip()
            if not user_text:
                # ignore empty message
                await ws.send_text(json.dumps({"type": "bot", "text": "No message received.", "meta": {"source": "system"}}))
                continue

            # Generate response (Gemini-first)
            reply_obj = assistant.generate(user_text, user_details)
            # Ensure we send consistent JSON
            await ws.send_text(json.dumps(reply_obj, ensure_ascii=False))

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as ex:
        print("WebSocket error:", ex)
        traceback.print_exc()

# Optional function to run the server from this module
def run_ws_server():
    uvicorn.run("jarvis_gemini_server:app", host="0.0.0.0", port=8765, reload=True)

# CLI quick demo
if __name__ == "__main__":
    print("🚀 Starting JARVIS (CLI demo). Gemini mode:", assistant.mode)
    print("Type 'exit' to quit. This demo sends text to Gemini (if available).")
    try:
        while True:
            text = input(f"\nYou: ").strip()
            if not text:
                continue
            if text.lower() in ("exit", "quit"):
                print("Bye.")
                break
            resp = assistant.generate(text)
            # print nicely
            print(f"\n{assistant.assistant_name}: {resp['text']}")
            print(f"(meta: {json.dumps(resp['meta'])})")
    except KeyboardInterrupt:
        print("\nInterrupted. Bye.")
