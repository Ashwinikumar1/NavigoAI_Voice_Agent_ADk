# NaviGo AI — Real-Time Voice Travel Agent with Gemini & Google ADK

> A voice-first AI travel assistant that streams live audio between the browser and Gemini's native-audio model through the Google Agent Development Kit (ADK), with Google Search and Google Maps (MCP) tools.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Google ADK](https://img.shields.io/badge/Google%20ADK-Agent%20Development%20Kit-4285F4?logo=google&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash%20Native%20Audio-8E75B2?logo=googlegemini&logoColor=white)
![WebSockets](https://img.shields.io/badge/WebSockets-realtime-010101)
![MCP](https://img.shields.io/badge/MCP-Google%20Maps-34A853?logo=googlemaps&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Web%20Audio%20API-F7DF1E?logo=javascript&logoColor=black)

> [!NOTE]
> **📰 Featured in the Google Cloud Blog:** [Build a real-time voice agent with Gemini & ADK](https://cloud.google.com/blog/products/ai-machine-learning/build-a-real-time-voice-agent-with-gemini-adk).
> A step-by-step walkthrough of this code is also available in [docs/blog.md](docs/blog.md).

---

## 📖 Overview

Classic voice assistants chain three systems — Speech-to-Text → LLM → Text-to-Speech — which adds latency and loses tone and nuance. **NaviGo AI** instead uses Gemini's **native audio** model end-to-end: raw microphone audio is streamed to the model and spoken audio is streamed back, over a single bidirectional session managed by ADK.

The agent has a travel-assistant persona ("NaviGo AI") and can:

- answer general travel questions using **Google Search**, and
- answer location / navigation questions using the **Google Maps MCP server** (`@modelcontextprotocol/server-google-maps`).

## 🏗️ Architecture

> [!NOTE]
> The code in this repo runs **locally** (Python WebSocket server + static HTML client). The diagram below is a **reference deployment on Google Cloud** — it shows how this agent would be hosted in production; it is not a claim that it is currently deployed this way.

![Google Cloud Architecture](docs/architecture/gcp_architecture.png)

- **Gemini Live API (Vertex AI or Gemini API)** — native-audio model that receives the user's 16 kHz PCM stream and streams 24 kHz speech + transcripts back; ADK's `google_search` tool is executed as Gemini grounding.
- **Cloud Run** — hosts `server/streaming_service.py` (WebSocket on :8080, ADK `Runner.run_live` in BIDI mode) with the Google Maps MCP server launched in the same container via `npx`.
- **HTTPS Load Balancer + Cloud Storage** — terminates TLS for `wss://` traffic (optionally behind IAP / auth) and serves the static `client/` files.
- **Secret Manager + IAM service account** — injects `GOOGLE_MAPS_API_KEY` / API keys at runtime; a dedicated least-privilege service account calls Vertex AI.
- **Cloud Build + Artifact Registry** — build and store the container image, then deploy to Cloud Run.
- **Cloud Logging + Cloud Monitoring** — server logs, session errors, latency and connection metrics.

Diagram source: [`docs/architecture/gcp_architecture.py`](docs/architecture/gcp_architecture.py) (rendered with the [`diagrams`](https://diagrams.mingrammer.com/) library).

### Request flow

```mermaid
sequenceDiagram
    participant U as User (browser)
    participant C as Client JS
    participant S as StreamingService
    participant A as ADK Runner / Agent
    participant G as Gemini Live
    participant T as Tools (Search / Maps MCP)

    C->>S: WebSocket connect
    S-->>C: {"type": "ready"}
    U->>C: Click mic & speak
    loop While recording
        C->>S: {"type": "audio", "data": base64 PCM 16 kHz}
        S->>A: LiveRequestQueue.send_realtime(Blob)
        A->>G: Stream audio
    end
    G-->>A: Tool call (optional)
    A->>T: google_search / Maps MCP
    T-->>A: Result
    G-->>A: Audio chunks + transcriptions
    A-->>S: Live events
    S-->>C: audio / text / user_transcript
    C-->>U: Play 24 kHz audio, show transcript
    S-->>C: turn_complete or interrupted
```

## ✨ Key Features

- **Native-audio conversation** — `response_modalities=["AUDIO"]` with a configurable prebuilt voice (`VOICE_NAME`).
- **Bidirectional streaming** — ADK `Runner.run_live` with `StreamingMode.BIDI` and a `LiveRequestQueue`.
- **Live transcription** — input and output audio transcription are enabled and streamed to the UI as `user_transcript` / `text` messages.
- **Barge-in / interruption handling** — server forwards `interrupted` events so the client can stop playback.
- **Tool use mid-conversation** — ADK built-in `google_search` plus a Google Maps `MCPToolset` launched via `npx`.
- **Concurrent pipeline** — per-client `asyncio.TaskGroup` with separate tasks for receiving client messages, sending audio, sending video frames, and relaying model responses.
- **Multimodal-ready** — the server accepts JPEG video frames (`type: "video"`), and `stream_manager.js` contains webcam and screen-share capture helpers (not wired to a button in the default UI).
- **Per-connection sessions** — each WebSocket connection gets its own ADK session in an `InMemorySessionService`.

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Agent framework | [Google ADK](https://google.github.io/adk-docs/) (`google-adk`) |
| Model | Gemini 2.5 Flash native audio (configurable via `MODEL`) |
| Tools | ADK `google_search`, Model Context Protocol Google Maps server |
| Server | Python 3.11+, `asyncio`, `websockets`, `python-dotenv` |
| Client | HTML, Tailwind CSS (CDN), vanilla JavaScript, Web Audio API, MediaDevices API |

## 📁 Repository Structure

```
.
├── client/
│   ├── interface.html        # UI: mic button, transcript, audio indicator
│   ├── sound_handler.js      # WebSocket client, mic capture (16 kHz), audio playback (24 kHz)
│   └── stream_manager.js     # Extends the audio client with webcam/screen frame streaming
├── server/
│   ├── core_utils.py         # Env config, system instruction, BaseStreamServer (WebSocket server)
│   ├── streaming_service.py  # ADK Agent, tools, live session + streaming tasks (entry point)
│   ├── requirements.txt      # Python dependencies
│   ├── start_servers.sh      # Convenience script to run the server
│   └── .env.example          # Template for required environment variables
├── docs/
│   └── blog.md               # Step-by-step build guide (blog article)
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- **Python 3.11+** (the server uses `asyncio.TaskGroup`)
- **Node.js / `npx`** — used to launch the Google Maps MCP server
- A **Gemini API key** (Google AI Studio) *or* a Google Cloud project with Vertex AI enabled
- A **Google Maps Platform API key**
- A modern browser with microphone access

### 1. Clone and install

```bash
git clone https://github.com/Ashwinikumar1/NavigoAI_Voice_Agent_ADk.git
cd NavigoAI_Voice_Agent_ADk/server

python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
# then edit .env
```

| Variable | Used by | Description |
|---|---|---|
| `GOOGLE_API_KEY` | google-genai SDK | Gemini API key (when `GOOGLE_GENAI_USE_VERTEXAI=FALSE`) |
| `GOOGLE_GENAI_USE_VERTEXAI` | google-genai SDK | `FALSE` for Gemini API key, `TRUE` for Vertex AI |
| `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION` | google-genai SDK | Required only for Vertex AI |
| `MODEL` | `core_utils.py` | Live native-audio model name, e.g. `gemini-2.5-flash-preview-native-audio-dialog` |
| `VOICE_NAME` | `core_utils.py` | Prebuilt voice, e.g. `Puck` |
| `PROJECT_ID`, `LOCATION` | `core_utils.py` | Project / region settings |
| `GOOGLE_MAPS_API_KEY` | `streaming_service.py` | Passed to the Google Maps MCP server |

> [!IMPORTANT]
> Never commit `server/.env`. It is listed in `.gitignore`.

### 3. Run the server

```bash
cd server
./start_servers.sh          # or: python3 streaming_service.py
```

The WebSocket server listens on `ws://localhost:8080`.

### 4. Open the client

Open [`client/interface.html`](client/interface.html) in your browser (or serve the folder, e.g. `python3 -m http.server -d client 5500` and visit `http://localhost:5500/interface.html`). The page connects to `ws://localhost:8080` automatically.

## 💬 Usage

1. Click the **mic** button and allow microphone access.
2. Ask a travel question, for example:
   - *"What are the must-see places in Jaipur for a weekend trip?"* → Google Search
   - *"How long does it take to drive from Bangalore to Mysore?"* → Google Maps MCP
3. NaviGo AI replies with spoken audio while the transcript appears in the UI. Speak over it to interrupt.

### WebSocket message protocol

| Direction | `type` | Payload |
|---|---|---|
| Client → Server | `audio` | base64 PCM16, 16 kHz |
| Client → Server | `video` | base64 JPEG frame, `mode`: `webcam` / `screen` |
| Client → Server | `end` / `text` | turn end marker / text (logged) |
| Server → Client | `ready` | sent on connect |
| Server → Client | `audio` | base64 PCM, 24 kHz |
| Server → Client | `text` / `user_transcript` | model / user transcription chunks |
| Server → Client | `interrupted` / `turn_complete` | turn state |
| Server → Client | `session_id` | session resumption handle (if provided) |

## ⚙️ Configuration

- **Persona / behaviour:** edit `SYSTEM_INSTRUCTION` in [`server/core_utils.py`](server/core_utils.py).
- **Port:** `StreamingService(host="0.0.0.0", port=8080)` in [`server/streaming_service.py`](server/streaming_service.py); update the URL in `client/interface.html` if you change it.
- **Tools:** add or remove tools in the `Agent(tools=[...])` list in `streaming_service.py`.

## 🧭 What I built — step by step

1. **Agent definition** — an ADK `Agent` with the NaviGo AI travel persona (`SYSTEM_INSTRUCTION` in `core_utils.py`) and a configurable native-audio Gemini model and prebuilt voice.
2. **Tools** — attached ADK's built-in `google_search` and an `MCPToolset` that launches `@modelcontextprotocol/server-google-maps` over stdio via `npx`.
3. **WebSocket server** — `BaseStreamServer` (`websockets`, port 8080) that accepts browser connections and sends a `ready` message.
4. **Live session** — per connection, an `InMemorySessionService` session, a `LiveRequestQueue`, and `Runner.run_live` with `StreamingMode.BIDI`, `response_modalities=["AUDIO"]` and input/output transcription enabled.
5. **Concurrent streaming pipeline** — an `asyncio.TaskGroup` with tasks for receiving client messages, forwarding audio and JPEG frames to the queue, and relaying model audio, transcripts, `interrupted` and `turn_complete` events.
6. **Browser client** — `sound_handler.js` captures mic audio as 16 kHz PCM16 and plays back 24 kHz PCM with barge-in support; `stream_manager.js` adds webcam/screen-frame capture; `interface.html` shows the transcript.
7. **Docs** — wrote the step-by-step build guide published on the Google Cloud Blog ([docs/blog.md](docs/blog.md)).

## 🔐 Security

- **Secrets** — API keys live only in `server/.env` (git-ignored); [`server/.env.example`](server/.env.example) holds placeholders. In production, store `GOOGLE_MAPS_API_KEY` in **Secret Manager** and prefer Vertex AI with a service account over a Gemini API key.
- **IAM least privilege** — run Cloud Run with a dedicated service account granted only `roles/aiplatform.user` and `roles/secretmanager.secretAccessor` on the needed secrets; restrict the Maps key by API and referrer/IP.
- **Endpoint auth** — the demo WebSocket is unauthenticated and uses `ws://`. Production must use `wss://` behind an HTTPS load balancer with IAP or token (e.g. Firebase Auth / ID token) validation on connect, plus an `Origin` allow-list.
- **Input validation** — validate message `type`, cap payload/frame size and rate per connection, and reject malformed base64 before forwarding to the model.
- **PII / voice data** — audio and transcripts are not persisted by this code (in-memory sessions only). Keep it that way or define retention, avoid logging raw audio/transcripts, and disclose recording to users.
- **Prompt injection & tool guardrails** — tool outputs (search results, Maps data) are untrusted; keep the agent's tools read-only, constrain scope via the system instruction, and consider ADK `before_tool_callback` / model callbacks to filter tool arguments and responses.
- **Audit logging** — enable Cloud Audit Logs for Vertex AI and Secret Manager and log connection/session IDs (not content) to Cloud Logging.

## 🚀 Path to Production

- **Deploy target** — containerize `server/` (Python + Node.js for `npx`) and deploy to **Cloud Run** with session affinity, WebSocket-friendly request timeouts and min instances to avoid cold starts; serve `client/` from Cloud Storage / Firebase Hosting.
- **CI/CD** — **Cloud Build** trigger: lint, unit tests, image build → **Artifact Registry** → deploy to Cloud Run with staged traffic splitting.
- **State** — replace `InMemorySessionService` with a persistent session service (e.g. Vertex AI session service / database-backed) for resumption across instances.
- **Observability** — structured logs in **Cloud Logging**, latency (time-to-first-audio), interruption and tool-error metrics in **Cloud Monitoring**, and request tracing with **Cloud Trace**.
- **Evaluation** — build an ADK eval set of travel queries to check tool selection (Search vs Maps), answer grounding and persona adherence before each release.
- **Scaling & cost** — each connection holds a long-lived Live session; set concurrency per instance, max session duration and idle timeouts, and monitor Gemini Live audio token and Maps API usage with budgets/alerts.
- **Governance** — pin model versions, review the Maps MCP package version, apply VPC Service Controls / org policies where required.

## 👤 Author

**Ashwini Kumar** — [github.com/Ashwinikumar1](https://github.com/Ashwinikumar1)
