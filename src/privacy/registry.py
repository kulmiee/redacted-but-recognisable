# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""The mode switch (project plan step 5.8): one place that turns a key like 'mode3' into a privacy mode class.

Classes are imported only when asked for, so loading Mode 1 never loads Presidio, and an unfinished Mode 4
cannot break the other modes.
"""
import importlib

MODE_CLASSES = {
    "mode1": ("src.privacy.mode1_none", "NoProtection"),
    "mode2": ("src.privacy.mode2_masking", "MaskingMode"),
    "mode3": ("src.privacy.mode3_substitution", "SubstitutionMode"),
    "mode4": ("src.privacy.mode4_minimisation", "MinimisationMode"),
}


def get_mode_class(key):
    """Return the class for 'mode1'..'mode4'; raises KeyError for anything else."""
    module_name, class_name = MODE_CLASSES[key]
    return getattr(importlib.import_module(module_name), class_name)
