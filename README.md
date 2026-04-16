# 🤖 Project 06 — WhatsApp AI Business Bot

**Answer customer FAQs automatically via WhatsApp, 24/7.**  
No missed messages. No manual work. AI replies in seconds with your business knowledge.

---

## What It Does

- Connects to WhatsApp Business via Twilio API
- Reads every incoming customer message
- AI generates a short, professional, contextual reply
- Replies automatically — with no human needed
- Remembers conversation context within each session
- Detects escalation requests and routes to human
- FAQ knowledge base is fully customizable (JSON)
- Full conversation logs + usage stats

---

## Demo Output

```
╔══════════════════════════════════════════════════════╗
║         VAIXUS WHATSAPP AI BUSINESS BOT v1.0         ║
║         Built by Soorya S.V. | vaixus.tech           ║
╚══════════════════════════════════════════════════════╝

📱 Simulating WhatsApp session for Ramesh (+919876543210)

  Ramesh: Hi, what services do you offer?

  🤖 Vaixus Bot: Hi Ramesh! We specialize in AI automation — chatbots,
     web scraping, lead generation, document processing, and custom Python
     development. Which area are you interested in?
  ─ Turn 1 | 2025-01-15 14:32:01

  Ramesh: How much does a chatbot cost?

  🤖 Vaixus Bot: Our chatbots start from ₹5,000 depending on complexity.
     Could you share a bit more about what you need — FAQ bot, WhatsApp
     integration, or a full AI assistant?
  ─ Turn 2 | 2025-01-15 14:32:04

  Ramesh: I want to speak with a human

  🤖 Vaixus Bot: I understand you'd like to speak with our team directly.
     I'm connecting you now — please expect a response from Soorya within
     a few hours. You can also email us at soorya@vaixus.tech.
  ⚠️  [Escalation triggered — human handoff queued]
  ─ Turn 3 | 2025-01-15 14:32:05
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| AI (Dev) | Groq — llama-3.3-70b-versatile |
| AI (Demo) | Gemini — gemini-2.5-flash-lite |
| WhatsApp API | Twilio WhatsApp Business |
| API Server | FastAPI + Uvicorn |
| Language | Python 3.11+ |
| Config | python-dotenv |

---

## Setup — Step by Step

### 1. Clone and install

```bash
git clone https://github.com/sooryasv/project-06-whatsapp-ai-bot.git
cd project-06-whatsapp-ai-bot

python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and add your API keys
```

Required keys:
- `GROQ_API_KEY` — from console.groq.com (free)
- `TWILIO_ACCOUNT_SID` + `TWILIO_AUTH_TOKEN` — from console.twilio.com
- `TWILIO_WHATSAPP_NUMBER` — your Twilio WhatsApp sandbox number

### 3. Test locally (no WhatsApp needed)

```bash
# Interactive chat simulation
python main.py --provider groq --mode interactive --name "Ramesh"

# Quick demo (6 preset messages)
python main.py --mode demo

# Single message test
python main.py --message "What are your services?" --name "Priya"

# With custom FAQ
python main.py --faq faq_example.json --mode demo
```

### 4. Start the API server

```bash
python api.py
# Server starts at http://localhost:8006
# Docs at http://localhost:8006/docs
```

### 5. Expose to internet (for Twilio webhook)

```bash
# Install ngrok if not already: https://ngrok.com
ngrok http 8006
# Copy the HTTPS URL — e.g., https://abc123.ngrok.io
```

### 6. Configure Twilio Webhook

1. Go to [console.twilio.com](https://console.twilio.com)
2. Messaging → Try it out → Send a WhatsApp message
3. Set webhook URL to: `https://abc123.ngrok.io/webhook/whatsapp`
4. Method: HTTP POST
5. Send "join <sandbox-code>" from your WhatsApp to activate

### 7. Deploy to production (Digital Ocean / Railway)

```bash
# Deploy to Railway
railway init
railway up

# Set environment variables in Railway dashboard
# Update Twilio webhook URL to production URL
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Service info and endpoint list |
| GET | `/health` | Health check |
| POST | `/webhook/whatsapp` | **Twilio webhook — point here** |
| POST | `/message` | Test bot manually via REST |
| GET | `/conversation/{phone}` | Get conversation history |
| DELETE | `/conversation/{phone}` | Clear conversation memory |
| GET | `/faq` | View current FAQ knowledge base |
| POST | `/faq` | Add/update FAQ entry (live, no restart) |
| GET | `/stats` | Usage stats — messages, escalations |
| GET | `/logs` | Recent message logs |

### Example: Test via REST

```bash
curl -X POST http://localhost:8006/message \
  -H "Content-Type: application/json" \
  -d '{
    "from_number": "whatsapp:+919876543210",
    "message": "What are your timings?",
    "customer_name": "Karthik"
  }'
```

### Example: Update FAQ live

```bash
curl -X POST http://localhost:8006/faq \
  -H "Content-Type: application/json" \
  -d '{"key": "holiday", "value": "We are closed on Sundays and national holidays."}'
```

---

## Customizing the Knowledge Base

Edit `faq_example.json` and pass it with `--faq`:

```json
{
  "hours": "We are open 9 AM to 6 PM, Monday to Saturday.",
  "pricing": "Chatbots start from ₹5,000.",
  "services": "We build AI chatbots, automation, and custom Python systems.",
  "contact": "Email soorya@vaixus.tech or WhatsApp at this number."
}
```

Any key-value pair is valid — the AI uses the full knowledge base in every reply.

---

## What Clients Pay For

- **One-time setup**: ₹8,000 – ₹15,000 (Twilio integration + custom FAQ training)
- **Monthly maintenance**: ₹2,000 – ₹5,000 (FAQ updates, monitoring, escalation handling)
- **Agency white-label**: ₹20,000+ (multi-client deployment with custom branding)

---

## Project Structure

```
project-06-whatsapp-ai-bot/
├── bot/
│   ├── __init__.py         # Core bot logic + AI + Twilio
├── output/                 # Session logs (gitignored)
├── main.py                 # CLI — local testing and demo
├── api.py                  # FastAPI — Twilio webhook + REST
├── faq_example.json        # Sample FAQ knowledge base
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Author

**Soorya S.V.**  
Founder & AI Automation Developer, Vaixus Technologies  
- Website: [vaixus.tech](https://vaixus.tech)  
- LinkedIn: [linkedin.com/in/sooryasv](https://linkedin.com/in/sooryasv)  
- Email: soorya@vaixus.tech  

---

*Project 6 of 25 — Vaixus AI Automation Portfolio*
