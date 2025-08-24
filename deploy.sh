#!/bin/bash

# XTS Wrapper Deployment Script
set -e

echo "🚀 Starting XTS Wrapper deployment..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create required directories
print_status "Creating required directories..."
mkdir -p logs nginx/ssl

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found. Please create one based on .env.production"
    cp .env.production .env
    print_status "Created .env file from .env.production template"
    print_warning "Please update .env file with your actual values before proceeding"
    read -p "Press Enter to continue after updating .env file..."
fi

# Validate environment file
print_status "Validating environment configuration..."
if grep -q "your_production" .env; then
    print_warning "Found placeholder values in .env file"
    print_warning "Please update all 'your_production_*' values with actual credentials"
    exit 1
fi

# Build and start services
print_status "Building Docker images..."
docker-compose build --no-cache

print_status "Starting services..."
docker-compose up -d

# Wait for services to be ready
print_status "Waiting for services to be ready..."
sleep 10

# Check service health
print_status "Checking service health..."
if curl -f http://localhost:8000/xts/health >/dev/null 2>&1; then
    print_status "✅ XTS Wrapper is running successfully!"
else
    print_error "❌ XTS Wrapper health check failed"
    print_status "Checking logs..."
    docker-compose logs xts-wrapper
    exit 1
fi

# Display service URLs
print_status "🎉 Deployment completed successfully!"
echo ""
echo "Service URLs:"
echo "• API Documentation: http://localhost/docs"
echo "• Health Check: http://localhost/xts/health"
echo "• Main API: http://localhost/xts/"
echo ""
echo "Useful commands:"
echo "• View logs: docker-compose logs -f"
echo "• Stop services: docker-compose down"
echo "• Restart: docker-compose restart"
echo "• Update: ./deploy.sh"
echo ""
print_warning "Remember to configure SSL certificates for production use!"
print_warning "Update nginx.conf with your actual domain name"