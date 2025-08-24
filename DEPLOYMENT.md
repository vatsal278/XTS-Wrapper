# XTS Wrapper Deployment Guide

This guide covers deploying the XTS Wrapper API using Docker for production use.

## Prerequisites

- Docker & Docker Compose installed
- Valid XTS API credentials
- Domain name (for production)
- SSL certificates (for production)

## Quick Start

1. **Clone and setup**:
   ```bash
   cd /path/to/XTS-Wrapper
   cp .env.production .env
   ```

2. **Configure environment**:
   Edit `.env` file with your actual credentials:
   ```bash
   XTS_APP_KEY=your_actual_app_key
   XTS_APP_SECRET=your_actual_secret
   INTERNAL_JWT_SECRET=your_secure_32char_jwt_secret
   ```

3. **Deploy**:
   ```bash
   ./deploy.sh
   ```

4. **Test**:
   ```bash
   curl http://localhost/xts/health
   ```

## Architecture

```
Internet → Nginx (Port 80/443) → XTS Wrapper (Port 8000) → Redis (Port 6379)
```

### Services

- **xts-wrapper**: Main FastAPI application
- **redis**: Caching layer
- **nginx**: Reverse proxy with rate limiting

## Configuration

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `XTS_BASE_URL` | XTS API endpoint | `https://developers.symphonyfintech.in` |
| `XTS_APP_KEY` | Your XTS app key | `36f3a3c09f60edf4f2f113` |
| `XTS_APP_SECRET` | Your XTS secret | `Dscn605$Mt` |
| `INTERNAL_JWT_SECRET` | JWT secret (32+ chars) | `your_secure_secret_here` |
| `REDIS_URL` | Redis connection | `redis://redis:6379` |
| `RATE_LIMIT_PER_SECOND` | API rate limit | `5` |

### Production Security

1. **Change default JWT secret**:
   ```bash
   # Generate secure secret
   openssl rand -base64 32
   ```

2. **Configure SSL**:
   - Add certificates to `nginx/ssl/`
   - Uncomment SSL config in `nginx/nginx.conf`
   - Update domain name

3. **Update CORS settings**:
   ```bash
   CORS_ORIGINS=["https://yourdomain.com"]
   ```

## Deployment Commands

### Basic Operations
```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f xts-wrapper

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up -d --build
```

### Health Checks
```bash
# Check API health
curl http://localhost/xts/health

# Check all services
docker-compose ps

# View service logs
docker-compose logs nginx
docker-compose logs redis
```

### Monitoring
```bash
# View real-time logs
docker-compose logs -f

# Check resource usage
docker stats

# View Redis data
docker-compose exec redis redis-cli monitor
```

## External Access

### Option 1: Direct Port Exposure
```yaml
# In docker-compose.yml
services:
  xts-wrapper:
    ports:
      - "8000:8000"  # Direct access
```

### Option 2: Cloud Deployment

#### AWS EC2
1. Launch EC2 instance
2. Install Docker & Docker Compose
3. Configure security group (ports 80, 443)
4. Deploy with domain name

#### DigitalOcean Droplet
1. Create droplet with Docker
2. Configure firewall
3. Setup domain DNS
4. Deploy with SSL

#### Google Cloud Platform
1. Create Compute Engine instance
2. Install Docker
3. Configure firewall rules
4. Deploy application

### Domain & SSL Setup

1. **Point domain to server IP**:
   ```
   A record: yourdomain.com → YOUR_SERVER_IP
   ```

2. **Generate SSL certificate** (Let's Encrypt):
   ```bash
   # Install certbot
   sudo apt install certbot

   # Generate certificate
   sudo certbot certonly --standalone -d yourdomain.com

   # Copy to nginx
   sudo cp /etc/letsencrypt/live/yourdomain.com/fullchain.pem nginx/ssl/your-domain.crt
   sudo cp /etc/letsencrypt/live/yourdomain.com/privkey.pem nginx/ssl/your-domain.key
   ```

3. **Update nginx config**:
   ```nginx
   server_name yourdomain.com;
   ssl_certificate /etc/nginx/ssl/your-domain.crt;
   ssl_certificate_key /etc/nginx/ssl/your-domain.key;
   ```

## Testing Deployment

### Local Testing
```bash
# Health check
curl http://localhost/xts/health

# API docs
curl http://localhost/docs

# Authentication test
curl -X POST http://localhost/xts/session/login \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"forceRefresh": false}'
```

### Production Testing
```bash
# Health check
curl https://yourdomain.com/xts/health

# Load test
ab -n 100 -c 10 https://yourdomain.com/xts/health
```

## Scaling

### Horizontal Scaling
```yaml
# In docker-compose.yml
services:
  xts-wrapper:
    deploy:
      replicas: 3
    # Add load balancer configuration
```

### Vertical Scaling
```yaml
services:
  xts-wrapper:
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 1G
        reservations:
          memory: 512M
```

## Troubleshooting

### Common Issues

1. **Container won't start**:
   ```bash
   docker-compose logs xts-wrapper
   ```

2. **Health check fails**:
   ```bash
   docker-compose exec xts-wrapper curl localhost:8000/xts/health
   ```

3. **Redis connection issues**:
   ```bash
   docker-compose exec redis redis-cli ping
   ```

4. **Permission errors**:
   ```bash
   sudo chown -R $USER:$USER logs/
   ```

### Logs Location
- Application logs: `./logs/`
- Nginx logs: `./logs/nginx/`
- Container logs: `docker-compose logs`

## Security Checklist

- [ ] Changed default JWT secret
- [ ] Configured SSL certificates
- [ ] Updated CORS origins
- [ ] Set up rate limiting
- [ ] Configured firewall
- [ ] Regular security updates

## Support

For issues:
1. Check logs: `docker-compose logs -f`
2. Verify configuration: `.env` file
3. Test components individually
4. Check XTS API status during market hours