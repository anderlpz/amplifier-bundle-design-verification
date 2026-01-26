"""
Design verification tools for Amplifier.

Provides visual verification, layout context analysis, and design validation
capabilities for design agents.
"""

from .verification import (
    design_validate,
    layout_context,
    parse_spec_from_markdown,
    visual_verify,
)

__all__ = [
    "visual_verify",
    "layout_context",
    "design_validate",
    "parse_spec_from_markdown",
]

__version__ = "1.0.0"
