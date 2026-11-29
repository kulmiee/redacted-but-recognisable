"""Mode 1 - no protection (baseline): passages are sent unchanged."""
from src.privacy.base import PrivacyMode


class NoProtection(PrivacyMode):
    name = "mode1_none"

    def prepare(self, passages, question):
        return "\n\n".join(p["text"] for p in passages), None
