personal_ai_assistant_ws
========================
A minimal Flask + Socket.IO WebSocket backend you can test with Postman or any WebSocket client.

Quick start
-----------
1. Create a virtualenv and activate it:
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate   # Windows

2. Install requirements:
   pip install -r requirements.txt

3. Run the server:
   python run.py

4. Connect using Postman (or any WebSocket client) to:
   ws://localhost:5000/socket.io/?EIO=4&transport=websocket
   - Send a JSON message (text) like:
     {"type":"chat","text":"Hello assistant"}

   - Server will reply with JSON:
     {"type":"bot","text":"...response..."}

Notes
-----
- The server will try to use 'transformers' for AI replies. If not available or model loading fails, it falls back to echo mode.
- This package intentionally keeps the first version lightweight: socket handling + simple response generator.
- Expand by editing files in app/core/ (embedding_engine.py, response_generator.py, retriever.py).
