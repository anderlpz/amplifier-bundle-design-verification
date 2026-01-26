"""
Design verification tools for visual validation and layout context analysis.

These tools give design agents the ability to:
1. See what they built (visual-verify)
2. Understand layout relationships (layout-context)
3. Prove work meets specifications (design-validate)
"""

import asyncio
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from playwright.async_api import async_playwright

    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False

try:
    from PIL import Image, ImageChops, ImageDraw
    import numpy as np

    PILLOW_AVAILABLE = True
except ImportError:
    PILLOW_AVAILABLE = False

try:
    import yaml

    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False


# ============================================================================
# VISUAL-VERIFY: Screenshot capture and comparison
# ============================================================================


async def visual_verify(
    url: str,
    selector: str,
    baseline_path: Optional[str] = None,
    viewport: dict = None,
    wait_for: str = "networkidle",
    full_page: bool = False,
    threshold: float = 0.1,
) -> dict:
    """
    Capture screenshot and compare against baseline to verify visual changes.

    Args:
        url: URL to capture (e.g., "http://localhost:5173")
        selector: CSS selector to focus on
        baseline_path: Path to baseline screenshot (if exists)
        viewport: Viewport size dict (default: 1920x1080)
        wait_for: Wait strategy ("networkidle", "load", "domcontentloaded")
        full_page: Capture full page or just viewport
        threshold: Pixel diff threshold (0.0-1.0, anti-aliasing tolerance)

    Returns:
        dict with verdict, screenshots, diff image, observations, metrics

    Example:
        result = await visual_verify(
            url="http://localhost:5173",
            selector=".start-recents",
            baseline_path="./baseline.png"
        )

        if result['verdict'] == 'FAIL':
            print(f"Changes detected: {result['observations']}")
    """
    if not PLAYWRIGHT_AVAILABLE:
        return {
            "verdict": "ERROR",
            "error": "Playwright not installed. Run: pip install playwright && playwright install chromium",
            "observations": [],
        }

    if viewport is None:
        viewport = {"width": 1920, "height": 1080}

    # Create screenshots directory
    screenshots_dir = Path("./screenshots")
    screenshots_dir.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    try:
        async with async_playwright() as p:
            # Launch browser
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport=viewport)

            # Navigate and wait for stability
            await page.goto(url, wait_until=wait_for, timeout=30000)
            await page.wait_for_selector(selector, timeout=5000)

            # Additional settling time for animations
            await asyncio.sleep(0.5)

            # Capture screenshot
            element = page.locator(selector)
            screenshot_path = screenshots_dir / f"{timestamp}_current.png"

            if full_page:
                await element.screenshot(path=str(screenshot_path), full_page=True)
            else:
                await element.screenshot(path=str(screenshot_path))

            # Extract layout information
            layout_info = await _extract_layout_info(page, selector)

            await browser.close()

        # If baseline exists, compare
        diff_result = None
        if baseline_path and os.path.exists(baseline_path):
            if PILLOW_AVAILABLE:
                diff_result = _compare_screenshots(
                    baseline_path, str(screenshot_path), threshold
                )
            else:
                diff_result = {
                    "error": "Pillow not installed. Run: pip install pillow",
                    "percentage": 0,
                }
        elif baseline_path:
            # Save as baseline if path provided but doesn't exist
            import shutil

            shutil.copy(str(screenshot_path), baseline_path)

        # Generate observations (simplified without LLM for now)
        observations = _generate_observations(layout_info, diff_result)

        # Generate verdict
        verdict = "PASS"
        if diff_result and diff_result.get("percentage", 0) > 5.0:
            verdict = "FAIL"

        return {
            "verdict": verdict,
            "before_screenshot": baseline_path
            if baseline_path and os.path.exists(baseline_path)
            else None,
            "after_screenshot": str(screenshot_path),
            "diff_screenshot": diff_result.get("path") if diff_result else None,
            "observations": observations,
            "metrics": diff_result.get("metrics", {}) if diff_result else {},
            "alignment_analysis": layout_info.get("alignment", {}),
            "hierarchy_analysis": layout_info.get("hierarchy", {}),
        }

    except Exception as e:
        return {
            "verdict": "ERROR",
            "error": str(e),
            "suggestion": "Check that URL is accessible and selector exists",
            "observations": [],
        }


def _compare_screenshots(
    baseline_path: str, current_path: str, threshold: float = 0.1
) -> dict:
    """Generate pixel diff between two screenshots."""
    if not PILLOW_AVAILABLE:
        return {"error": "Pillow not installed", "percentage": 0}

    try:
        # Load images
        baseline = Image.open(baseline_path).convert("RGB")
        current = Image.open(current_path).convert("RGB")

        # Ensure same size
        if baseline.size != current.size:
            current = current.resize(baseline.size)

        # Create diff
        diff = ImageChops.difference(baseline, current)
        diff_array = np.array(diff)

        # Calculate percentage
        total_pixels = diff_array.size
        changed_pixels = np.count_nonzero(diff_array > threshold * 255)
        diff_percentage = (changed_pixels / total_pixels) * 100

        # Highlight differences in red
        diff_highlighted = baseline.copy()
        diff_draw = ImageDraw.Draw(diff_highlighted, "RGBA")

        # Create mask for changed pixels
        height, width = diff_array.shape[:2]
        for y in range(height):
            for x in range(width):
                if np.any(diff_array[y, x] > threshold * 255):
                    diff_draw.point((x, y), fill=(255, 0, 0, 128))

        # Save diff image
        diff_path = current_path.replace(".png", "_diff.png")
        diff_highlighted.save(diff_path)

        return {
            "path": diff_path,
            "percentage": diff_percentage,
            "metrics": {
                "total_pixels": int(total_pixels),
                "changed_pixels": int(changed_pixels),
                "threshold": threshold,
            },
        }
    except Exception as e:
        return {"error": f"Failed to compare screenshots: {str(e)}", "percentage": 0}


async def _extract_layout_info(page, selector: str) -> dict:
    """Extract layout information for semantic analysis."""
    try:
        layout_data = await page.evaluate(
            """
            (selector) => {
                const element = document.querySelector(selector);
                if (!element) return null;
                
                const rect = element.getBoundingClientRect();
                const computed = getComputedStyle(element);
                const parent = element.parentElement;
                const parentRect = parent ? parent.getBoundingClientRect() : null;
                
                return {
                    element: {
                        width: rect.width,
                        height: rect.height,
                        left: rect.left,
                        top: rect.top,
                        display: computed.display,
                        position: computed.position,
                        textAlign: computed.textAlign
                    },
                    parent: parentRect ? {
                        width: parentRect.width,
                        height: parentRect.height,
                        left: parentRect.left,
                        display: getComputedStyle(parent).display
                    } : null,
                    viewport: {
                        width: window.innerWidth,
                        height: window.innerHeight
                    }
                };
            }
        """,
            selector,
        )

        if not layout_data:
            return {}

        # Analyze alignment
        alignment = _analyze_alignment(layout_data)

        return {"raw": layout_data, "alignment": alignment, "hierarchy": {}}
    except Exception as e:
        return {"error": str(e)}


def _analyze_alignment(layout_data: dict) -> dict:
    """Determine alignment relative to viewport and parent."""
    if not layout_data or "element" not in layout_data:
        return {}

    elem = layout_data["element"]
    viewport = layout_data["viewport"]

    # Horizontal alignment
    elem_center = elem["left"] + (elem["width"] / 2)
    viewport_center = viewport["width"] / 2

    if abs(elem_center - viewport_center) < 10:
        horizontal = "centered on viewport"
        centering = "centered on page"
    elif elem["left"] < 50:
        horizontal = "left-aligned"
        centering = "not centered"
    else:
        horizontal = f"offset {int(elem['left'])}px from left"
        centering = "not centered"

    return {
        "horizontal": horizontal,
        "vertical": "flows naturally",
        "centering": centering,
    }


def _generate_observations(layout_info: dict, diff_result: Optional[dict]) -> list:
    """Generate observations from layout and diff data."""
    observations = []

    if layout_info and "alignment" in layout_info:
        alignment = layout_info["alignment"]
        observations.append(
            f"Element alignment: {alignment.get('horizontal', 'unknown')}"
        )

        if alignment.get("centering") == "not centered":
            observations.append("Element is not centered on page")

    if diff_result and diff_result.get("percentage", 0) > 5:
        observations.append(
            f"Visual changes detected: {diff_result['percentage']:.1f}% of pixels changed"
        )

    return observations if observations else ["No significant issues detected"]


# ============================================================================
# LAYOUT-CONTEXT: Computed layout extraction and analysis
# ============================================================================


async def layout_context(
    url: str,
    selector: str,
    include_parents: int = 2,
    include_siblings: bool = True,
    include_children: bool = False,
) -> dict:
    """
    Extract computed layout information that's invisible when reading CSS alone.

    Args:
        url: URL to analyze
        selector: CSS selector to focus on
        include_parents: How many parent levels to traverse
        include_siblings: Include adjacent siblings
        include_children: Include direct children

    Returns:
        dict with element info, parents, siblings, warnings, recommendations

    Example:
        result = await layout_context(
            url="http://localhost:5173",
            selector=".start-recents",
            include_siblings=True
        )

        if result['warnings']:
            print(f"Layout issues: {result['warnings']}")
            print(f"Recommendations: {result['recommendations']}")
    """
    if not PLAYWRIGHT_AVAILABLE:
        return {
            "error": "Playwright not installed. Run: pip install playwright && playwright install chromium",
            "warnings": [],
            "recommendations": [],
        }

    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page(viewport={"width": 1920, "height": 1080})

            await page.goto(url, wait_until="networkidle", timeout=30000)
            await page.wait_for_selector(selector, timeout=5000)

            # Extract element info
            element_info = await _extract_element_info(page, selector)

            # Extract parent chain
            parents = []
            if include_parents > 0:
                parents = await _extract_parents(page, selector, levels=include_parents)

            # Extract siblings
            siblings = []
            if include_siblings:
                siblings = await _extract_siblings(page, selector)

            # Extract children
            children = []
            if include_children:
                children = await _extract_children(page, selector)

            # Get viewport dimensions
            viewport = await page.evaluate(
                "() => ({ width: window.innerWidth, height: window.innerHeight })"
            )

            await browser.close()

        # Analyze layout relationships
        warnings = _generate_warnings(element_info, parents, siblings, viewport)
        recommendations = _generate_recommendations(
            element_info, parents, siblings, viewport
        )
        alignment_report = _analyze_alignment_report(
            element_info, parents, siblings, viewport
        )

        return {
            "element": element_info,
            "parents": parents,
            "siblings": siblings,
            "children": children,
            "viewport": viewport,
            "warnings": warnings,
            "recommendations": recommendations,
            "alignment_report": alignment_report,
        }

    except Exception as e:
        return {
            "error": str(e),
            "suggestion": "Check that URL is accessible and selector exists",
            "warnings": [],
            "recommendations": [],
        }


async def _extract_element_info(page, selector: str) -> dict:
    """Extract complete computed styles and bounding box."""
    info = await page.evaluate(
        """
        (selector) => {
            const element = document.querySelector(selector);
            if (!element) return null;
            
            const computed = getComputedStyle(element);
            const rect = element.getBoundingClientRect();
            
            return {
                selector: selector,
                computed: {
                    width: computed.width,
                    height: computed.height,
                    display: computed.display,
                    position: computed.position,
                    margin: computed.margin,
                    padding: computed.padding,
                    textAlign: computed.textAlign,
                    maxWidth: computed.maxWidth,
                    minWidth: computed.minWidth,
                    boxSizing: computed.boxSizing,
                    flexDirection: computed.flexDirection,
                    alignItems: computed.alignItems,
                    justifyContent: computed.justifyContent,
                    gridTemplateColumns: computed.gridTemplateColumns,
                    gap: computed.gap
                },
                bounding_box: {
                    width: rect.width,
                    height: rect.height,
                    left: rect.left,
                    top: rect.top,
                    right: rect.right,
                    bottom: rect.bottom
                }
            };
        }
    """,
        selector,
    )

    return info if info else {}


async def _extract_parents(page, selector: str, levels: int = 2) -> list:
    """Extract parent chain up to N levels."""
    parents = await page.evaluate(
        """
        (selector, levels) => {
            let element = document.querySelector(selector);
            if (!element) return [];
            
            const parents = [];
            let current = element.parentElement;
            let level = 1;
            
            while (current && level <= levels) {
                const computed = getComputedStyle(current);
                const rect = current.getBoundingClientRect();
                
                let parentSelector = current.className 
                    ? '.' + current.className.split(' ')[0]
                    : current.tagName.toLowerCase();
                
                parents.push({
                    level: level,
                    selector: parentSelector,
                    tag: current.tagName.toLowerCase(),
                    computed: {
                        width: computed.width,
                        maxWidth: computed.maxWidth,
                        display: computed.display,
                        flexDirection: computed.flexDirection,
                        alignItems: computed.alignItems,
                        justifyContent: computed.justifyContent,
                        position: computed.position
                    },
                    bounding_box: {
                        width: rect.width,
                        left: rect.left,
                        right: rect.right
                    }
                });
                
                current = current.parentElement;
                level++;
            }
            
            return parents;
        }
    """,
        selector,
        levels,
    )

    return parents


async def _extract_siblings(page, selector: str) -> list:
    """Extract immediately adjacent siblings (before and after)."""
    siblings = await page.evaluate(
        """
        (selector) => {
            const element = document.querySelector(selector);
            if (!element) return [];
            
            const siblings = [];
            
            // Previous sibling
            let prev = element.previousElementSibling;
            if (prev) {
                const computed = getComputedStyle(prev);
                const rect = prev.getBoundingClientRect();
                
                let siblingSelector = prev.className 
                    ? '.' + prev.className.split(' ')[0]
                    : prev.tagName.toLowerCase();
                
                siblings.push({
                    position: 'before',
                    selector: siblingSelector,
                    tag: prev.tagName.toLowerCase(),
                    computed: {
                        width: computed.width,
                        maxWidth: computed.maxWidth,
                        display: computed.display
                    },
                    bounding_box: {
                        width: rect.width,
                        left: rect.left,
                        right: rect.right,
                        bottom: rect.bottom
                    }
                });
            }
            
            // Next sibling
            let next = element.nextElementSibling;
            if (next) {
                const computed = getComputedStyle(next);
                const rect = next.getBoundingClientRect();
                
                let siblingSelector = next.className 
                    ? '.' + next.className.split(' ')[0]
                    : next.tagName.toLowerCase();
                
                siblings.push({
                    position: 'after',
                    selector: siblingSelector,
                    tag: next.tagName.toLowerCase(),
                    computed: {
                        width: computed.width,
                        maxWidth: computed.maxWidth,
                        display: computed.display
                    },
                    bounding_box: {
                        width: rect.width,
                        left: rect.left,
                        right: rect.right,
                        top: rect.top
                    }
                });
            }
            
            return siblings;
        }
    """,
        selector,
    )

    return siblings


async def _extract_children(page, selector: str) -> list:
    """Extract direct children."""
    children = await page.evaluate(
        """
        (selector) => {
            const element = document.querySelector(selector);
            if (!element) return [];
            
            const children = [];
            const childElements = element.children;
            
            for (let i = 0; i < childElements.length; i++) {
                const child = childElements[i];
                const computed = getComputedStyle(child);
                const rect = child.getBoundingClientRect();
                
                let childSelector = child.className 
                    ? '.' + child.className.split(' ')[0]
                    : child.tagName.toLowerCase();
                
                children.push({
                    selector: childSelector,
                    tag: child.tagName.toLowerCase(),
                    computed: {
                        width: computed.width,
                        height: computed.height,
                        display: computed.display
                    },
                    bounding_box: {
                        width: rect.width,
                        height: rect.height,
                        left: rect.left,
                        top: rect.top
                    }
                });
            }
            
            return children;
        }
    """,
        selector,
    )

    return children


def _generate_warnings(
    element: dict, parents: list, siblings: list, viewport: dict
) -> list:
    """Generate warnings about potential layout issues."""
    warnings = []

    if not element or "bounding_box" not in element:
        return warnings

    element_width = element["bounding_box"]["width"]
    element_left = element["bounding_box"]["left"]

    # Check sibling width mismatch
    for sibling in siblings:
        if sibling["position"] == "before":
            sibling_width = sibling["bounding_box"]["width"]
            sibling_left = sibling["bounding_box"]["left"]

            if abs(element_width - sibling_width) > 50:
                warnings.append(
                    f"Element width ({element_width:.0f}px) differs from sibling above ({sibling_width:.0f}px)"
                )

            if abs(element_left - sibling_left) > 10:
                offset = abs(element_left - sibling_left)
                warnings.append(
                    f"Element left ({element_left:.0f}px) doesn't align with sibling left ({sibling_left:.0f}px) - {offset:.0f}px offset"
                )

    # Check parent centering conflicts
    if parents:
        parent = parents[0]
        if parent.get("computed", {}).get("alignItems") == "center":
            if (
                siblings
                and abs(element_width - siblings[0]["bounding_box"]["width"]) > 50
            ):
                warnings.append(
                    "Parent has align-items: center, but children have different widths"
                )

    # Check viewport centering
    viewport_center = viewport["width"] / 2
    element_center = element_left + (element_width / 2)

    if abs(element_center - viewport_center) > 100:
        warnings.append(
            f"Element not centered on viewport (off by {abs(element_center - viewport_center):.0f}px)"
        )

    return warnings


def _generate_recommendations(
    element: dict, parents: list, siblings: list, viewport: dict
) -> list:
    """Generate actionable recommendations to fix issues."""
    recommendations = []

    if not element or "bounding_box" not in element:
        return recommendations

    element_width = element["bounding_box"]["width"]
    element_left = element["bounding_box"]["left"]

    # Alignment recommendations
    if siblings:
        sibling = siblings[0] if siblings[0]["position"] == "before" else None
        if sibling:
            sibling_width = sibling["bounding_box"]["width"]
            sibling_left = sibling["bounding_box"]["left"]

            if abs(element_width - sibling_width) > 50:
                recommendations.append(
                    f"To align with sibling: set max-width to {sibling_width:.0f}px"
                )

            if abs(element_left - sibling_left) > 10:
                recommendations.append("To center independently: add margin: 0 auto")
                recommendations.append(
                    f"Current alignment: left edge at {element_left:.0f}px, sibling at {sibling_left:.0f}px ({abs(element_left - sibling_left):.0f}px offset)"
                )

    return recommendations


def _analyze_alignment_report(
    element: dict, parents: list, siblings: list, viewport: dict
) -> dict:
    """Deep analysis of alignment strategy and visual effect."""
    if not element or "bounding_box" not in element:
        return {}

    element_width = element["bounding_box"]["width"]
    element_left = element["bounding_box"]["left"]
    viewport_center = viewport["width"] / 2
    element_center = element_left + (element_width / 2)

    # Determine horizontal alignment strategy
    if abs(element_center - viewport_center) < 10:
        strategy = "centered on viewport"
        visual_effect = "Element appears centered on page"
        expected = "centered on page"
        actual = "centered on page"
    elif parents and parents[0].get("computed", {}).get("alignItems") == "center":
        strategy = "parent flex centering"

        if siblings and abs(element_width - siblings[0]["bounding_box"]["width"]) > 50:
            sibling_left = siblings[0]["bounding_box"]["left"]
            visual_effect = "Element appears left-shifted relative to sibling"
            expected = "aligned with sibling or independently centered"
            actual = (
                f"offset {abs(element_left - sibling_left):.0f}px left from sibling"
            )
        else:
            visual_effect = "Element centered by parent flex"
            expected = "centered"
            actual = "centered"
    else:
        strategy = "left-aligned (default flow)"
        visual_effect = "Element follows default left alignment"
        expected = "depends on design intent"
        actual = f"left edge at {element_left:.0f}px"

    return {
        "horizontal": {
            "strategy": strategy,
            "visual_effect": visual_effect,
            "expected": expected,
            "actual": actual,
        },
        "vertical": {
            "strategy": "normal flow",
            "visual_effect": "stacks below sibling",
        },
    }


# ============================================================================
# DESIGN-VALIDATE: Systematic validation against specifications
# ============================================================================


async def design_validate(
    url: str, selector: str, spec: dict, capture_evidence: bool = True
) -> dict:
    """
    Validate design against specification criteria with evidence.

    Args:
        url: URL to validate
        selector: CSS selector to focus on
        spec: Design specification with criteria
        capture_evidence: Whether to capture screenshots

    Returns:
        dict with verdict, score, criteria results, blockers, recommendations
    """
    # Capture baseline evidence
    visual_result = None
    layout_result = None

    if capture_evidence:
        try:
            visual_result = await visual_verify(url, selector)
        except Exception as e:
            visual_result = {"error": str(e)}

        try:
            layout_result = await layout_context(url, selector, include_siblings=True)
        except Exception as e:
            layout_result = {"error": str(e)}

    # Validate each criterion
    criteria_results = []

    for criterion in spec.get("criteria", []):
        result = await _validate_criterion(
            criterion=criterion,
            url=url,
            selector=selector,
            visual_result=visual_result,
            layout_result=layout_result,
        )
        criteria_results.append(result)

    # Calculate score
    passed = sum(1 for r in criteria_results if r["result"] == "PASS")
    total = len(criteria_results)
    pass_rate = passed / total if total > 0 else 0

    # Identify blockers
    blocking_ids = spec.get("blocking_criteria", [])
    blockers = []

    for result in criteria_results:
        if result["id"] in blocking_ids and result["result"] == "FAIL":
            blockers.append(
                {
                    "criterion": result["id"],
                    "issue": result["actual"],
                    "impact": _analyze_impact(result),
                }
            )

    # Generate recommendations
    recommendations = _generate_validation_recommendations(
        criteria_results, layout_result
    )

    # Overall verdict
    if blockers:
        verdict = "FAIL"
    elif pass_rate == 1.0:
        verdict = "PASS"
    else:
        verdict = "PARTIAL"

    # Create summary
    summary = _create_summary(criteria_results, blockers, verdict)

    return {
        "verdict": verdict,
        "score": passed,
        "total": total,
        "pass_rate": pass_rate,
        "criteria_results": criteria_results,
        "blockers": blockers,
        "recommendations": recommendations,
        "summary": summary,
    }


async def _validate_criterion(
    criterion: dict,
    url: str,
    selector: str,
    visual_result: Optional[dict],
    layout_result: Optional[dict],
) -> dict:
    """Validate a single criterion."""
    method = criterion.get("validation_method", "visual_inspection")

    if method == "layout_context":
        result = _validate_via_layout(criterion, layout_result)
    elif method == "visual_inspection":
        result = _validate_via_visual(criterion, visual_result)
    else:
        result = {
            "status": "UNKNOWN",
            "actual": "Unknown validation method",
            "evidence": {},
        }

    return {
        "id": criterion["id"],
        "name": criterion["name"],
        "priority": criterion.get("priority", "medium"),
        "result": result["status"],
        "expected": criterion.get("description", ""),
        "actual": result["actual"],
        "evidence": result["evidence"],
        "blocking": criterion["id"] in criterion.get("blocking_criteria", []),
    }


def _validate_via_layout(criterion: dict, layout_result: Optional[dict]) -> dict:
    """Validate using layout context data."""
    if not layout_result or "error" in layout_result:
        return {
            "status": "ERROR",
            "actual": "Could not extract layout data",
            "evidence": {},
        }

    condition = criterion.get("pass_condition", "")

    # Check alignment
    if "centered" in condition.lower():
        alignment = layout_result.get("alignment_report", {}).get("horizontal", {})

        if "centered" in alignment.get("strategy", ""):
            return {
                "status": "PASS",
                "actual": alignment.get("visual_effect", "Element centered"),
                "evidence": {"layout_data": layout_result.get("element", {})},
            }
        else:
            return {
                "status": "FAIL",
                "actual": alignment.get("actual", "Element not centered"),
                "evidence": {
                    "layout_data": layout_result.get("element", {}),
                    "warnings": layout_result.get("warnings", []),
                },
            }

    # Check alignment with sibling
    if "sibling" in condition.lower():
        warnings = layout_result.get("warnings", [])

        if any("align" in w.lower() for w in warnings):
            return {
                "status": "FAIL",
                "actual": f"Misaligned: {warnings[0] if warnings else 'Unknown issue'}",
                "evidence": {"warnings": warnings},
            }
        else:
            return {
                "status": "PASS",
                "actual": "Aligned with sibling",
                "evidence": {"layout_data": layout_result},
            }

    # Default
    return {
        "status": "UNKNOWN",
        "actual": "Could not determine from layout data",
        "evidence": {},
    }


def _validate_via_visual(criterion: dict, visual_result: Optional[dict]) -> dict:
    """Validate using visual inspection (simplified without LLM)."""
    if not visual_result or "error" in visual_result:
        return {
            "status": "ERROR",
            "actual": "Could not capture screenshot",
            "evidence": {},
        }

    # Simplified validation based on observations
    observations = visual_result.get("observations", [])

    # For now, pass if no significant issues detected
    if any("issue" in obs.lower() or "problem" in obs.lower() for obs in observations):
        return {
            "status": "FAIL",
            "actual": observations[0] if observations else "Visual issues detected",
            "evidence": {"screenshot": visual_result.get("after_screenshot")},
        }
    else:
        return {
            "status": "PASS",
            "actual": "No visual issues detected",
            "evidence": {"screenshot": visual_result.get("after_screenshot")},
        }


def _analyze_impact(criterion_result: dict) -> str:
    """Analyze the user impact of a failed criterion."""
    impact_map = {
        "alignment": "Misaligned elements create perception of poor quality and reduce trust",
        "uniform_sizing": "Inconsistent sizing creates visual chaos and reduces scannability",
        "hierarchy": "Poor hierarchy makes it hard to identify important information",
        "glanceability": "Visual noise reduces ability to quickly scan and find information",
    }

    return impact_map.get(
        criterion_result["id"], "Reduces overall design quality and user experience"
    )


def _generate_validation_recommendations(
    criteria_results: list, layout_result: Optional[dict]
) -> list:
    """Generate actionable recommendations based on validation results."""
    recommendations = []

    for result in criteria_results:
        if result["result"] == "FAIL":
            criterion_id = result["id"]

            if criterion_id == "alignment":
                if layout_result and layout_result.get("recommendations"):
                    recommendations.extend(layout_result["recommendations"])
                else:
                    recommendations.append(
                        "Fix alignment: ensure element is centered or aligned with siblings"
                    )

            elif "sizing" in criterion_id:
                recommendations.append(
                    "Fix card heights with min-height and flex-grow properties"
                )

            elif "hierarchy" in criterion_id:
                recommendations.append(
                    "Adjust font sizes/weights to create clear hierarchy"
                )

            elif "glance" in criterion_id:
                recommendations.append(
                    "Reduce metadata items or hide overflow in badges"
                )

    return recommendations


def _create_summary(criteria_results: list, blockers: list, verdict: str) -> str:
    """Create human-readable summary."""
    passed = sum(1 for r in criteria_results if r["result"] == "PASS")
    total = len(criteria_results)

    if verdict == "PASS":
        return f"All {total} criteria pass. Design meets specification."

    elif verdict == "FAIL":
        blocker_names = [b["criterion"] for b in blockers]
        return f"{passed} of {total} criteria pass. {len(blockers)} blocking issues prevent approval: {', '.join(blocker_names)}."

    else:  # PARTIAL
        return f"{passed} of {total} criteria pass. No blocking issues, but some improvements recommended."


# ============================================================================
# Utility Functions
# ============================================================================


def parse_spec_from_markdown(filepath: str) -> dict:
    """
    Parse specification from markdown file with YAML frontmatter.
    """
    if not YAML_AVAILABLE:
        raise ImportError("PyYAML not installed. Run: pip install pyyaml")

    with open(filepath, "r") as f:
        content = f.read()

    # Extract frontmatter
    if content.startswith("---"):
        parts = content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])
        markdown = parts[2]
    else:
        frontmatter = {}
        markdown = content

    # Parse criteria from markdown
    criteria = []
    sections = re.split(r"###\s+(.+?)\s+\((\w+)\)", markdown)

    for i in range(1, len(sections), 3):
        name = sections[i].strip()
        priority = sections[i + 1].strip().lower()
        body = sections[i + 2].strip()

        # Extract fields
        description = _extract_field(body, "Description")
        pass_condition = _extract_field(body, "Pass Condition")
        validation_method = _extract_field(body, "Validation Method")

        criteria.append(
            {
                "id": name.lower().replace(" ", "_"),
                "name": name,
                "priority": priority,
                "description": description,
                "pass_condition": pass_condition,
                "validation_method": validation_method,
            }
        )

    return {
        "component": frontmatter.get("component", "Unknown"),
        "criteria": criteria,
        "blocking_criteria": frontmatter.get("blocking_criteria", []),
    }


def _extract_field(text: str, field_name: str) -> str:
    """Extract field value from markdown text."""
    pattern = rf"\*\*{field_name}:\*\*\s*(.+?)(?=\n\*\*|\n\n|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    return match.group(1).strip() if match else ""
