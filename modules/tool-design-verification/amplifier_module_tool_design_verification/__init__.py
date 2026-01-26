"""
Design verification tools module for Amplifier.

Provides visual verification, layout context analysis, and design validation
capabilities for design agents.
"""

from .verification import design_validate, layout_context, visual_verify

__version__ = "1.0.0"
__all__ = ["visual_verify", "layout_context", "design_validate", "mount"]


def mount(coordinator, config=None):
    """
    Mount the design verification tools into the Amplifier coordinator.

    Args:
        coordinator: The Amplifier coordinator instance
        config: Optional configuration dict

    Returns:
        List of tool definitions
    """
    return [
        {
            "name": "visual-verify",
            "function": visual_verify,
            "description": "Capture screenshots and compare against baseline to verify visual changes. Takes url, selector, and optional baseline_path. Returns verdict, screenshots, observations, and metrics.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to capture (e.g., 'http://localhost:5173')",
                    },
                    "selector": {
                        "type": "string",
                        "description": "CSS selector to focus on",
                    },
                    "baseline_path": {
                        "type": "string",
                        "description": "Path to baseline screenshot (if exists)",
                    },
                    "viewport": {
                        "type": "object",
                        "description": "Viewport size dict (default: 1920x1080)",
                        "properties": {
                            "width": {"type": "integer"},
                            "height": {"type": "integer"},
                        },
                    },
                    "wait_for": {
                        "type": "string",
                        "description": "Wait strategy: 'networkidle', 'load', or 'domcontentloaded'",
                        "default": "networkidle",
                    },
                    "full_page": {
                        "type": "boolean",
                        "description": "Capture full page or just viewport",
                        "default": False,
                    },
                    "threshold": {
                        "type": "number",
                        "description": "Pixel diff threshold (0.0-1.0, anti-aliasing tolerance)",
                        "default": 0.1,
                    },
                },
                "required": ["url", "selector"],
            },
        },
        {
            "name": "layout-context",
            "function": layout_context,
            "description": "Extract computed layout information invisible when reading CSS alone. Analyzes element positioning, dimensions, spacing, and relationships with parents/siblings.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to analyze",
                    },
                    "selector": {
                        "type": "string",
                        "description": "CSS selector to focus on",
                    },
                    "include_siblings": {
                        "type": "boolean",
                        "description": "Include sibling elements in analysis",
                        "default": True,
                    },
                    "include_children": {
                        "type": "boolean",
                        "description": "Include child elements in analysis",
                        "default": False,
                    },
                    "viewport": {
                        "type": "object",
                        "description": "Viewport size dict",
                        "properties": {
                            "width": {"type": "integer"},
                            "height": {"type": "integer"},
                        },
                    },
                },
                "required": ["url", "selector"],
            },
        },
        {
            "name": "design-validate",
            "function": design_validate,
            "description": "Systematically validate design against specification criteria with evidence. Takes url, selector, and spec (dict or markdown). Returns verdict, score, blockers, and recommendations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "URL to validate",
                    },
                    "selector": {
                        "type": "string",
                        "description": "CSS selector to validate",
                    },
                    "spec": {
                        "type": "object",
                        "description": "Specification dict with criteria (or use spec_markdown)",
                    },
                    "spec_markdown": {
                        "type": "string",
                        "description": "Path to markdown file with specification",
                    },
                    "viewport": {
                        "type": "object",
                        "description": "Viewport size dict",
                        "properties": {
                            "width": {"type": "integer"},
                            "height": {"type": "integer"},
                        },
                    },
                },
                "required": ["url", "selector"],
            },
        },
    ]
