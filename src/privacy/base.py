# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Common shape for all four privacy modes.

  prepare(passages, question) -> (text_to_send, restore_info)   runs on the laptop, BEFORE the cloud
  restore(answer, restore_info) -> answer                       runs on the laptop, AFTER the cloud

restore_info never leaves the laptop (in Mode 3 it holds the swap table).

A session is one person's questions in a row. The runner calls start_session() before the first question and
end_session() after the last, so a mode that keeps state across questions (Mode 3's swap table) can reset it.
"""


class PrivacyMode:
    name = "base"

    def prepare(self, passages, question):
        raise NotImplementedError

    def restore(self, answer, restore_info):
        return answer

    def start_session(self, session_id):
        """Called before a person's first question. Modes without session state do nothing."""

    def end_session(self):
        """Called after a person's last question. Modes with session state discard it here."""
