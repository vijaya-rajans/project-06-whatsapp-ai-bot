"""
Vaixus WhatsApp AI Business Bot — FastAPI REST Interface
Handles Twilio WhatsApp webhook, manual testing endpoints, FAQ management,
and conversation history. Deploy this and point Twilio webhook here.
"""

import os
import uuid
import logging
import asyncio
from datetime import datetime
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, Request, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("vaixus.api")

# ── App init ──────────────────────────────────────────────────────────────────

app = FastAPI(
    title="Vaixus WhatsApp AI Business Bot",
    description="AI-powered WhatsApp bot that answers customer FAQs 24/7. Built by Soorya S.V. | vaixus.tech",
    version="1.0.0",
)

executor = ThreadPoolExecutor(max_workers=5)

# Global bot instance (initialized on startup)
bot = None


@app.on_event("startup")
async def startup_event():
    global bot
    from bot import WhatsAppAIBot
    provider = os.getenv("AI_PROVIDER", "groq")
    faq_path = os.getenv("FAQ_PATH", None)
    bot = WhatsAppAIBot(model_provider=provider, faq_path=faq_path)
    logger.info(f"Vaixus WhatsApp Bot started — Provider: {provider.upper()}")


# ── Pydantic models ────────────────────────────────────────────────────────────

class MessageRequest(BaseModel):
    from_number: str
    message: str
    customer_name: Optional[str] = "Customer"
    auto_reply: Optional[bool] = False  # Set True only if Twilio is configured


class FAQUpdateRequest(BaseModel):
    key: str
    value: str


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return {
        "service": "Vaixus WhatsApp AI Business Bot",
        "version": "1.0.0",
        "status": "running",
        "built_by": "Soorya S.V.",
        "website": "vaixus.tech",
        "endpoints": {
            "webhook": "POST /webhook/whatsapp  ← Point Twilio here",
            "test_message": "POST /message",
            "history": "GET /conversation/{phone_number}",
            "clear": "DELETE /conversation/{phone_number}",
            "faq": "GET /faq",
            "update_faq": "POST /faq",
            "stats": "GET /stats",
            "logs": "GET /logs",
        },
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "bot_ready": bot is not None,
        "provider": bot.provider if bot else None,
        "active_conversations": len(bot.conversation_memory) if bot else 0,
        "timestamp": datetime.now().isoformat(),
    }


# ── Twilio Webhook ─────────────────────────────────────────────────────────────

@app.post("/webhook/whatsapp")
async def whatsapp_webhook(
    From: str = Form(...),
    Body: str = Form(...),
    ProfileName: Optional[str] = Form(default="Customer"),
    WaId: Optional[str] = Form(default=None),
):
    """
    Twilio WhatsApp webhook endpoint.
    Configure this URL in your Twilio console:
    https://timberwolf-mastiff-9776.twil.io/demo-reply

    Twilio sends: From, Body, ProfileName, WaId (and others).
    We process the message and reply automatically.
    """
    logger.info(f"Webhook: {From} ({ProfileName}): {Body[:60]}...")

    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            executor,
            lambda: bot.handle_webhook(
                from_number=From,
                message_body=Body,
                profile_name=ProfileName or "Customer",
                auto_reply=True,
            )
        )

        # Twilio expects a TwiML response (can be empty if replying via API)
        # Returning empty TwiML prevents Twilio from sending a blank message
        return PlainTextResponse(
            content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
            media_type="application/xml",
        )

    except Exception as e:
        logger.error(f"Webhook error: {e}")
        return PlainTextResponse(
            content='<?xml version="1.0" encoding="UTF-8"?><Response></Response>',
            media_type="application/xml",
            status_code=200,  # Always 200 to Twilio to prevent retry storms
        )


# ── Manual Message Test ────────────────────────────────────────────────────────

@app.post("/message")
async def send_test_message(req: MessageRequest):
    """
    Test the bot manually without WhatsApp.
    Send a message and get the AI reply.
    """
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            executor,
            lambda: bot.handle_webhook(
                from_number=req.from_number,
                message_body=req.message,
                profile_name=req.customer_name,
                auto_reply=req.auto_reply,
            )
        )
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"Message processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ── Conversation Management ────────────────────────────────────────────────────

@app.get("/conversation/{phone_number:path}")
async def get_conversation(phone_number: str):
    """Get conversation history for a phone number."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    history = bot.get_conversation_history(phone_number)
    return {
        "phone_number": phone_number,
        "turns": len(history) // 2,
        "messages": history,
        "timestamp": datetime.now().isoformat(),
    }


@app.delete("/conversation/{phone_number:path}")
async def clear_conversation(phone_number: str):
    """Clear conversation memory for a phone number."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    cleared = bot.clear_conversation(phone_number)
    return {
        "phone_number": phone_number,
        "cleared": cleared,
        "timestamp": datetime.now().isoformat(),
    }


# ── FAQ Management ─────────────────────────────────────────────────────────────

@app.get("/faq")
async def get_faq():
    """Get the current FAQ knowledge base."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    return {
        "count": len(bot.faq),
        "faq": bot.faq,
        "timestamp": datetime.now().isoformat(),
    }


@app.post("/faq")
async def update_faq(req: FAQUpdateRequest):
    """Add or update an FAQ entry. Bot immediately uses new knowledge."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    bot.update_faq(req.key, req.value)
    return {
        "success": True,
        "updated_key": req.key,
        "total_faq_entries": len(bot.faq),
        "timestamp": datetime.now().isoformat(),
    }


# ── Stats & Logs ───────────────────────────────────────────────────────────────

@app.get("/stats")
async def get_stats():
    """Get bot usage statistics."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    return {
        **bot.get_stats(),
        "timestamp": datetime.now().isoformat(),
    }


@app.get("/logs")
async def get_logs(limit: int = 50):
    """Get recent message logs."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    all_logs = bot.get_all_logs()
    return {
        "total": len(all_logs),
        "returned": min(limit, len(all_logs)),
        "logs": all_logs[-limit:],
        "timestamp": datetime.now().isoformat(),
    }


@app.delete("/logs")
async def clear_logs():
    """Clear all message logs from memory."""
    if not bot:
        raise HTTPException(status_code=503, detail="Bot not initialized")

    count = len(bot.message_log)
    bot.message_log.clear()
    return {
        "cleared": count,
        "timestamp": datetime.now().isoformat(),
    }


# ── Run ────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8006, reload=True)
