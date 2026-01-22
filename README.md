# Design Verification Bundle

Visual verification tools for Amplifier that give design agents eyes to see what they built.

## What This Solves

**"The chef cooking blindfolded"** - Design agents modify CSS without seeing rendered output, causing circular fix loops that destroy trust and momentum.

**Real impact:**
- 7 commits over 2 days on same components
- Each commit tries to fix previous one's issues  
- User becomes QA tester instead of creative director
- Loss of trust: "I think it's fixed" ≠ evidence

**This bundle fixes it:** Agents verify visually BEFORE presenting to users.

## Tools

### visual-verify
Capture screenshots and compare against baseline

**What it does:**
- Takes screenshot of component
- Compares to baseline if exists
- Generates pixel diff highlighting changes
- Returns observations about alignment, layout, visual appearance

**Use for:** Seeing what you built, catching visual regressions

### layout-context
Extract computed layout information invisible when reading CSS

**What it does:**
- Gets actual rendered dimensions (not authored CSS)
- Analyzes parent/sibling relationships
- Generates warnings about misalignment
- Provides actionable recommendations

**Use for:** Understanding why elements don't align, debugging layout issues

### design-validate
Systematically validate against specification criteria

**What it does:**
- Checks each criterion in spec
- Combines visual + layout evidence
- Returns PASS/FAIL with blockers
- Generates validation report

**Use for:** Proving implementation meets design specification

## Agent

### design-validator
Orchestrates verification workflow with quality gates

**What it does:**
- Receives design specification
- Delegates implementation to component-designer
- Runs verification tools (visual-verify, layout-context, design-validate)
- Loops until validation passes
- Presents evidence package to user

**Use for:** End-to-end design validation workflow

## Installation

```bash
# Clone this repo
git clone https://github.com/anderlpz/amplifier-bundle-design-verification.git

# Install dependencies
cd amplifier-bundle-design-verification
uv pip install -e .

# Install Playwright browsers
playwright install chromium
```

## Usage

### As a Bundle (Recommended)

Include in your bundle:

```yaml
# In your bundle.md
includes:
  - bundle: git+https://github.com/anderlpz/amplifier-bundle-design-verification@main
```

Then use in sessions:

```
"Use design-validator to verify the Recent Cards component"
```

### Standalone Tools

```python
from design_verification.tools import visual_verify, layout_context, design_validate

# Visual verification
result = await visual_verify(
    url="http://localhost:5173",
    selector=".start-recents"
)

# Layout analysis  
layout = await layout_context(
    url="http://localhost:5173",
    selector=".start-recents",
    include_siblings=True
)

# Full validation
spec = parse_spec_from_markdown("./COMPONENT_SPEC.md")
validation = await design_validate(
    url="http://localhost:5173",
    selector=".start-recents",
    spec=spec
)
```

## Quick Start

1. **Write a spec** - Define design criteria in markdown with YAML frontmatter
2. **Start dev server** - `npm run dev` or similar
3. **Delegate to agent** - "Use design-validator with this spec"
4. **Get evidence** - Agent returns screenshots + analysis when passing

## Requirements

- Python 3.11+
- Playwright (for screenshots)
- Pillow (for image comparison)
- NumPy (for diff calculations)
- PyYAML (for spec parsing)

## Documentation

- **Workflow:** `context/validation-workflow.md` - Complete workflow explanation
- **Agent Guide:** `agents/design-validator.md` - Agent usage and examples
- **Integration Guide:** See `design-system-implementation/INTEGRATION_GUIDE.md`

## Example Workflow

```
User: "Fix the Recent Cards - they need to be centered"

You: "I'll write a specification first"
[Creates RECENT_CARDS_DESIGN_SPEC.md with criteria]

You: "Does this match your vision?"
[User approves]

You: "I'll delegate to design-validator with this spec"
[Spawns design-validator agent]

design-validator:
  - Delegates to component-designer  
  - Verifies visually (screenshots)
  - Checks layout (alignment analysis)
  - Validates against spec (all criteria)
  - Loops until PASS

You: "Validation PASSED ✓"
[Shows screenshot, layout analysis, evidence]

User: "Perfect!" [Approves on first try]
```

## Performance

- visual-verify: ~7-12 seconds
- layout-context: ~3-5 seconds
- design-validate: ~5-10 seconds
- **Total per iteration:** ~15-20 seconds

This overhead prevents circular loops that waste hours.

## Philosophy

> **The user's time is their most valuable resource. When they're trying to express their creative vision, we can't have them mired in small revisions.**

Agents verify before presenting. Every. Single. Time.

## Success Metrics

We know this is working when:

✅ Circular fix loops eliminated (7 iterations → 1-2)  
✅ Evidence-based approvals (screenshots, not promises)  
✅ User trust restored ("When agents say it works, it works")  
✅ Faster iteration (validation between agents, not with user)  
✅ Momentum maintained (no frustration from broken attempts)

## Contributing

This bundle follows Amplifier's modular design philosophy:

- Tools are self-contained and testable
- Agent orchestrates but doesn't implement
- Context files explain the "why"
- Everything composes cleanly

## License

MIT

## Author

Anderson Lopez
