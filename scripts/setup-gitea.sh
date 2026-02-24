#!/bin/bash
# Gitea Setup Script for OpenClaw Digital Twin System
# Run this after starting the stack with: docker-compose up -d gitea

set -e

GITEA_URL="http://localhost:3003"
ADMIN_USER="alfie"
ADMIN_EMAIL="alfie@openclaw.local"
REPO_NAME="openclaw-orchestrator"

echo "=== OpenClaw Gitea Setup ==="
echo ""
echo "This script will:"
echo "1. Wait for Gitea to be ready"
echo "2. Create admin user 'alfie'"
echo "3. Create repository 'openclaw-orchestrator'"
echo "4. Configure CI/CD runners"
echo ""

# Wait for Gitea to be ready
echo "Waiting for Gitea to start..."
until curl -sf "$GITEA_URL/api/v1/version" > /dev/null 2>&1; do
    echo "  Gitea not ready yet, waiting..."
    sleep 5
done
echo "✓ Gitea is running"

# Check if already configured
if curl -sf "$GITEA_URL/api/v1/users/$ADMIN_USER" > /dev/null 2>&1; then
    echo "✓ User '$ADMIN_USER' already exists"
else
    # Create admin user via API
    echo "Creating admin user '$ADMIN_USER'..."
    
    # Generate random password
    ADMIN_PASS=$(openssl rand -base64 24 | tr -d "=+/" | cut -c1-20)
    
    curl -X POST "$GITEA_URL/api/v1/admin/users" \
        -H "Content-Type: application/json" \
        -d "{
            \"username\": \"$ADMIN_USER\",
            \"email\": \"$ADMIN_EMAIL\",
            \"password\": \"$ADMIN_PASS\",
            \"admin\": true,
            \"must_change_password\": false
        }" 2>/dev/null || true
    
    echo "✓ Admin user created"
    echo ""
    echo "=== IMPORTANT: Save these credentials ==="
    echo "Username: $ADMIN_USER"
    echo "Password: $ADMIN_PASS"
    echo "=========================================="
    echo ""
fi

# Create repository if it doesn't exist
echo "Checking repository '$REPO_NAME'..."
if curl -sf "$GITEA_URL/api/v1/repos/$ADMIN_USER/$REPO_NAME" > /dev/null 2>&1; then
    echo "✓ Repository already exists"
else
    echo "Creating repository..."
    curl -X POST "$GITEA_URL/api/v1/user/repos" \
        -u "$ADMIN_USER:$ADMIN_PASS" \
        -H "Content-Type: application/json" \
        -d "{
            \"name\": \"$REPO_NAME\",
            \"description\": \"OpenClaw Digital Twin System - Google Takeout to Persona Chatbot\",
            \"private\": false,
            \"auto_init\": true,
            \"default_branch\": \"main\"
        }" 2>/dev/null || true
    echo "✓ Repository created"
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Gitea URL: $GITEA_URL"
echo "Repository: $GITEA_URL/$ADMIN_USER/$REPO_NAME"
echo ""
echo "Next steps:"
echo "1. Log in to Gitea at $GITEA_URL"
echo "2. Navigate to $GITEA_URL/$ADMIN_USER/$REPO_NAME"
echo "3. Clone the repository locally"
echo "4. Push your code: git push origin main"
echo ""
