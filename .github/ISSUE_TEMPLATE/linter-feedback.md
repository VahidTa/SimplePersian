---
name: Linter false positive / false negative
about: Report an incorrect flag, missed violation, or suggest a Persian pattern for evals/sp_lint.py
title: "[linter] "
labels: ["linter"]
---

## Report type

- [ ] False positive (legitimate Persian flagged as a violation)
- [ ] False negative (missed violation or AI slop pattern)
- [ ] New slop or bureaucratic pattern suggestion

## Mode and config

- Check type (`--type`): `descriptive` / `procedural` / `reply`
- Used `.simple-persian.json`? (if yes, paste the config)

## Persian input text

```markdown
<!-- Paste the minimal Persian snippet here -->
```

## Linter output

```json
<!-- Paste the output of: python3 evals/sp_lint.py --type descriptive --detail your-file.md -->
```

## Expected behavior

Describe what should or should not be flagged, and why.
