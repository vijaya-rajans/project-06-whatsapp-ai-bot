"""
Vaixus WhatsApp AI Business Bot — Core Engine
Handles incoming messages, AI response generation, FAQ matching,
and outbound replies via Twilio WhatsApp API.
"""

import os
import json
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger("vaixus.bot")


class WhatsAppAIBot:
    """
    AI-powered WhatsApp bot that answers customer FAQs 24/7.
    Supports custom knowledge base, escalation to human, and conversation memory.
    """

    DEFAULT_FAQ = {
        "hours": "We are open Monday to Saturday, 9 AM to 6 PM IST.",
        "location": "We are based in Tamil Nadu, India. We serve clients globally.",
        "pricing": "Our pricing depends on your project scope. Please share details and we'll send a custom quote within 24 hours.",
        "services": "We offer AI automation, web scraping, chatbots, lead generation systems, and custom Python development.",
        "contact": "You can reach us at soorya@vaixus.tech or via WhatsApp at this number.",
        "turnaround": "Most projects are delivered within 3 to 7 business days depending on complexity.",
        "payment": "We accept bank transfer, UPI, and PayPal for international clients.",
        "refund": "We offer revisions until you are satisfied. Refunds are handled case by case.",
        "portfolio": "Check our portfolio at github.com/sooryasv and website at vaixus.tech",
        "technology": "We work with Python, AI/ML, LangChain, FastAPI, and automation frameworks.",
    }

    def __init__(self, model_provider: str = "groq", faq_path: Optional[str] = None):
        self.provider = model_provider.lower()
        self.conversation_memory: dict = {}  # phone_number -> list of messages
        self.message_log: list = []

        # Load FAQ knowledge base
        if faq_path and os.path.exists(faq_path):
            with open(faq_path, "r") as f:
                self.faq = json.load(f)
            logger.info(f"Loaded FAQ from {faq_path} — {len(self.faq)} entries")
        else:
            self.faq = self.DEFAULT_FAQ
            logger.info(f"Using default FAQ — {len(self.faq)} entries")

        # Build system prompt from FAQ
        self.system_prompt = self._build_system_prompt()

        # Initialize AI provider
        if self.provider == "groq":
            from groq import Groq
            self.groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
            logger.info("Provider: Groq (llama-3.3-70b-versatile)")
        elif self.provider == "gemini":
            from google import genai
            self.gemini_client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
            logger.info("Provider: Gemini (gemini-2.5-flash-lite)")
        else:
            raise ValueError(f"Unknown provider: {self.provider}. Choose 'groq' or 'gemini'.")

        # Initialize Twilio if credentials present
        self.twilio_enabled = False
        account_sid = os.getenv("TWILIO_ACCOUNT_SID")
        auth_token = os.getenv("TWILIO_AUTH_TOKEN")
        self.twilio_from = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")

        if account_sid and auth_token:
            from twilio.rest import Client as TwilioClient
            self.twilio_client = TwilioClient(account_sid, auth_token)
            self.twilio_enabled = True
            logger.info("Twilio WhatsApp: ENABLED")
        else:
            logger.warning("Twilio credentials not found — running in simulation mode")

    def _build_system_prompt(self) -> str:
        faq_text = "\n".join([f"- {k}: {v}" for k, v in self.faq.items()])
        return f"""You are a professional AI customer support assistant for Vaixus Technologies, 
an AI automation company based in Tamil Nadu, India.

Your job is to answer customer questions via WhatsApp in a friendly, concise, and helpful manner.

BUSINESS KNOWLEDGE BASE:
{faq_text}

RULES:
1. Keep replies SHORT — WhatsApp users prefer brief messages (2-4 sentences max).
2. Be warm and professional. Use the customer's name if known.
3. If you cannot answer confidently from the knowledge base, say: 
   "Let me connect you with our team for a detailed answer. Please expect a reply within a few hours."
4. Never make up pricing or timelines — refer to the knowledge base.
5. End responses with a helpful follow-up question when appropriate.
6. Respond in the same language the customer uses (English or Tamil).
7. Do not use markdown — plain text only for WhatsApp."""

    def _call_ai(self, messages: list) -> str:
        """Call AI provider with conversation history."""
        try:
            if self.provider == "groq":
                full_messages = [{"role": "system", "content": self.system_prompt}] + messages
                completion = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=full_messages,
                    temperature=0.4,
                    max_tokens=300,
                )
                return completion.choices[0].message.content.strip()

            elif self.provider == "gemini":
                # Flatten conversation for Gemini
                conversation_text = self.system_prompt + "\n\n"
                for msg in messages:
                    role = "Customer" if msg["role"] == "user" else "Assistant"
                    conversation_text += f"{role}: {msg['content']}\n"
                conversation_text += "Assistant:"

                response = self.gemini_client.models.generate_content(
                    model="gemini-2.5-flash-lite",
                    contents=conversation_text
                )
                return response.text.strip()

        except Exception as e:
            logger.error(f"AI call failed: {e}")
            return "I'm having a brief technical issue. Please try again in a moment, or reach us at soorya@vaixus.tech"

    def process_message(self, from_number: str, message_body: str, customer_name: str = "Customer") -> dict:
        """
        Process an incoming WhatsApp message and generate AI reply.

        Args:
            from_number: Sender's WhatsApp number (e.g., 'whatsapp:+919876543210')
            message_body: The text message received
            customer_name: Customer name if known

        Returns:
            dict with reply text, conversation history, and metadata
        """
        logger.info(f"Message from {from_number}: {message_body[:80]}...")

        # Maintain conversation memory per phone number (last 6 exchanges = 12 messages)
        if from_number not in self.conversation_memory:
            self.conversation_memory[from_number] = []

        history = self.conversation_memory[from_number]

        # Check for escalation keywords
        escalation_keywords = ["human", "agent", "person", "staff", "manager", "complaint", "urgent", "emergency"]
        needs_escalation = any(kw in message_body.lower() for kw in escalation_keywords)

        if needs_escalation:
            reply = (
                f"I understand you'd like to speak with our team directly. "
                f"I'm connecting you now — please expect a response from Soorya within a few hours. "
                f"You can also email us at soorya@vaixus.tech for faster response. "
                f"Thank you for your patience!"
            )
        else:
            # Add current message to history
            history.append({"role": "user", "content": f"{customer_name}: {message_body}"})

            # Generate AI reply
            reply = self._call_ai(history)

            # Add reply to history
            history.append({"role": "assistant", "content": reply})

            # Keep only last 12 messages (6 exchanges) to stay within token limits
            if len(history) > 12:
                self.conversation_memory[from_number] = history[-12:]

        # Log the interaction
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "from": from_number,
            "customer_name": customer_name,
            "message": message_body,
            "reply": reply,
            "escalated": needs_escalation,
            "provider": self.provider,
        }
        self.message_log.append(log_entry)

        return {
            "success": True,
            "error": None,
            "from": from_number,
            "customer_name": customer_name,
            "incoming_message": message_body,
            "reply": reply,
            "escalated": needs_escalation,
            "conversation_turns": len(self.conversation_memory.get(from_number, [])) // 2,
            "timestamp": log_entry["timestamp"],
        }

    def send_whatsapp_reply(self, to_number: str, message: str) -> dict:
        """
        Send WhatsApp message via Twilio.

        Args:
            to_number: Recipient number in format 'whatsapp:+91XXXXXXXXXX'
            message: Text to send

        Returns:
            dict with send status and message SID
        """
        if not self.twilio_enabled:
            logger.warning(f"[SIMULATION] Would send to {to_number}: {message[:60]}...")
            return {
                "success": True,
                "simulated": True,
                "to": to_number,
                "message_preview": message[:100],
                "sid": "SIM_" + datetime.now().strftime("%Y%m%d%H%M%S"),
            }

        try:
            msg = self.twilio_client.messages.create(
                from_=self.twilio_from,
                to=to_number,
                body=message,
            )
            logger.info(f"Sent reply to {to_number} — SID: {msg.sid}")
            return {
                "success": True,
                "simulated": False,
                "to": to_number,
                "sid": msg.sid,
                "status": msg.status,
            }
        except Exception as e:
            logger.error(f"Failed to send WhatsApp message: {e}")
            return {"success": False, "error": str(e), "to": to_number}

    def handle_webhook(self, from_number: str, message_body: str,
                       profile_name: str = "Customer", auto_reply: bool = True) -> dict:
        """
        Full webhook handler — process message and optionally send reply.
        This is called by the FastAPI webhook endpoint.

        Args:
            from_number: Twilio's 'From' field (e.g., 'whatsapp:+919876543210')
            message_body: Twilio's 'Body' field
            profile_name: Twilio's 'ProfileName' field
            auto_reply: Whether to automatically send the reply via Twilio

        Returns:
            Complete processing result dict
        """
        result = self.process_message(from_number, message_body, profile_name)

        if auto_reply and result["success"]:
            send_result = self.send_whatsapp_reply(from_number, result["reply"])
            result["send_status"] = send_result

        return result

    def get_conversation_history(self, phone_number: str) -> list:
        """Get full conversation history for a phone number."""
        return self.conversation_memory.get(phone_number, [])

    def clear_conversation(self, phone_number: str) -> bool:
        """Clear conversation memory for a phone number."""
        if phone_number in self.conversation_memory:
            del self.conversation_memory[phone_number]
            logger.info(f"Cleared conversation for {phone_number}")
            return True
        return False

    def get_all_logs(self) -> list:
        """Return all message logs."""
        return self.message_log

    def get_stats(self) -> dict:
        """Return bot statistics."""
        total = len(self.message_log)
        escalated = sum(1 for l in self.message_log if l.get("escalated"))
        unique_users = len(set(l["from"] for l in self.message_log))
        return {
            "total_messages": total,
            "unique_users": unique_users,
            "escalations": escalated,
            "escalation_rate": f"{(escalated/total*100):.1f}%" if total > 0 else "0%",
            "active_conversations": len(self.conversation_memory),
            "provider": self.provider,
        }

    def update_faq(self, key: str, value: str):
        """Dynamically update the FAQ knowledge base."""
        self.faq[key] = value
        self.system_prompt = self._build_system_prompt()
        logger.info(f"FAQ updated: {key}")

    def save_logs(self, output_path: str):
        """Save message logs to JSON file."""
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w") as f:
            json.dump(self.message_log, f, indent=2)
        logger.info(f"Logs saved to {output_path}")
