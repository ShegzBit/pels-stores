#!/bin/bash
set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Always use the project venv, not system python (system python -> black screen / ImportError)
PYTHON="$SCRIPT_DIR/.venv/bin/python"
if [ ! -f "$PYTHON" ]; then
  echo "Virtualenv not found at $PYTHON"
  echo "Run: uv venv .venv --seed && uv pip install Flask Flask-SQLAlchemy Flask-Mail python-dotenv --python .venv/bin/python"
  exit 1
fi

# Seed if DB missing
if [ ! -f "instance/store.db" ]; then
  echo "Seeding database..."
  "$PYTHON" seed.py
fi

echo "Starting Pels Stores on http://127.0.0.1:5000 (use PORT=5001 for alternate port)"
echo "If you saw a black loading screen with 'python app.py', you used system python. Use: bash run.sh  OR  .venv/bin/python app.py"
HOST=127.0.0.1 PORT=${PORT:-5000} USE_RELOADER=false "$PYTHON" app.py
