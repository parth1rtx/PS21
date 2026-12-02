#!/bin/bash
# PhishGuard Fusion AI - Installation Script
# Usage: curl -fsSL https://raw.githubusercontent.com/parth1rtx/phishguard-fusion-ai/main/scripts/install.sh | bash
# Or: ./scripts/install.sh

set -euo pipefail

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

REPO_URL="https://github.com/parth1rtx/phishguard-fusion-ai"
INSTALL_DIR="${INSTALL_DIR:-$HOME/phishguard-fusion-ai}"
BRANCH="${BRANCH:-main}"

print_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[OK]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_command() {
    if ! command -v "$1" &> /dev/null; then
        print_error "$1 is required but not installed."
        return 1
    fi
}

main() {
    echo "=========================================="
    echo "  PhishGuard Fusion AI - Installation"
    echo "=========================================="
    echo

    # Check prerequisites
    print_step "Checking prerequisites..."

    local missing=0
    for cmd in git docker docker-compose; do
        if check_command "$cmd"; then
            print_success "$cmd found"
        else
            print_error "$cmd not found"
            missing=1
        fi
    done

    if [ $missing -eq 1 ]; then
        echo
        print_error "Please install missing prerequisites and try again."
        echo "  - git: https://git-scm.com/"
        echo "  - docker: https://docs.docker.com/get-docker/"
        echo "  - docker-compose: https://docs.docker.com/compose/install/"
        exit 1
    fi

    # Check Docker daemon
    print_step "Checking Docker daemon..."
    if docker info &> /dev/null; then
        print_success "Docker daemon is running"
    else
        print_error "Docker daemon is not running. Please start Docker."
        exit 1
    fi

    # Clone or update repository
    print_step "Setting up repository at $INSTALL_DIR..."
    if [ -d "$INSTALL_DIR" ]; then
        print_warning "Directory exists, updating..."
        cd "$INSTALL_DIR"
        git fetch origin
        git checkout "$BRANCH"
        git pull origin "$BRANCH"
    else
        git clone --branch "$BRANCH" "$REPO_URL" "$INSTALL_DIR"
        cd "$INSTALL_DIR"
    fi
    print_success "Repository ready"

    # Configure environment
    print_step "Configuring environment..."
    if [ ! -f .env ]; then
        cp .env.example .env
        print_success "Created .env from .env.example"
        print_warning "IMPORTANT: Edit .env with secure values before running!"
        echo "  - POSTGRES_PASSWORD (use strong password)"
        echo "  - PHISHGUARD_API_KEY (generate with: openssl rand -hex 32)"
        echo "  - PHISHGUARD_CORS_ORIGINS (your frontend domain)"
    else
        print_warning ".env already exists, skipping"
    fi

    # Build and start
    print_step "Building Docker images (this may take a few minutes)..."
    docker compose build --parallel
    print_success "Images built"

    print_step "Starting services..."
    docker compose up -d
    print_success "Services started"

    # Wait for health
    print_step "Waiting for services to be healthy..."
    local max_wait=120
    local wait=0
    while [ $wait -lt $max_wait ]; do
        if curl -sf http://localhost:8000/api/v1/health > /dev/null 2>&1; then
            print_success "Backend is healthy"
            break
        fi
        sleep 2
        wait=$((wait + 2))
        echo -n "."
    done
    echo

    if [ $wait -ge $max_wait ]; then
        print_warning "Backend health check timed out. Check logs: docker compose logs backend"
    fi

    # Verify frontend
    if curl -sf http://localhost/ > /dev/null 2>&1; then
        print_success "Frontend is accessible"
    else
        print_warning "Frontend may still be starting. Check: docker compose logs frontend"
    fi

    # Final summary
    echo
    echo "=========================================="
    echo "  Installation Complete!"
    echo "=========================================="
    echo
    echo "Access points:"
    echo "  Frontend UI:     http://localhost"
    echo "  Backend API:     http://localhost:8000"
    echo "  API Docs:        http://localhost:8000/docs"
    echo "  Health Check:    http://localhost:8000/api/v1/health"
    echo
    echo "Run demo:"
    echo "  python scripts/demo.py"
    echo
    echo "View logs:"
    echo "  docker compose logs -f"
    echo
    echo "Stop services:"
    echo "  docker compose down"
    echo
    echo "⚠️  Remember to edit .env with production values!"
    echo "   - Strong POSTGRES_PASSWORD"
    echo "   - PHISHGUARD_API_KEY (openssl rand -hex 32)"
    echo "   - Restrict PHISHGUARD_CORS_ORIGINS"
    echo
}

# Run main
main "$@"