"""The harness being improved: decides a support ticket's category."""


def predict(text):
    text = text.lower()
    if "invoice" in text:
        return "billing"
    return "general"
