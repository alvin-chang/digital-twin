#!/bin/bash
# Validation script for OpenClaw Digital Twin System

set -e

echo "=== OpenClaw System Validation ==="
echo ""

ERRORS=0

# Check directory structure
echo "Checking directory structure..."
for dir in apps/data-processor apps/persona-engine apps/chat-service; do
    if [ -d "$dir" ]; then
        echo "  ✓ $dir exists"
    else
        echo "  ✗ $dir missing"
        ERRORS=$((ERRORS + 1))
    fi
done

# Check Python service files
echo ""
echo "Checking Data Processor (Python)..."
if [ -f "apps/data-processor/main.py" ]; then
    echo "  ✓ main.py exists"
    # Syntax check
    python3 -m py_compile apps/data-processor/main.py 2>/dev/null && echo "  ✓ main.py syntax OK" || { echo "  ✗ main.py syntax error"; ERRORS=$((ERRORS + 1)); }
else
    echo "  ✗ main.py missing"
    ERRORS=$((ERRORS + 1))
fi

if [ -f "apps/data-processor/Dockerfile" ]; then
    echo "  ✓ Dockerfile exists"
else
    echo "  ✗ Dockerfile missing"
    ERRORS=$((ERRORS + 1))
fi

# Check Persona Engine files
echo ""
echo "Checking Persona Engine (Python)..."
if [ -f "apps/persona-engine/app/main.py" ]; then
    echo "  ✓ app/main.py exists"
    # Syntax check
    python3 -m py_compile apps/persona-engine/app/main.py 2>/dev/null && echo "  ✓ main.py syntax OK" || { echo "  ✗ main.py syntax error"; ERRORS=$((ERRORS + 1)); }
else
    echo "  ✗ app/main.py missing"
    ERRORS=$((ERRORS + 1))
fi

if [ -f "apps/persona-engine/Dockerfile" ]; then
    echo "  ✓ Dockerfile exists"
else
    echo "  ✗ Dockerfile missing"
    ERRORS=$((ERRORS + 1))
fi

if [ -f "apps/persona-engine/personas/alfie-casual.yaml" ]; then
    echo "  ✓ Sample persona exists"
else
    echo "  ✗ Sample persona missing"
    ERRORS=$((ERRORS + 1))
fi

# Check Chat Service files
echo ""
echo "Checking Chat Service (Node.js)..."
if [ -f "apps/chat-service/src/index.js" ]; then
    echo "  ✓ src/index.js exists"
else
    echo "  ✗ src/index.js missing"
    ERRORS=$((ERRORS + 1))
fi

if [ -f "apps/chat-service/static/index.html" ]; then
    echo "  ✓ Web UI exists"
else
    echo "  ✗ Web UI missing"
    ERRORS=$((ERRORS + 1))
fi

if [ -f "apps/chat-service/Dockerfile" ]; then
    echo "  ✓ Dockerfile exists"
else
    echo "  ✗ Dockerfile missing"
    ERRORS=$((ERRORS + 1))
fi

# Check Docker Compose (skip if docker not installed)
echo ""
echo "Checking Docker Compose..."
if [ -f "docker-compose.yml" ]; then
    echo "  ✓ docker-compose.yml exists"
    # Validate syntax if docker is available
    if command -v docker-compose &> /dev/null; then
        docker-compose config > /dev/null 2>&1 && echo "  ✓ docker-compose.yml syntax OK" || { echo "  ✗ docker-compose.yml syntax error"; ERRORS=$((ERRORS + 1)); }
    else
        echo "  ⚠ Docker not installed, skipping syntax check"
    fi
else
    echo "  ✗ docker-compose.yml missing"
    ERRORS=$((ERRORS + 1))
fi

# Check environment file
echo ""
echo "Checking configuration..."
if [ -f ".env.example" ]; then
    echo "  ✓ .env.example exists"
else
    echo "  ✗ .env.example missing"
    ERRORS=$((ERRORS + 1))
fi

# Count lines of code
echo ""
echo "Code Statistics:"
PYTHON_LINES=$(find apps/data-processor apps/persona-engine -name "*.py" -exec wc -l {} + 2>/dev/null | tail -1 | awk '{print $1}' || echo "0")
JS_LINES=$(find apps/chat-service -name "*.js" -exec wc -l {} + 2>/dev/null | tail -1 | awk '{print $1}' || echo "0")
HTML_LINES=$(find apps/chat-service -name "*.html" -exec wc -l {} + 2>/dev/null | tail -1 | awk '{print $1}' || echo "0")
echo "  Python: ~$PYTHON_LINES lines"
echo "  JavaScript: ~$JS_LINES lines"
echo "  HTML/CSS: ~$HTML_LINES lines"

# Summary
echo ""
echo "====================================="
if [ $ERRORS -eq 0 ]; then
    echo "✓ All checks passed!"
    echo ""
    echo "To start the system:"
    echo "  1. Copy .env.example to .env and configure"
    echo "  2. Run: docker-compose up -d"
    echo "  3. Run: ./scripts/setup-gitea.sh"
    exit 0
else
    echo "✗ $ERRORS error(s) found"
    exit 1
fi
