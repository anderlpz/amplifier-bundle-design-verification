# Design Validation Workflow

## The Problem This Solves

**"The chef cooking blindfolded"** - Design agents make CSS changes without seeing rendered output, causing circular fix loops that destroy trust, momentum, and inspiration.

**Real impact:**
- 7 commits over 2 days on same components
- Each commit tries to fix previous one's issues
- Introduces new problems instead
- User becomes QA tester instead of creative director
- Loss of trust and momentum

**Root cause:** Agents work at code level only. They read CSS properties, modify values, explain changes - but never SEE the page.

**Missing step:** Visual verification between code changes and presenting to user.

---

## The Solution: Verify Before Presenting

Agents now verify visually BEFORE presenting to users:

```
Read code → Modify → Verify screenshots → Validate against spec → Present with evidence
```

Instead of:

```
Read code → Modify → Say "fixed!" → User rebuilds → Broken → Loop
```

---

## The Workflow

### Phase 1: Specification First

Before any code changes:

1. **Write specification document**
   - Component name and purpose
   - Design criteria (alignment, sizing, hierarchy, etc.)
   - Pass conditions for each criterion
   - Blocking criteria that prevent approval

2. **Review with user**
   - User approves spec BEFORE implementation
   - Catches logical errors before code
   - Establishes clear success metrics

### Phase 2: Implementation + Verification Loop

Once spec is approved, design-validator agent:

1. **Delegate implementation** to component-designer
   - Provides spec as context
   - Designer makes CSS changes

2. **Run visual-verify**
   - Capture screenshot of implementation
   - Compare to baseline if exists
   - LLM analyzes alignment, hierarchy

3. **Run layout-context**
   - Extract computed layout values
   - Analyze parent/sibling relationships
   - Generate warnings about misalignment

4. **Run design-validate**
   - Check each spec criterion
   - Collect evidence (screenshots + layout data)
   - Generate PASS/FAIL verdict

5. **IF FAIL: Loop with designer**
   - Provide specific feedback
   - Designer makes adjustments
   - Re-verify (goto step 2)
   - **User never sees broken attempts**

6. **IF PASS: Package evidence**
   - Screenshots showing result
   - Layout analysis proving alignment
   - Validation report with all criteria
   - Ready for user approval

### Phase 3: User Approval

Present to user with evidence package:

- "Validation PASSED ✓"
- Screenshot showing centered cards
- Layout analysis confirming alignment
- All criteria met
- Ready to commit?

User sees working solution on first presentation.

---

## Tools Used

### visual-verify
**Gives agents EYES** - Screenshot capture and comparison

- Captures before/after screenshots
- Generates pixel diff highlighting changes
- LLM-powered semantic analysis
- Returns observations + metrics + verdict

**Example:**
```python
result = await visual_verify(
    url="http://localhost:5173",
    selector=".start-recents"
)

# Returns:
# - verdict: PASS/FAIL
# - screenshots: before, after, diff
# - observations: ["Element alignment: centered on viewport"]
# - metrics: pixel diff percentage
```

### layout-context
**Gives agents CONTEXT** - Computed layout extraction

- Extracts actual rendered values (not authored CSS)
- Reports parent/sibling relationships
- Identifies alignment issues proactively
- Generates warnings about width mismatches

**Example:**
```python
result = await layout_context(
    url="http://localhost:5173",
    selector=".start-recents",
    include_siblings=True
)

# Returns:
# - element: computed styles + bounding box
# - parents: parent chain with layout info
# - siblings: adjacent elements
# - warnings: ["Element left doesn't align with sibling left - 60px offset"]
# - recommendations: ["To align with sibling: set max-width to 800px"]
```

### design-validate
**Gives agents PROOF** - Systematic checklist validation

- Validates against specification criteria
- Combines screenshots + layout data for evidence
- Clear PASS/FAIL on each criterion
- Identifies blockers that prevent approval

**Example:**
```python
spec = {
    "component": "Recent Cards",
    "criteria": [
        {
            "id": "alignment",
            "name": "Centered Alignment",
            "validation_method": "layout_context",
            "pass_condition": "centered on viewport"
        }
    ],
    "blocking_criteria": ["alignment"]
}

result = await design_validate(
    url="http://localhost:5173",
    selector=".start-recents",
    spec=spec
)

# Returns:
# - verdict: PASS/FAIL/PARTIAL
# - score: 1/1 criteria passed
# - criteria_results: detailed results per criterion
# - blockers: [] (none if passing)
# - recommendations: []
# - summary: "All 1 criteria pass. Design meets specification."
```

---

## Success Metrics

We know this is working when:

✅ **Circular fix loops eliminated** - One-shot fixes instead of 7-iteration loops  
✅ **Evidence-based approvals** - Users see screenshots, not just promises  
✅ **User trust restored** - "When agents say it works, it works"  
✅ **Faster iteration** - Validation happens between agents, not with user  
✅ **Clear specifications** - Every design change starts with approved spec  
✅ **Momentum maintained** - No frustration from repeated broken attempts

---

## Anti-Patterns to Avoid

❌ **Implementing without spec** - Leads to "is this what you wanted?" loops  
❌ **Presenting without verification** - Back to circular fix loops  
❌ **Trusting CSS values alone** - Computed layout often differs from authored  
❌ **Ignoring sibling alignment** - Visual misalignment not caught until user sees it  
❌ **Skipping validation tools** - "I think it works" is not evidence

---

## Remember

> **"A chef cooking blindfolded can follow recipes (modify CSS) but can't taste the food (see rendered output)."**

This workflow gives agents the ability to taste what they cook before serving it to users.

The user's time is their most valuable resource. When they're trying to express their creative vision, we can't have them mired in small revisions.

**Verify before presenting. Every. Single. Time.**
