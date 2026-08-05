"""FastAPI Web UI Server for Mutual Fund FAQ Assistant (Facts-Only RAG Chatbot)."""

import logging
import os
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.config import DISCLAIMER_TEXT

# Restrict multi-threading memory consumption on cloud free tier (512MB RAM)
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["VECLIB_MAXIMUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Mutual Fund FAQ Assistant",
    description="Facts-Only RAG Chatbot for HDFC Mutual Funds",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    query: str


HTML_INTERFACE = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Groww | Mutual Fund FAQ Assistant (Facts-Only)</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-primary: #0d1117;
            --bg-card: rgba(22, 27, 34, 0.75);
            --bg-card-border: rgba(255, 255, 255, 0.1);
            --accent-green: #00d09c;
            --accent-green-hover: #00b386;
            --text-primary: #f0f6fc;
            --text-secondary: #8b949e;
            --text-muted: #6e7681;
            --user-bubble: #1f6feb;
            --bot-bubble: rgba(33, 38, 45, 0.85);
            --refusal-banner: rgba(210, 153, 34, 0.15);
            --refusal-border: rgba(210, 153, 34, 0.4);
        }

        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        body {
            background-color: var(--bg-primary);
            color: var(--text-primary);
            display: flex;
            flex-direction: column;
            height: 100vh;
            overflow: hidden;
        }

        /* Top Disclaimer Banner */
        .disclaimer-banner {
            background: linear-gradient(90deg, #161b22, #1f242d);
            border-bottom: 1px solid var(--accent-green);
            padding: 10px 20px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            font-size: 0.88rem;
            font-weight: 500;
        }

        .disclaimer-text {
            display: flex;
            align-items: center;
            gap: 8px;
            color: var(--accent-green);
        }

        .disclaimer-badge {
            background-color: rgba(0, 208, 156, 0.15);
            color: var(--accent-green);
            border: 1px solid var(--accent-green);
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
        }

        /* App Container */
        .app-container {
            flex: 1;
            display: flex;
            flex-direction: column;
            max-width: 900px;
            width: 100%;
            margin: 0 auto;
            padding: 20px;
            overflow: hidden;
        }

        /* Header */
        .header {
            text-align: center;
            margin-bottom: 15px;
        }

        .header h1 {
            font-size: 1.5rem;
            font-weight: 700;
            color: var(--text-primary);
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }

        .header p {
            font-size: 0.85rem;
            color: var(--text-secondary);
            margin-top: 4px;
        }

        /* Chat Area */
        .chat-box {
            flex: 1;
            background: var(--bg-card);
            backdrop-filter: blur(12px);
            border: 1px solid var(--bg-card-border);
            border-radius: 16px;
            padding: 20px;
            overflow-y: auto;
            display: flex;
            flex-direction: column;
            gap: 16px;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
        }

        /* Message Bubbles */
        .message {
            display: flex;
            flex-direction: column;
            max-width: 85%;
            animation: fadeIn 0.3s ease-in-out;
        }

        @keyframes fadeIn {
            from { opacity: 0; transform: translateY(6px); }
            to { opacity: 1; transform: translateY(0); }
        }

        .message.user {
            align-self: flex-end;
        }

        .message.bot {
            align-self: flex-start;
        }

        .bubble {
            padding: 14px 18px;
            border-radius: 14px;
            font-size: 0.95rem;
            line-height: 1.55;
            white-space: pre-wrap;
        }

        .message.user .bubble {
            background-color: var(--user-bubble);
            color: #ffffff;
            border-bottom-right-radius: 4px;
        }

        .message.bot .bubble {
            background-color: var(--bot-bubble);
            color: var(--text-primary);
            border: 1px solid var(--bg-card-border);
            border-bottom-left-radius: 4px;
        }

        .message.refusal .bubble {
            background-color: var(--refusal-banner);
            border: 1px solid var(--refusal-border);
        }

        .bubble a {
            color: var(--accent-green);
            text-decoration: underline;
            font-weight: 500;
        }

        .meta-info {
            font-size: 0.75rem;
            color: var(--text-muted);
            margin-top: 4px;
            padding: 0 4px;
        }

        /* Example Questions Container */
        .examples-container {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-top: 12px;
            justify-content: center;
        }

        .example-chip {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid var(--bg-card-border);
            color: var(--text-secondary);
            padding: 8px 14px;
            border-radius: 20px;
            font-size: 0.82rem;
            cursor: pointer;
            transition: all 0.2s ease;
        }

        .example-chip:hover {
            background: rgba(0, 208, 156, 0.1);
            border-color: var(--accent-green);
            color: var(--accent-green);
        }

        /* Input Controls */
        .input-container {
            display: flex;
            gap: 12px;
            margin-top: 15px;
        }

        .input-box {
            flex: 1;
            background: var(--bg-card);
            border: 1px solid var(--bg-card-border);
            color: var(--text-primary);
            padding: 14px 18px;
            border-radius: 12px;
            font-size: 0.95rem;
            outline: none;
            transition: border-color 0.2s ease;
        }

        .input-box:focus {
            border-color: var(--accent-green);
        }

        .send-btn {
            background-color: var(--accent-green);
            color: #000000;
            border: none;
            padding: 0 24px;
            border-radius: 12px;
            font-weight: 600;
            font-size: 0.95rem;
            cursor: pointer;
            transition: background-color 0.2s ease;
        }

        .send-btn:hover {
            background-color: var(--accent-green-hover);
        }

        /* Scrollbar */
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.15); border-radius: 3px; }
    </style>
</head>
<body>

    <!-- Persistent Top Disclaimer Banner -->
    <div class="disclaimer-banner">
        <div class="disclaimer-text">
            <span class="disclaimer-badge">Facts-Only</span>
            <span>Groww Mutual Fund Assistant — No investment advice or performance ranking.</span>
        </div>
        <span style="color: var(--text-muted); font-size: 0.8rem;">Corpus: 20 Official Public Web Pages</span>
    </div>

    <div class="app-container">
        <div class="header">
            <h1>HDFC Mutual Fund FAQ Assistant</h1>
            <p>Objective, source-cited facts on HDFC mutual fund schemes. Max 3 sentences per response.</p>
        </div>

        <div class="chat-box" id="chatBox">
            <!-- Welcome Message -->
            <div class="message bot">
                <div class="bubble">
Welcome! Ask any factual query about HDFC Mutual Fund schemes (e.g., expense ratios, exit loads, minimum SIP, lock-in periods, or statement guides).

Every response includes exactly one source citation URL and timestamp. No investment advice is ever rendered.
                </div>
                <div class="meta-info">System Ready • Facts Only</div>
            </div>
        </div>

        <!-- Example Questions Chips -->
        <div class="examples-container">
            <div class="example-chip" onclick="askExample('What is the exit load on HDFC Small Cap Fund?')">
                What is the exit load on HDFC Small Cap Fund?
            </div>
            <div class="example-chip" onclick="askExample('What is the minimum SIP amount for HDFC NIFTY 50?')">
                What is the minimum SIP amount for HDFC NIFTY 50?
            </div>
            <div class="example-chip" onclick="askExample('How do I download my capital gains tax statement?')">
                How do I download my capital gains tax statement?
            </div>
        </div>

        <!-- Input Row -->
        <div class="input-container">
            <input type="text" id="userInput" class="input-box" placeholder="Ask a factual question about HDFC mutual funds..." onkeypress="handleKeyPress(event)">
            <button class="send-btn" id="sendBtn" onclick="sendMessage()">Send</button>
        </div>
    </div>

    <script>
        function parseMarkdownLinks(text) {
            // Convert [Link Text](url) to HTML <a href="url" target="_blank">Link Text</a>
            return text.replace(/\[([^\]]+)\]\((https?:\/\/[^\)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
        }

        function appendMessage(role, text, isRefusal = false) {
            const chatBox = document.getElementById('chatBox');
            const msgDiv = document.createElement('div');
            msgDiv.className = `message ${role} ${isRefusal ? 'refusal' : ''}`;

            const formattedText = parseMarkdownLinks(text);

            msgDiv.innerHTML = `
                <div class="bubble">${formattedText}</div>
                <div class="meta-info">${role === 'user' ? 'You' : (isRefusal ? 'Guardrail Refusal' : 'Assistant (Verified Source)')}</div>
            `;

            chatBox.appendChild(msgDiv);
            chatBox.scrollTop = chatBox.scrollHeight;
        }

        async function sendMessage() {
            const input = document.getElementById('userInput');
            const query = input.value.trim();
            if (!query) return;

            appendMessage('user', query);
            input.value = '';

            const sendBtn = document.getElementById('sendBtn');
            sendBtn.disabled = true;
            sendBtn.innerText = 'Searching...';

            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ query: query })
                });

                const data = await response.json();
                appendMessage('bot', data.text, data.is_refusal);
            } catch (err) {
                appendMessage('bot', 'Error connecting to Mutual Fund FAQ Assistant server.', true);
            } finally {
                sendBtn.disabled = false;
                sendBtn.innerText = 'Send';
            }
        }

        function askExample(text) {
            document.getElementById('userInput').value = text;
            sendMessage();
        }

        function handleKeyPress(e) {
            if (e.key === 'Enter') {
                sendMessage();
            }
        }
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
def get_web_interface():
    """Serve the Web UI HTML interface."""
    return HTMLResponse(content=HTML_INTERFACE, status_code=200)


@app.post("/api/chat")
def chat_endpoint(request: ChatRequest):
    """API Endpoint for querying the RAG pipeline."""
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query string cannot be empty.")
    
    # Lazy import pipeline to ensure instant server boot under 512MB RAM
    from src.pipeline import answer_user_query

    logger.info(f"Received API Chat Request: '{request.query}'")
    response_data = answer_user_query(request.query)
    return response_data


def start_server(host: str = "0.0.0.0", port: int = None):
    """Start FastAPI server with uvicorn."""
    if port is None:
        port = int(os.environ.get("PORT", 8000))
    logger.info(f"Starting Mutual Fund FAQ Assistant Web UI on http://{host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()
