# Bootstrap vs No-Bootstrap: A Data-Driven Comparison

A controlled experiment measuring the impact of Claude Code's `/bootstrap` command on AI-assisted software development.

## What Is This?

We built the **same project twice** — a Python + Textual TUI that monitors active network ports — once with `/bootstrap` and once without. Then we ran **8 independent analyses** to quantify the differences.

## Key Findings

| Metric | No-Bootstrap | With-Bootstrap |
|---|---|---|
| Features delivered | 3 | 15 |
| Lifecycle tokens | ~9,850 | ~5,900 (40% fewer) |
| Tokens per feature | ~1,231 | ~738 |
| Pylint score | 5.71/10 | 8.05/10 |
| Test count | 17 | 52 |
| Security findings | 6 | 1 |
| Rework cycles needed | 5 | 0 |

The `/bootstrap` investment of ~550 tokens pays for itself **on the very first task**.

## Repository Structure

```
.
├── docs/
│   ├── bootstrap-comparison-demo.md       # Initial simulated comparison scenarios
│   ├── bootstrap-comparison-methodology.md # Universal guide (any project/language)
│   ├── full-comparison-report.md          # Complete 8-dimension analysis with data
│   └── token-analysis.md                  # Detailed token & cost breakdown
│
├── presentation/
│   ├── bootstrap-comparison.pptx          # 14-slide dark-theme presentation
│   └── generate_pptx.py                   # Script to regenerate the PPTX
│
├── tui-no-bootstrap/                      # Control group: no CLAUDE.md, cold start
│   ├── port_monitor.py                    # Original monolithic implementation
│   ├── port_monitor_extended.py           # After adding search feature
│   └── test_port_monitor.py              # Tests (had to duplicate parsing logic)
│
└── tui-with-bootstrap/                    # Treatment group: /bootstrap first
    ├── CLAUDE.md                          # Bootstrap-generated project instructions
    ├── port_monitor/
    │   ├── __init__.py
    │   ├── __main__.py
    │   ├── models.py                      # Typed data models (PortEntry)
    │   ├── collector.py                   # Data collection layer
    │   ├── app.py                         # TUI presentation layer
    │   └── app_extended.py               # After adding search feature
    └── test_port_monitor.py              # Tests (imports real code directly)
```

## How to Reproduce

See [`docs/bootstrap-comparison-methodology.md`](docs/bootstrap-comparison-methodology.md) for a universal, project-agnostic guide to running this comparison on any project.

### Quick Start

```bash
# Regenerate the presentation from data
cd presentation/
pip install python-pptx lxml
python3 generate_pptx.py

# Run the TUI apps (requires Linux with ss command)
pip install textual
python3 -m port_monitor          # from tui-with-bootstrap/
python3 port_monitor.py          # from tui-no-bootstrap/
```

## Analyses Performed

1. **Token & Context Window Analysis** — Exact token counts via `tiktoken` (cl100k_base)
2. **Code Quality Metrics** — Pylint, Radon cyclomatic complexity, Flake8
3. **Testability** — Unit test count, coverage feasibility, code duplication in tests
4. **Extensibility** — Adding identical search feature to both versions
5. **New Session Onboarding** — Fresh Claude Code session exploration cost
6. **Bug Surface Analysis** — Edge case and error handling audit
7. **Security Review** — Vulnerability assessment per OWASP patterns
8. **Refactoring Cost** — Structural debt and separation of concerns

## License

MIT

---

*Built during a single Claude Code session on 2026-03-10.*
