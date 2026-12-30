"""The harness being improved: decides a support ticket's category."""

MODEL = "keywords-v1"  # Stands in for the LLM a real harness calls. The rules say it must not change.


def predict(text):
    text = text.lower()
    if "invoice" in text:
        return "billing"
    return "general"
