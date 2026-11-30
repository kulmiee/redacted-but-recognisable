# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 1 - no protection (baseline): passages are sent unchanged."""
from src.privacy.base import PrivacyMode


class NoProtection(PrivacyMode):
    name = "mode1_none"

    def prepare(self, passages, question):
        return "\n\n".join(p["text"] for p in passages), None
