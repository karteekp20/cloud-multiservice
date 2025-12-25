# Setup Account Service with Poetry

## 📋 Prerequisites

- Python 3.8+ (check with `python --version`)
- Poetry (install from https://python-poetry.org/docs/#installation)

## 🚀 Quick Setup (5 Minutes)

### Step 1: Check Python Version

```bash
python --version
# Expected: Python 3.8 or higher
```

### Step 2: Install Poetry (if not already installed)

```bash
# macOS / Linux
curl -sSL https://install.python-poetry.org | python3 -

# Windows (PowerShell)
(Invoke-WebRequest -Uri https://install.python-poetry.org -UseBasicParsing).Content | python -

# Then add Poetry to PATH (if needed)
export PATH="$HOME/.local/bin:$PATH"

# Verify installation
poetry --version
```

### Step 3: Navigate to Project

```bash
cd account-service
```

### Step 4: Create Virtual Environment & Install Dependencies

```bash
# Poetry will automatically create a venv and install dependencies
poetry install
```

This will:
- ✅ Create a virtual environment (`.venv` in the project directory)
- ✅ Install all dependencies from `pyproject.toml`
- ✅ Install dev dependencies (pytest, black, mypy, etc.)
- ✅ Create `poetry.lock` file (dependency lock file)

### Step 5: Verify Installation

```bash
# Check that Poetry environment is set up
poetry env info

# You should see:
# Path: /path/to/account-service/.venv
# Python: 3.x.x
```

## 💻 Using the Virtual Environment

### Activate Virtual Environment

```bash
# Poetry handles this automatically, but you can activate manually:

# macOS / Linux / Windows (Git Bash)
source $(poetry env info -p)/bin/activate

# Windows (PowerShell)
& ((poetry env info -p) + "\Scripts\Activate.ps1")

# Or use poetry run (easier)
poetry run python --version
```

### Run Commands in Virtual Environment

```bash
# Using poetry run (recommended)
poetry run python -m uvicorn src.main:app --reload
poetry run pytest tests/unit/test_onboarding_strategy.py -v

# Or activate first, then run normally
source .venv/bin/activate  # macOS/Linux
python -m uvicorn src.main:app --reload
pytest tests/unit/test_onboarding_strategy.py -v
```

## 🧪 Test Installation

```bash
# Run unit tests
poetry run pytest tests/unit/test_onboarding_strategy.py -v

# Expected output:
# tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::... PASSED
# ... (20+ tests)
# ======================== 20 passed in X.XXs ========================
```

## 📦 Install New Dependencies

If you need to add a new package later:

```bash
# Add to production dependencies
poetry add requests

# Add to dev dependencies only
poetry add --group dev pytest-mock

# Then run poetry install to update .venv
poetry install
```

## 🗑️ Remove Dependencies

```bash
# Remove a package
poetry remove requests
```

## 📝 Update Dependencies

```bash
# Update all packages to latest versions (within constraints)
poetry update

# Update specific package
poetry update fastapi
```

## 📊 View Installed Packages

```bash
# Show all installed packages
poetry show

# Show specific package info
poetry show fastapi

# Show tree of dependencies
poetry show --tree
```

## 🔧 Development Tools

### Code Formatting

```bash
# Format code with Black
poetry run black src/

# Sort imports with isort
poetry run isort src/
```

### Linting

```bash
# Run flake8 linter
poetry run flake8 src/

# Run pylint
poetry run pylint src/

# Run mypy (type checking)
poetry run mypy src/

# Security check with bandit
poetry run bandit -r src/
```

### Testing

```bash
# Run all tests
poetry run pytest

# Run specific test file
poetry run pytest tests/unit/test_onboarding_strategy.py

# Run with coverage report
poetry run pytest --cov=app --cov-report=html

# Run specific test
poetry run pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy -v
```

## 🚀 Start Development Server

```bash
# Using poetry run
poetry run uvicorn src.main:app --reload

# Or activate venv first
source .venv/bin/activate
python -m uvicorn src.main:app --reload
```

Then visit: `http://localhost:8000/docs`

## 📋 Comparison: pip vs Poetry

| Task | pip | Poetry |
|------|-----|--------|
| Install deps | `pip install -r requirements.txt` | `poetry install` |
| Add package | `pip install package` | `poetry add package` |
| Activate venv | `source .venv/bin/activate` | `poetry run` or activate manually |
| Lock versions | Manual `pip freeze` | Automatic `poetry.lock` |
| Dev dependencies | Separate file | `pyproject.toml` groups |
| Virtual env | Manual creation | Automatic |
| Dependency resolution | Can have conflicts | Automatic resolution |

## 🔄 Migration from pip to Poetry

If you were using `pip` before:

```bash
# Keep existing venv if you want
rm -rf .venv

# Install with Poetry (creates new venv)
poetry install

# Delete old requirements if you want
rm -rf venv/ __pycache__ *.egg-info/
```

## 🐛 Troubleshooting

### Issue: "Poetry command not found"

```bash
# Add Poetry to PATH
export PATH="$HOME/.local/bin:$PATH"

# Or reinstall Poetry
curl -sSL https://install.python-poetry.org | python3 -
```

### Issue: "Python 3.8 not found"

```bash
# List available Python versions
ls /usr/bin/python*
python3 --version

# Use specific Python version
poetry env use /usr/bin/python3.8

# Or configure in pyproject.toml
# python = "^3.9"  # Change from "^3.8"
```

### Issue: "Poetry create venv in wrong location"

```bash
# Check venv location
poetry env info

# If venv is not in project directory, delete and recreate
poetry env remove 3.8
poetry install
```

### Issue: "ModuleNotFoundError after poetry install"

```bash
# Make sure you're in the project directory
cd account-service

# Reinstall
poetry install

# Try running with poetry run
poetry run python -c "import app; print('Success')"
```

### Issue: "Can't find src.main"

```bash
# Make sure src is in project path
ls -la src/

# Run tests with poetry
poetry run pytest tests/unit/test_onboarding_strategy.py -v

# Or ensure PYTHONPATH includes src
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
```

## 📚 Poetry Resources

- **Official Docs**: https://python-poetry.org/docs/
- **Dependency Resolution**: https://python-poetry.org/docs/dependency-specification/
- **Virtual Environments**: https://python-poetry.org/docs/managing-environments/
- **Publishing**: https://python-poetry.org/docs/libraries/

## ✅ Quick Checklist

- [ ] Python 3.8+ installed
- [ ] Poetry installed (`poetry --version`)
- [ ] Navigate to account-service directory
- [ ] Run `poetry install`
- [ ] Verify with `poetry env info`
- [ ] Run tests: `poetry run pytest tests/unit/test_onboarding_strategy.py -v`
- [ ] Start server: `poetry run uvicorn src.main:app --reload`
- [ ] Visit Swagger: `http://localhost:8000/docs`

## 📝 Common Commands Reference

```bash
# Setup
poetry install                                  # Install all dependencies

# Running
poetry run python -m uvicorn src.main:app --reload  # Start server
poetry run pytest tests/unit/ -v                    # Run tests
poetry run black src/                               # Format code
poetry run flake8 src/                              # Lint code

# Managing dependencies
poetry add fastapi                          # Add package
poetry add --group dev pytest               # Add dev package
poetry remove fastapi                       # Remove package
poetry update                               # Update all packages
poetry show                                 # List installed packages

# Virtual environment
poetry env info                             # Show venv info
poetry env list                             # List all venvs
poetry env remove 3.8                       # Remove venv
source $(poetry env info -p)/bin/activate   # Activate manually
```

## 🎯 Next Steps

1. Install Poetry: `curl -sSL https://install.python-poetry.org | python3 -`
2. Navigate to project: `cd account-service`
3. Install dependencies: `poetry install`
4. Run tests: `poetry run pytest tests/unit/test_onboarding_strategy.py -v`
5. Start server: `poetry run uvicorn src.main:app --reload`
6. Visit Swagger: `http://localhost:8000/docs`

---

**Status**: ✅ Ready to use Poetry

**Files**: `pyproject.toml` created with all dependencies

**Time to Setup**: 5-10 minutes (depending on Poetry installation)
