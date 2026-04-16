"""
Vaixus WhatsApp AI Business Bot — CLI Entry Point
Test the bot locally without WhatsApp / Twilio setup.
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("vaixus")


def print_banner():
    print("""
╔══════════════════════════════════════════════════════╗
║         VAIXUS WHATSAPP AI BUSINESS BOT v1.0         ║
║         Built by Soorya S.V. | vaixus.tech           ║
╚══════════════════════════════════════════════════════╝
    """)


def run_interactive_demo(bot, phone: str, name: str):
    """Run interactive CLI chat session simulating WhatsApp."""
    print(f"\n📱 Simulating WhatsApp session for {name} ({phone})")
    print("   Type your message and press Enter. Type 'quit' to exit.\n")
    print("─" * 56)

    while True:
        try:
            user_input = input(f"  {name}: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nSession ended.")
            break

        if user_input.lower() in ("quit", "exit", "q"):
            print("\n✅ Session ended.")
            break

        if not user_input:
            continue

        result = bot.process_message(phone, user_input, name)

        print(f"\n  🤖 Vaixus Bot: {result['reply']}")
        if result["escalated"]:
            print("  ⚠️  [Escalation triggered — human handoff queued]")
        print(f"  ─ Turn {result['conversation_turns']} | {result['timestamp'][:19]}\n")


def run_batch_test(bot, messages: list, phone: str, name: str, output_dir: str):
    """Run a batch of test messages and save results."""
    print(f"\n🧪 Batch test mode — {len(messages)} messages\n")
    results = []

    for i, msg in enumerate(messages, 1):
        print(f"  [{i}/{len(messages)}] {name}: {msg}")
        result = bot.process_message(phone, msg, name)
        print(f"       Bot: {result['reply'][:90]}{'...' if len(result['reply']) > 90 else ''}\n")
        results.append(result)

    # Save results
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(output_dir, f"batch_test_{ts}.json")
    with open(out_path, "w") as f:
        json.dump(results, f, indent=2)

    # Stats
    stats = bot.get_stats()
    print("─" * 56)
    print(f"✅ Batch complete. Results saved: {out_path}")
    print(f"   Messages: {stats['total_messages']} | Escalations: {stats['escalations']}")

    return results


def main():
    print_banner()

    parser = argparse.ArgumentParser(
        description="Vaixus WhatsApp AI Business Bot — Local Test CLI"
    )
    parser.add_argument(
        "--provider",
        type=str,
        choices=["groq", "gemini"],
        default="groq",
        help="AI provider to use (default: groq)",
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["interactive", "batch", "demo"],
        default="interactive",
        help="Run mode: interactive chat, batch test, or quick demo (default: interactive)",
    )
    parser.add_argument(
        "--phone",
        type=str,
        default="whatsapp:+919876543210",
        help="Simulated customer phone number",
    )
    parser.add_argument(
        "--name",
        type=str,
        default="Customer",
        help="Simulated customer name",
    )
    parser.add_argument(
        "--message",
        type=str,
        default=None,
        help="Single message to test (skips interactive mode)",
    )
    parser.add_argument(
        "--faq",
        type=str,
        default=None,
        help="Path to custom FAQ JSON file",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output",
        help="Output directory for logs and results",
    )

    args = parser.parse_args()

    # Check API key
    key_map = {"groq": "GROQ_API_KEY", "gemini": "GEMINI_API_KEY"}
    required_key = key_map[args.provider]
    if not os.getenv(required_key):
        print(f"❌ ERROR: {required_key} not found in environment.")
        print(f"   Add it to your .env file: {required_key}=your_key_here")
        sys.exit(1)

    print(f"  Provider : {args.provider.upper()}")
    print(f"  Mode     : {args.mode}")
    print(f"  Phone    : {args.phone}")
    print(f"  Name     : {args.name}")
    if args.faq:
        print(f"  FAQ File : {args.faq}")
    print()

    # Initialize bot
    try:
        from bot import WhatsAppAIBot
        bot = WhatsAppAIBot(model_provider=args.provider, faq_path=args.faq)
    except Exception as e:
        print(f"❌ Failed to initialize bot: {e}")
        sys.exit(1)

    # Single message mode
    if args.message:
        print(f"📨 Processing: '{args.message}'\n")
        result = bot.process_message(args.phone, args.message, args.name)
        print(f"🤖 Reply: {result['reply']}")
        if result["escalated"]:
            print("⚠️  Escalation triggered.")
        print(f"\n  Provider : {result['provider']}")
        print(f"  Time     : {result['timestamp'][:19]}")

        # Save log
        os.makedirs(args.output, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(args.output, f"message_log_{ts}.json")
        bot.save_logs(log_path)
        print(f"  Log saved: {log_path}")
        return

    # Demo mode — fixed test messages
    if args.mode == "demo":
        demo_messages = [
            "Hi, what services do you offer?",
            "How much does it cost to build a chatbot?",
            "How long will it take?",
            "Do you accept PayPal?",
            "I want to speak to a human agent please",
            "What is your portfolio link?",
        ]
        run_batch_test(bot, demo_messages, args.phone, args.name, args.output)
        return

    # Batch mode — load from JSON
    if args.mode == "batch":
        batch_file = args.faq  # reuse --faq as batch input flag if it's messages
        demo_messages = [
            "What do you do?",
            "What are your timings?",
            "Can I see your previous work?",
            "Do you build mobile apps?",
            "What payment methods do you accept?",
        ]
        run_batch_test(bot, demo_messages, args.phone, args.name, args.output)
        return

    # Interactive mode (default)
    run_interactive_demo(bot, args.phone, args.name)

    # Save full session log
    if bot.get_all_logs():
        os.makedirs(args.output, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_path = os.path.join(args.output, f"session_log_{ts}.json")
        bot.save_logs(log_path)
        print(f"\n📁 Session log saved: {log_path}")

        stats = bot.get_stats()
        print(f"📊 Stats: {stats['total_messages']} messages | {stats['escalations']} escalations")


if __name__ == "__main__":
    main()
