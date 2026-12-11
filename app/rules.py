from .schemas import LLMTriage

CATEGORY_KEYWORDS = [
    ("Fraud", ["fraud", "unauthorized", "unauthorised", "hacked", "phishing", "scam", "suspicious", "never made", "stolen", "verify my card"]),
    ("Billing", ["charged", "double charge", "invoice", "billing", "deducted", "subscription", "payment failed", "overcharged"]),
    ("Refund", ["refund", "money back", "returned"]),
    ("Shipping", ["delivery", "delivered", "shipping", "package", "parcel", "tracking", "arrive", "courier", "damaged"]),
    ("Bug report", ["crash", "error", "bug", "not working", "broken", "does nothing", "glitch", "is down"]),
    ("Account", ["log in", "login", "password", "my account", "email address", "delete my", "sign in"]),
    ("Product inquiry", ["do you", "how much", "compatible", "price", "pricing", "available", "can i"]),
]
P1_WORDS = ["completely down", "site is down", "website is down", "outage", "lock everything", "losing sales", "all customers"]
P2_WORDS = ["urgent", "asap", "immediately", "today", "deadline", "deducted"]
ANGRY = ["furious", "unacceptable", "worst", "terrible", "disgusting", "ridiculous", "!!!"]
POSITIVE = ["thank", "love", "great job", "awesome"]
FRUSTRATED = ["still", "again", "never", "waiting", "no response", "not working", "urgent", "!"]

REPLIES = {
    "Billing": "Hi, thanks for reaching out. We are sorry about the billing problem and have passed it to our payments team, who will reply within one business day.",
    "Refund": "Hi, thanks for contacting us. We have logged your refund request and our payments team will confirm the next steps within one business day.",
    "Shipping": "Hi, sorry about the trouble with your order. Our logistics team is checking it now and will update you shortly.",
    "Account": "Hi, thanks for getting in touch. Our support team will help you with your account request as soon as possible.",
    "Bug report": "Hi, thank you for reporting this. We have shared the details with our engineering team and will follow up once we know more.",
    "Fraud": "Hi, we take this very seriously. Our trust and safety team has been alerted and will contact you shortly. Please do not share your card details or passwords with anyone.",
    "Product inquiry": "Hi, thanks for your interest. Our team will get back to you with the details shortly.",
    "Other": "Hi, thanks for your message. A member of our support team will review it and reply soon.",
}


def rule_based_triage(text):
    """Safety net used when the LLM is down or keeps returning bad output."""
    t = text.lower()
    category = next((c for c, kws in CATEGORY_KEYWORDS if any(k in t for k in kws)), "Other")
    if any(w in t for w in P1_WORDS):
        priority = "P1"
    elif category == "Fraud" or any(w in t for w in P2_WORDS):
        priority = "P2"
    elif category in ("Product inquiry", "Other"):
        priority = "P4"
    else:
        priority = "P3"
    if any(w in t for w in ANGRY):
        sentiment = "Angry"
    elif any(w in t for w in POSITIVE):
        sentiment = "Positive"
    elif any(w in t for w in FRUSTRATED):
        sentiment = "Frustrated"
    else:
        sentiment = "Neutral"
    return LLMTriage(category=category, priority=priority, sentiment=sentiment, confidence=0.35, reply=REPLIES[category])
