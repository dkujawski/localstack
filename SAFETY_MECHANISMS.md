# Safety Mechanisms for License Bypass

This document describes all safety mechanisms implemented to prevent accidental production use of license bypass code.

## Overview

Multiple layers of protection ensure that bypass mechanisms:

1. **Are excluded from default builds**
2. **Require explicit opt-in**
3. **Cannot be accidentally published**
4. **Display clear warnings**

## Layer 1: File Exclusion

### MANIFEST.in

All bypass-related files are explicitly excluded from distributions:

```manifest
# Exclude license bypass files and directories
exclude .dev-bypass/**
exclude .bypass-config
exclude .bypass-enabled
exclude dev.env
exclude dev.env.template
exclude start-dev-cfn.sh
exclude test-cfn-available.sh
exclude install-fork.sh
exclude debug_cfn_availability.py
exclude LICENSE_BYPASS_WARNING.md
exclude DEV_SETUP.md
exclude QUICK_START_DEV.md
```

**Result**: `python -m build` automatically excludes these files.

### .gitignore

Bypass marker files and configurations are git-ignored:

```gitignore
# License bypass marker files
.bypass-enabled
.bypass-config
dev.env
```

**Result**: Bypass state is never committed to version control.

## Layer 2: Build Validation

### Safe Build (make dist)

```makefile
dist: entrypoints
    @echo "Building SAFE distribution (license bypass excluded)..."
    @if [ -f .bypass-enabled ]; then \
        echo "ERROR: Bypass is currently enabled. Cannot create safe distribution."; \
        exit 1; \
    fi
    $(VENV_RUN); pip install --upgrade twine; python -m build
    @echo "✓ Safe distribution created (no license bypass included)"
```

**Protection**: Fails if bypass is active, preventing mixed state.

### Development Build (make dist-dev)

```makefile
dist-dev: entrypoints
    @echo "⚠️  WARNING: BUILDING DEVELOPMENT DISTRIBUTION"
    @read -p "Type 'dev-only' to continue: " confirm; \
    if [ "$$confirm" != "dev-only" ]; then \
        exit 1; \
    fi
    # ... build with bypass ...
```

**Protection**: Requires explicit confirmation "dev-only" to proceed.

## Layer 3: Publish Protection

### PyPI Upload Checks

```makefile
publish: clean-dist dist
    # ... entrypoint verification ...
    @if tar -tzf dist/localstack?core*.tar.gz | grep -q "bypass\|dev\.env" 2>/dev/null; then \
        echo "ERROR: Distribution contains bypass files! Refusing to publish."; \
        exit 1; \
    fi
    $(VENV_RUN); twine upload dist/*
```

**Protection**: Scans distribution archive before upload. Refuses if bypass files found.

## Layer 4: Runtime Warnings

### CLI Version Warning

```python
def _version_callback(ctx, param, value):
    if not value or ctx.resilient_parsing:
        return
    click.echo(f"LocalStack CLI {VERSION}")
    if "+fork" in VERSION:
        click.secho("⚠️  WARNING: This is a DEVELOPMENT FORK of LocalStack.", fg="yellow", bold=True)
        click.secho("   Not recommended for production use!", fg="yellow")
    ctx.exit()
```

**Protection**: Displays warning every time `localstack --version` is run.

### Startup Warning

```python
def print_fork_warning() -> None:
    if "+fork" in VERSION:
        console.rule("[yellow]⚠️  WARNING[/yellow]")
        console.print(
            "[yellow]This is a DEVELOPMENT FORK of LocalStack.[/yellow]\n"
            "[yellow]Not recommended for production use![/yellow]"
        )
        console.rule()
```

**Protection**: Displays warning every time LocalStack starts.

### Script Warnings

All bypass scripts display warnings:

```bash
echo "⚠️  LICENSE BYPASS WARNING:"
echo "   This configuration disables license checks"
echo "   FOR DEVELOPMENT USE ONLY"
echo "   See LICENSE_BYPASS_WARNING.md for details"
```

## Layer 5: State Management

### Bypass Enable/Disable

```makefile
enable-bypass:
    @read -p "Type 'dev-only' to continue: " confirm
    @touch .bypass-enabled
    
disable-bypass:
    @rm -f .bypass-enabled
```

**Protection**: Explicit marker file tracks bypass state.

### Clean Target

```makefile
clean:
    rm -rf dist/
    rm -f .bypass-enabled  # Always clean bypass state
```

**Protection**: Bypass state is cleaned with build artifacts.

## Layer 6: Documentation

### Prominent Warnings

Every relevant file includes warnings:

- **README.md**: Banner at top
- **BUILD_AND_DEPLOY.md**: Multiple warnings
- **All scripts**: Header warnings
- **dev.env**: Comments explaining bypass

### Dedicated Documentation

- **LICENSE_BYPASS_WARNING.md**: Quick reference
- **LICENSE_COMPLIANCE.md**: Full legal guide
- **BYPASS_OPT_IN.md**: Configuration guide
- **This file**: Safety mechanisms

## Layer 7: Separation of Concerns

### .dev-bypass Directory

All bypass files centralized in one location:

```
.dev-bypass/
├── README.md
├── dev.env.template
├── enable-bypass.sh
└── start-dev-cfn.sh
```

**Protection**: Easy to identify, exclude, and manage bypass code.

## Verification Procedures

### Before Distribution

```bash
# 1. Check no bypass marker
test ! -f .bypass-enabled || echo "ERROR: Bypass enabled!"

# 2. Build
make dist

# 3. Verify contents
tar -tzf dist/localstack-core-*.tar.gz | grep -E "bypass|dev\.env"
# Should return nothing

# 4. Check version
tar -xzf dist/localstack-core-*.tar.gz
cat */localstack-core/localstack/version.py | grep __version__
# Should show fork version with warning
```

### In CI/CD

```yaml
# Example verification step
- name: Verify No Bypass in Distribution
  run: |
    make dist
    if tar -tzf dist/*.tar.gz | grep -q bypass; then
      echo "ERROR: Bypass files found!"
      exit 1
    fi
```

## Bypass Inclusion Flow (Development Only)

```
User wants development build
          ↓
    make dist-dev
          ↓
Confirm "dev-only" prompt
          ↓
Create .bypass-enabled marker
          ↓
Build with bypass included
          ↓
Remove .bypass-enabled marker
          ↓
Display WARNING
          ↓
Development build ready
(Must not be distributed!)
```

## Safe Build Flow (Default)

```
User wants distribution
          ↓
     make dist
          ↓
Check for .bypass-enabled
          ↓
If found → ERROR + EXIT
If not found → Continue
          ↓
Build with bypass excluded
          ↓
Safe distribution ready
(Can be distributed)
```

## Testing Safety Mechanisms

### Test 1: Default Build Excludes Bypass

```bash
make clean
make dist
tar -tzf dist/*.tar.gz | grep bypass
# Expected: No output (bypass excluded)
```

### Test 2: Cannot Build Safe While Bypass Active

```bash
make enable-bypass  # Confirm with 'dev-only'
make dist
# Expected: ERROR message, build fails
make disable-bypass
```

### Test 3: Dev Build Includes Bypass

```bash
make clean
make dist-dev  # Confirm with 'dev-only'
tar -tzf dist/*.tar.gz | grep bypass
# Expected: Shows bypass files
```

### Test 4: Cannot Publish Dev Build

```bash
make dist-dev  # Confirm with 'dev-only'
make publish
# Expected: ERROR, refuses to publish
```

### Test 5: Warnings Display

```bash
./install-fork.sh
source .venv/bin/activate
localstack --version
# Expected: Shows fork warning
```

## Failure Modes

### What Happens If

**Q: Someone commits .bypass-enabled?**
A: Gitignored, won't be committed

**Q: Someone manually edits MANIFEST.in to include bypass?**
A: `make publish` will still detect and refuse

**Q: Someone bypasses make and uses `python -m build` directly?**
A: MANIFEST.in still excludes bypass files

**Q: Someone removes version check from code?**
A: Still excluded from dist, documented, and separated

**Q: Someone creates PR with bypass in distribution?**
A: CI checks + code review should catch

## Best Practices

1. **Always use `make dist` for distributions**
2. **Never edit MANIFEST.in to include bypass**
3. **Always check dist contents before sharing**
4. **Run `make disable-bypass` before commits**
5. **Keep .dev-bypass directory separate**
6. **Read warnings carefully**
7. **When in doubt, rebuild with `make dist`**

## Summary of Protections

| Layer | Mechanism | Protection |
|-------|-----------|------------|
| 1 | MANIFEST.in | Files excluded from package |
| 2 | Build validation | Fails if bypass active |
| 3 | Publish checks | Scans and refuses upload |
| 4 | Runtime warnings | User-visible alerts |
| 5 | State management | Trackable bypass state |
| 6 | Documentation | Clear legal guidance |
| 7 | Separation | Bypass in dedicated directory |

## Continuous Improvement

This safety system should be reviewed and enhanced whenever:

- New bypass mechanisms are added
- Distribution process changes
- Build system is modified
- Security concerns are raised

---

*Last Updated: October 14, 2025*

*If you identify a weakness in these protections, please document and fix it immediately.*
