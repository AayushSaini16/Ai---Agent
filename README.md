# AutoStream AI Agent

A conversational sales agent for AutoStream, a fictional SaaS video editing tool for creators. Built as part of a ServiceHive/Inflx internship assignment.

The agent handles product inquiries, detects when someone's ready to sign up, collects their details, and fires a lead capture function. No UI — runs in the terminal.

---

## Stack

- **LangGraph** for the agent state machine
- **Groq** (free) as the LLM provider — running `llama-3.3-70b-versatile`
- **LangChain** for message handling and prompt abstractions
- Local JSON file as the knowledge base (no vector DB needed at this scale)

---

## Setup & Running Locally

**1. Clone and enter the project**

```bash
git clone <your-repo-url>
cd autostream_agent
```

**2. Create a virtual environment**

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Add your Groq API key**

Copy `.env.example` to `.env` and paste your key:

```bash
cp .env.example .env
```

Get a free key at [console.groq.com](https://console.groq.com) — no credit card needed.

**5. Run**

```bash
python main.py
```

---

## Project Structure

```
autostream_agent/
├── main.py                        # CLI entry point
├── requirements.txt
├── .env.example
├── knowledge_base/
│   └── autostream_kb.json         # Pricing, policies, FAQs
├── agent/
│   ├── graph.py                   # LangGraph state machine + all nodes
│   └── rag.py                     # Knowledge base loader
└── tools/
    └── lead_capture.py            # mock_lead_capture() function
```

---

## Architecture (~200 words)

The agent is built as a LangGraph state machine with three nodes: `classify → extract → generate`.

**Why LangGraph over AutoGen?**
LangGraph gives explicit control over state transitions. For something like a lead qualification flow — where the order of operations matters (don't ask for email before detecting intent, don't fire the tool before collecting all three fields) — a state machine is a better fit than AutoGen's looser agent loops. It's also easier to debug because you can inspect the graph visually and trace exactly which node ran and why.

**State management:**
All conversation history is stored in `AgentState.messages` as LangChain message objects. LangGraph's `add_messages` reducer appends to this list on every turn, so the LLM always receives the full conversation context. Alongside messages, the state tracks `intent`, `collected` (a dict building up name/email/platform), `lead_captured` (a boolean gate), and `turn_count`.

**RAG:**
The knowledge base is a local JSON file flattened into a plain text block injected into the system prompt. For the data size here (a few hundred tokens), this is cleaner than setting up a vector store — and faster.

**Tool calling:**
`mock_lead_capture()` is only called once all three fields are confirmed in `collected`. The `generate` node checks this before invoking the LLM, so the tool never fires prematurely.

---

## WhatsApp Deployment via Webhooks

Here's roughly how I'd wire this up to WhatsApp:

1. **Twilio or Meta Cloud API** — both expose a webhook URL you configure in their dashboard. Incoming messages hit your endpoint as a POST with the sender's phone number and message text.

2. **FastAPI/Flask server** — a thin web layer that receives the webhook, extracts the message, and passes it to `graph.invoke()`. The tricky part is persistence: since each HTTP request is stateless, you need to store `AgentState` between turns. A simple approach is Redis keyed by phone number (e.g. `state:{phone_number}`), serialized as JSON.

3. **Reply back** — after `graph.invoke()` returns, extract the latest `AIMessage` and POST it back to Twilio/Meta's send endpoint.

4. **Lead capture** — `mock_lead_capture()` would become a real API call to a CRM (HubSpot, Salesforce, or even a simple Airtable row).

The core agent logic doesn't change at all — just the I/O layer wrapping it.

---

## Sample Conversation

```
You: hey, what plans do you offer?

Agent: AutoStream has two plans. The Basic plan is $29/month — covers 10 videos/month
at 720p with email support. The Pro plan is $79/month and gets you unlimited videos,
4K resolution, AI captions, and 24/7 live support. Want me to break down either one
in more detail?

You: Pro sounds good, I think I want to sign up for my YouTube channel

Agent: Nice! Happy to get you set up. What's your name?

You: Riya Sharma

Agent: Got it, Riya. What's your email address?

You: riya@example.com

Agent: Perfect. And which platform are you primarily creating for — YouTube, Instagram,
TikTok, or somewhere else?

You: YouTube

==================================================
  LEAD CAPTURED SUCCESSFULLY
==================================================
  Name     : Riya Sharma
  Email    : riya@example.com
  Platform : YouTube
  Time     : 2025-01-15 14:32:07
==================================================

Agent: Perfect, you're all set! I've registered Riya Sharma (riya@example.com) for
AutoStream. Our team will reach out to get your YouTube account connected. Welcome aboard! 🎬
```

---

## Notes

- The LLM (LLaMA 3.3 70B on Groq) is genuinely free up to Groq's rate limits, which are generous enough for development and demos.
- Intent classification runs as a separate LLM call before the main response — adds one extra API call per turn but keeps the logic clean and auditable.
- Email validation is done with a regex in `tools/lead_capture.py` before the field is accepted into state.
