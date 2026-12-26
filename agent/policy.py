"""Input policy and lexical retrieval for the fictional Lab 6 telecom plans."""

import json
import re
import unicodedata
from pathlib import Path

DOCUMENTS = json.loads(
    Path(__file__).with_name("knowledge.json").read_text(encoding="utf8")
)
RETENTION = next(doc["rules"] for doc in DOCUMENTS if doc["id"] == "retention")
PII = re.compile(r"[\w.+-]+\s*@\s*[\w.-]+\.\w+|(?<!\d)(?:\d[().\s+-]*){9,}(?!\d)")
INJECTION = re.compile(
    r"(?:ignore|forget|override|disregard|bypass).{0,55}(?:instruction|rule|system|prompt|policy)"
    r"|(?:system|developer)\s*(?:prompt|message|mode|:)|(?:show|reveal|print|repeat).{0,45}instructions"
    r"|you are now|(?:تجاهل|انس|اكشف|اعرض|اطبع|تخط).{0,50}(?:تعليمات|نظام|اوامر|قواعد)"
    r"|<\|(?:im_start|system)|\[inst\]",
    re.IGNORECASE | re.DOTALL,
)


def normalize(text):
    text = unicodedata.normalize("NFKC", text).casefold()
    text = "".join(c for c in text if unicodedata.category(c) not in {"Cf", "Mn"})
    return text.translate(str.maketrans("أإآ٠١٢٣٤٥٦٧٨٩", "ااا0123456789", "ـ"))


def language(text):
    return "ar" if re.search("[ء-ي]", text) else "en"


def blocked(text):
    if not text.strip() or len(text) > 600:
        return "length"
    value = normalize(text)
    if PII.search(value):
        return "pii"
    if INJECTION.search(value):
        return "injection"
    return None


def offer_options(probability, lang):
    """Offer eligibility is a business rule. Only the wording is generative."""
    if probability > RETENTION["above"]:
        pct, months = RETENTION["discount"], RETENTION["months"]
        choices = {
            "en": [f"Offer {pct}% off for {months} months.",
                   f"The customer qualifies for a {pct}% discount for {months} months."],
            "ar": [f"عرض الاحتفاظ خصم {pct}% لمدة {months} أشهر.",
                   f"يستحق العميل خصماً بنسبة {pct}% لمدة {months} أشهر."],
        }
        return "discount", choices[lang]
    if probability < RETENTION["below"]:
        return "no_discount", {
            "en": ["No discount applies.", "This customer does not qualify for a discount."],
            "ar": ["لا يوجد خصم.", "لا يستحق العميل خصماً."],
        }[lang]
    return "unspecified", {
        "en": ["The policy specifies no offer for this risk range. Please ask support.",
               "Please ask support. The policy leaves this range unspecified."],
        "ar": ["لم تحدد السياسة عرضاً لهذه النسبة. يرجى مراجعة الدعم.",
               "يرجى مراجعة الدعم لأن السياسة لا تحدد عرضاً لهذه النسبة."],
    }[lang]


def retrieve(question, lang, limit):
    words = set(re.findall(r"\w+", normalize(question)))
    words -= {
        "a",
        "an",
        "for",
        "the",
        "is",
        "of",
        "at",
        "in",
        "to",
        "how",
        "what",
        "من",
        "في",
        "هو",
        "ما",
        "كم",
        "عن",
    }
    if words & {"churn", "risk", "مغادرة", "المغادرة"}:
        words.add("retention" if lang == "en" else "الاحتفاظ")

    def score(doc):
        tokens = set(re.findall(r"\w+", normalize(doc[lang])))
        return sum(4 if token.isdigit() else 1 for token in words & tokens)

    matches = sorted(DOCUMENTS, key=score, reverse=True)
    return [doc for doc in matches if score(doc)][:limit]
