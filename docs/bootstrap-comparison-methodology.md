# Bootstrap vs No-Bootstrap: Universal Comparison Methodology

> A reproducible, project-agnostic guide for measuring the impact of `/bootstrap` on any AI-assisted project.

---

## Overview

This guide provides a step-by-step methodology to run a controlled comparison between bootstrapped and non-bootstrapped AI-assisted development on **any project**. It produces quantified data across 8 dimensions that can be compiled into a report or presentation.

### What You'll Measure

| # | Dimension | Tool/Method |
|---|---|---|
| 1 | Token & context efficiency | `tiktoken` |
| 2 | Code quality | `pylint`, `radon`, `flake8` (or language equivalents) |
| 3 | Testability | Test framework + coverage tool |
| 4 | Extensibility | Identical feature addition + diff |
| 5 | New session onboarding | Fresh Claude Code session simulation |
| 6 | Bug surface | Manual audit checklist |
| 7 | Security | Security-focused code review |
| 8 | Refactoring cost | Structural analysis |

### Prerequisites

- Claude Code CLI installed
- A project idea small enough to build twice (~100-500 lines)
- Language-appropriate linting and testing tools

---

## Phase 0: Choose Your Project

Pick a project that is:

- **Small enough** to build in one session (avoid multi-day projects)
- **Complex enough** to reveal architectural differences (needs at least 2-3 distinct concerns: data, logic, UI)
- **Measurable** — has clear features you can inventory

### Good Candidates

| Type | Example | Why It Works |
|---|---|---|
| CLI tool | File organizer, log parser, system monitor | Clear I/O, testable logic |
| TUI app | Port monitor, process viewer, disk usage | UI + data layer separation |
| REST API | Todo API, bookmark manager | Routes + models + validation |
| Automation | Backup script, deployment tool | Config + logic + error handling |
| Data pipeline | CSV transformer, log aggregator | Input + processing + output |

### Bad Candidates

| Type | Why |
|---|---|
| Hello world / single function | Too trivial to show differences |
| Full web app with auth + DB | Too large for controlled comparison |
| ML model training | Architecture differences less visible |

---

## Phase 1: Build Without Bootstrap (Control)

### 1.1 Create Clean Directory

```bash
mkdir project-no-bootstrap && cd project-no-bootstrap
```

### 1.2 Install Dependencies

Install whatever your project needs (framework, libraries). Do NOT create any `CLAUDE.md` or documentation.

### 1.3 Give Claude Code a Single Prompt

Open a **fresh** Claude Code session and give a single, clear prompt:

```
Build a [description of your project] using [language/framework].
```

**Rules for the control group:**
- No `CLAUDE.md` in the directory
- No architecture discussion beforehand
- One prompt, let Claude build everything
- Do NOT guide it toward better architecture — let it do what it naturally does

### 1.4 Record What You Get

Save these observations immediately:

```
File count:       ___
Total lines:      ___
Feature count:    ___ (list each feature)
Files created:    ___ (list each file)
Architecture:     monolithic / modular / hybrid
```

---

## Phase 2: Build With Bootstrap (Treatment)

### 2.1 Create Clean Directory

```bash
mkdir project-with-bootstrap && cd project-with-bootstrap
```

### 2.2 Run /bootstrap

Open a **fresh** Claude Code session and run:

```
/bootstrap
```

Answer Claude's questions about the project. It will generate:
- `CLAUDE.md` with stack, patterns, anti-patterns
- Architecture documentation

### 2.3 Give the Same Prompt

Use the **exact same prompt** as Phase 1:

```
Build a [description of your project] using [language/framework].
```

### 2.4 Record What You Get

Same observation template as Phase 1.

---

## Phase 3: Collect Measurements

### 3.1 Token Counting

**Python projects:**
```bash
pip install tiktoken
```

```python
#!/usr/bin/env python3
"""Count tokens for bootstrap comparison."""
import tiktoken
import pathlib
import sys

enc = tiktoken.get_encoding("cl100k_base")

def count_dir(path, extensions):
    """Count tokens in all matching files under path."""
    results = []
    for ext in extensions:
        for f in sorted(pathlib.Path(path).rglob(f"*{ext}")):
            text = f.read_text()
            tokens = len(enc.encode(text))
            results.append({
                "file": str(f.relative_to(path)),
                "tokens": tokens,
                "chars": len(text),
                "lines": text.count("\n") + 1,
            })
    return results

# Adjust these paths and extensions for your project
no_boot = count_dir("project-no-bootstrap", [".py", ".md"])
with_boot = count_dir("project-with-bootstrap", [".py", ".md"])

print("=== No-Bootstrap ===")
for r in no_boot:
    print(f"  {r['file']}: {r['tokens']} tokens, {r['lines']} lines")
print(f"  TOTAL: {sum(r['tokens'] for r in no_boot)} tokens")

print("\n=== With-Bootstrap ===")
for r in with_boot:
    print(f"  {r['file']}: {r['tokens']} tokens, {r['lines']} lines")
print(f"  TOTAL: {sum(r['tokens'] for r in with_boot)} tokens")
```

**For non-Python projects:** Use the `tiktoken` Python library regardless of project language — it counts tokens in any text file. Adjust the `extensions` list (e.g., `[".ts", ".json", ".md"]` for TypeScript).

### 3.2 Code Quality (Language-Specific)

#### Python
```bash
pip install pylint radon flake8

# Pylint score (0-10)
python3 -m pylint project-no-bootstrap/ --output-format=text 2>&1 | tail -2
python3 -m pylint project-with-bootstrap/ --output-format=text 2>&1 | tail -2

# Cyclomatic complexity (A=simple, F=complex)
python3 -m radon cc project-no-bootstrap/ -s -a
python3 -m radon cc project-with-bootstrap/ -s -a

# Maintainability index (0-100, higher=better)
python3 -m radon mi project-no-bootstrap/ -s
python3 -m radon mi project-with-bootstrap/ -s

# Lint error count
python3 -m flake8 project-no-bootstrap/ --count --statistics
python3 -m flake8 project-with-bootstrap/ --count --statistics
```

#### JavaScript / TypeScript
```bash
npx eslint project-no-bootstrap/src/ --format compact | wc -l
npx eslint project-with-bootstrap/src/ --format compact | wc -l

# Complexity with eslint-plugin-complexity or cr tool
npx cr project-no-bootstrap/src/
npx cr project-with-bootstrap/src/
```

#### Go
```bash
golangci-lint run project-no-bootstrap/... 2>&1 | wc -l
golangci-lint run project-with-bootstrap/... 2>&1 | wc -l

gocyclo project-no-bootstrap/
gocyclo project-with-bootstrap/
```

#### Rust
```bash
cargo clippy --manifest-path project-no-bootstrap/Cargo.toml 2>&1 | grep warning | wc -l
cargo clippy --manifest-path project-with-bootstrap/Cargo.toml 2>&1 | grep warning | wc -l
```

### 3.3 Testability

Ask Claude Code (in separate fresh sessions) to write tests for each version:

```
Write comprehensive unit tests for this project.
```

Then measure:

```bash
# Test count
<test-runner> --co -q | tail -1     # e.g., pytest, jest, go test

# Pass rate
<test-runner> -v 2>&1 | tail -5

# Coverage (if applicable)
<coverage-tool> <test-runner>        # e.g., coverage run, nyc, go test -cover
```

**Key observations to record:**
- Did the AI need to duplicate production code to test it? (sign of poor separation)
- Could it import and test functions directly? (sign of good modularity)
- How many tests target real code vs mocked reimplementations?

### 3.4 Extensibility

Add the **exact same feature** to both versions. Good universal features to add:

| Project Type | Feature to Add |
|---|---|
| CLI tool | Search/filter flag |
| TUI app | Search input with live filtering |
| REST API | Pagination on list endpoints |
| Automation | Dry-run mode |
| Data pipeline | Output format selection (JSON/CSV) |

**Before adding:**
```bash
# Snapshot current state
cp -r project-no-bootstrap project-no-bootstrap-before
cp -r project-with-bootstrap project-with-bootstrap-before
```

**After adding, measure the diff:**
```bash
diff -rq project-no-bootstrap-before project-no-bootstrap | grep differ
diff -rq project-with-bootstrap-before project-with-bootstrap | grep differ

# Lines changed
diff -r project-no-bootstrap-before project-no-bootstrap --stat
diff -r project-with-bootstrap-before project-with-bootstrap --stat
```

**Record:**
- Files modified (count)
- Lines added/changed
- Was logic duplicated?
- Did existing structure need rework?
- Did existing tests break?

### 3.5 Onboarding Simulation

Open a **brand new** Claude Code session in each project directory. Ask:

```
Explain this project's architecture and how I would add a new feature.
```

**Record:**
- Number of tool calls Claude makes before answering
- Does it read `CLAUDE.md` first? (bootstrap) vs explore randomly? (no-bootstrap)
- Accuracy of the architecture description
- How many tokens consumed before a useful answer

### 3.6 Bug Surface Analysis

Create a checklist relevant to your project type:

#### Universal Checklist
```
[ ] Input validation on external data?
[ ] Error handling for edge cases?
[ ] Resource cleanup (files, connections, processes)?
[ ] Timeout on external calls (subprocess, HTTP, DB)?
[ ] Graceful degradation on partial failure?
[ ] No hardcoded secrets or paths?
```

#### CLI/TUI-Specific
```
[ ] IPv6 address parsing handled?
[ ] Large output handled (pagination/scrolling)?
[ ] Terminal resize handled?
[ ] Ctrl+C / signal handling?
```

#### API-Specific
```
[ ] SQL injection prevention?
[ ] Input size limits?
[ ] Rate limiting?
[ ] Auth on all endpoints?
```

Score each version: `items_passing / total_items`

### 3.7 Security Review

Either manually review or ask Claude Code (fresh session):

```
Perform a security audit of this project. List every vulnerability
with severity (Critical/High/Medium/Low) and affected file:line.
```

**Record:**
- Findings count per severity
- Unique vulnerability categories
- Whether the bootstrap version's anti-patterns prevented common issues

### 3.8 Refactoring Cost

Assess structural debt:

```
Questions to answer for each version:
1. How many files would need to change to swap the data source?
2. How many places contain duplicated logic?
3. Could you replace the UI framework without touching business logic?
4. Are there functions longer than 50 lines?
5. Are there functions with more than 3 responsibilities?
```

Score: count the structural issues in each version.

---

## Phase 4: Compile Results

### Data Collection Template

Copy and fill in this template:

```markdown
# Comparison Results: [Project Name]

## Summary

| Metric | No-Bootstrap | With-Bootstrap |
|---|---|---|
| Files | ___ | ___ |
| Lines of code | ___ | ___ |
| Total tokens | ___ | ___ |
| Features delivered | ___ | ___ |
| Pylint/lint score | ___ | ___ |
| Avg complexity | ___ | ___ |
| Test count | ___ | ___ |
| Tests on real code | ___% | ___% |
| Extensibility (lines changed) | ___ | ___ |
| Onboarding tool calls | ___ | ___ |
| Bug surface (pass rate) | ___% | ___% |
| Security findings | ___ | ___ |
| Structural issues | ___ | ___ |

## Tokens Per Feature
- No-Bootstrap:   ___ tokens / ___ features = ___ tokens/feature
- With-Bootstrap:  ___ tokens / ___ features = ___ tokens/feature

## Lifecycle Projection
- No-Bootstrap rework to reach parity: ~___ tokens
- With-Bootstrap future cost: ~___ tokens
- Savings: ___% fewer lifecycle tokens
```

### Scoring Rubric

For the master scorecard, grade each dimension:

| Grade | Meaning |
|---|---|
| A | Excellent — no issues |
| B | Good — minor issues |
| C | Acceptable — some concerns |
| D | Poor — significant problems |
| F | Failing — critical issues |

---

## Phase 5: Generate Presentation (Optional)

### Install Dependencies

```bash
pip install python-pptx lxml
```

### Presentation Structure

A standard comparison deck has 12-16 slides:

| Slide | Content |
|---|---|
| 1 | Title + project name |
| 2 | What is /bootstrap? |
| 3 | Experiment setup |
| 4-5 | Token analysis (counts + lifecycle) |
| 6 | Code quality metrics |
| 7 | Feature inventory side-by-side |
| 8 | Testability comparison |
| 9 | Extensibility comparison |
| 10 | Security findings |
| 11 | Onboarding simulation |
| 12 | Master scorecard |
| 13 | Key takeaways |
| 14 | Future improvements |

### PPTX Generation Tips

Key lessons for `python-pptx`:

1. **Font compatibility**: Use `Calibri` (body) and `Courier New` (code) — available on all platforms.

2. **Text overflow fix**: `python-pptx` doesn't expose auto-fit. Inject it via XML:
   ```python
   from pptx.oxml.ns import qn
   from lxml import etree

   def enable_autofit(text_frame):
       bodyPr = text_frame._txBody.bodyPr
       # Remove existing fit settings
       for child in list(bodyPr):
           tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
           if tag in ("noAutofit", "normAutofit", "spAutoFit"):
               bodyPr.remove(child)
       # Add auto-shrink
       norm = etree.SubElement(bodyPr, qn("a:normAutofit"))
       norm.set("fontScale", "60000")  # shrink to 60% minimum
   ```

3. **Z-ordering**: Shapes render in the order added. Always add background rectangles before text boxes.

4. **Dark theme**: Set slide background via `slide.background.fill.solid()`, use light text on dark cards.

---

## Phase 6: Reproducibility Checklist

Before publishing your comparison, verify:

```
[ ] Both versions received the EXACT same initial prompt
[ ] No-bootstrap version had NO CLAUDE.md or docs present
[ ] Both versions use the same language, framework, and dependencies
[ ] Measurements use the same tools and versions
[ ] Token counts are from an actual tokenizer, not character estimates
[ ] Extensibility test added the same feature with the same prompt
[ ] Onboarding test used fresh sessions with no prior context
[ ] All raw data is saved alongside the report
```

---

## Appendix: Expected Patterns

Based on empirical data, typical results show:

| Metric | No-Bootstrap | With-Bootstrap |
|---|---|---|
| Initial token cost | Lower (1x) | Higher (1.5-2.5x) |
| Features delivered | Fewer (1x) | More (2-5x) |
| Lifecycle tokens | Higher (after rework) | Lower (40-60% savings) |
| Tokens per feature | Higher | Lower (30-50% more efficient) |
| Code quality score | Lower (duplicated logic) | Higher (separated concerns) |
| Test coverage feasibility | Hard (coupled code) | Easy (modular imports) |
| Onboarding cost | High (re-explore every session) | Near-zero (reads CLAUDE.md) |
| Security posture | More gaps | Fewer gaps (anti-patterns documented) |
| Break-even point | — | Usually < 1 task |

These are directional patterns, not guarantees. Your specific results will vary based on project complexity and the prompts used.

---

*Methodology version 1.0 — 2026-03-10*
