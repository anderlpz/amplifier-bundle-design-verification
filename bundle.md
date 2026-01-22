---
bundle:
  name: design-verification
  version: 1.0.0
  description: Visual verification tools that give design agents eyes to see what they built

includes:
  - bundle: git+https://github.com/microsoft/amplifier-foundation@main

tools:
  - name: visual-verify
    module: design-verification.tools.verification
    function: visual_verify
    description: Capture screenshots and compare against baseline to verify visual changes

  - name: layout-context
    module: design-verification.tools.verification
    function: layout_context
    description: Extract computed layout information invisible when reading CSS alone

  - name: design-validate
    module: design-verification.tools.verification
    function: design_validate
    description: Systematically validate design against specification criteria with evidence

agents:
  design-validator:
    path: design-verification:agents/design-validator.md
---

# Design Verification

> **"The chef must taste before serving."**

Visual verification tools that prevent circular fix loops by letting design agents **see what they built** before presenting to users.

## The Problem

Design agents work blind - they modify CSS but can't see rendered output. This causes:
- 7-iteration fix loops over 2 days
- Users become QA testers instead of creative directors
- Loss of trust and momentum
- Broken promises: "I think it's fixed" ≠ evidence

**Root cause:** Agents work at code level only. They read properties, modify values, explain changes - but never SEE the page.

## The Solution

Three tools that give agents **eyes**:

### 1. visual-verify
**See what you built** - Screenshot capture and comparison

```python
result = await visual_verify(
    url="http://localhost:5173",
    selector=".start-recents"
)
# Returns: verdict, screenshots, observations, metrics
```

### 2. layout-context
**Understand layout relationships** - Computed styles extraction

```python
result = await layout_context(
    url="http://localhost:5173",
    selector=".start-recents",
    include_siblings=True
)
# Returns: element data, parents, siblings, warnings, recommendations
```

### 3. design-validate
**Prove it meets specs** - Systematic validation against criteria

```python
spec = parse_spec_from_markdown("./COMPONENT_SPEC.md")
result = await design_validate(
    url="http://localhost:5173",
    selector=".start-recents",
    spec=spec
)
# Returns: verdict, score, blockers, recommendations
```

## The Workflow

```
1. Write specification with criteria
2. Delegate to design-validator agent
3. Agent verifies visually and validates
4. Only presents when passing
```

**Before:** User rebuilds 7 times, sees broken attempts  
**After:** User sees working solution on first presentation

## Agent

**design-validator** - Orchestrates verification workflow

- Delegates implementation to component-designer
- Runs visual-verify (screenshots)
- Runs layout-context (alignment analysis)
- Runs design-validate (spec compliance)
- Loops until PASS
- Presents evidence package to user

## Requirements

```bash
pip install playwright pillow numpy pyyaml
playwright install chromium
```

## Usage

### In a Session

```
"Use design-validator to verify the Recent Cards component"
```

### Direct Tool Usage

```python
from design_verification.tools import visual_verify

result = await visual_verify(
    url="http://localhost:5173",
    selector=".component"
)

if result['verdict'] == 'PASS':
    print(f"✓ {result['observations']}")
```

## Impact

✅ **Eliminates circular loops** - One-shot fixes instead of 7-iteration loops  
✅ **Evidence-based approvals** - Screenshots, not promises  
✅ **Restores trust** - "When agents say it works, it works"  
✅ **Maintains momentum** - No frustration from repeated broken attempts

---

@design-verification:context/validation-workflow.md

---

@foundation:context/shared/common-agent-base.md
