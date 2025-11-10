import os
import json
from flask import Flask
from flask_socketio import SocketIO, emit
from flask_sock import Sock  # ✅ for plain WebSocket
from .config import Config
from .core.response_generator import ResponseGenerator

# -----------------------
# Initialize SocketIO & AI
# -----------------------
socketio = SocketIO(cors_allowed_origins='*', async_mode='eventlet')
responder = ResponseGenerator()


# -----------------------
# Create Flask App
# -----------------------
def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    socketio.init_app(app)

    # ✅ Plain WebSocket for Postman / raw WS clients
    sock = Sock(app)

    @sock.route('/ws')
    def ws_handler(ws):
        """Handle plain WebSocket (works in Postman)."""
        print("✅ Plain WebSocket client connected.")
        while True:
            msg = ws.receive()
            if msg is None:
                break
            print(f"📩 Received: {msg}")
            reply = responder.generate(msg)
            ws.send(json.dumps({"type": "bot", "text": reply}))
        print("🔌 Client disconnected.")
        return ""

    return app


# -----------------------
# Socket.IO Events
# -----------------------
@socketio.on('connect')
def handle_connect():
    print("🔗 Socket.IO client connected")
    emit('bot_message', json.dumps({
        "type": "bot",
        "text": "Connected to Personal AI WebSocket server"
    }))


@socketio.on('disconnect')
def handle_disconnect():
    print("❌ Socket.IO client disconnected")


@socketio.on('chat_message')
def handle_chat_message(msg):
    """Handles Socket.IO event-based message."""
    try:
        data = json.loads(msg)
    except Exception:
        data = {"type": "chat", "text": msg}

    if data.get('type') != 'chat':
        emit('bot_message', json.dumps({
            "type": "error",
            "text": "Unsupported message type"
        }))
        return

    user_text = data.get('text', '')
    reply = responder.generate(user_text)
    emit('bot_message', json.dumps({
        "type": "bot",
        "text": reply
    }))
