# Rako MQTT Bridge Add-on Installation Guide

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Home Assistant Add-on Installation](#home-assistant-add-on-installation)
3. [Configuration](#configuration) 
4. [Post-Installation Setup](#post-installation-setup)
5. [Development Setup](#development-setup)
6. [Troubleshooting](#troubleshooting)

## Prerequisites

### Home Assistant Requirements

- **Home Assistant Version**: 2024.1.0 or later
- **Installation Type**: Home Assistant OS, Supervised, Container, or Core
- **MQTT Integration**: Home Assistant MQTT integration must be configured
- **Add-on Support**: Home Assistant Supervisor must be available

### Network Requirements

- **Network Access**: Home Assistant host must reach Rako bridge via UDP
- **Same Network**: Rako bridge and HA should be on same network segment  
- **UDP Port 9761**: Must be accessible for bridge discovery and communication
- **Firewall**: No blocking of UDP broadcast traffic

### Rako System Requirements

- **Rako Bridge**: Operational RA-BRIDGE device
- **Bridge Configuration**: XML configuration accessible via HTTP
- **Network Configuration**: Bridge must be network accessible and configured

## Development Setup

1. Clone the repository:
```bash
git clone https://github.com/yourusername/rako-mqtt-bridge.git
cd rako-mqtt-bridge
```

2. Install PHP dependencies:
```bash
composer install
```

3. Install Node.js dependencies:
```bash
npm install
```

4. Set up environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

5. Initialize the database:
```bash
php bin/console migrate
```

6. Start development servers:
```bash
# Terminal 1 - PHP server
php bin/server.php

# Terminal 2 - Vite dev server
npm run dev
```

7. Verify installation:
```bash
# Run health check
php bin/console health:check

# Run tests
composer test
```

## Production Deployment

### Method 1: Docker (Recommended)

1. Prepare deployment directory:
```bash
mkdir rako-mqtt-bridge
cd rako-mqtt-bridge
```

2. Create docker-compose configuration:
```bash
# Download docker-compose.yml and .env.example
wget https://raw.githubusercontent.com/yourusername/rako-mqtt-bridge/main/docker-compose.yml
wget https://raw.githubusercontent.com/yourusername/rako-mqtt-bridge/main/.env.example
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with production settings
```

4. Start services:
```bash
docker-compose up -d
```

### Method 2: Manual Installation

1. System preparation:
```bash
# Install required packages
sudo apt-get update
sudo apt-get install -y \
    php8.1-cli \
    php8.1-mbstring \
    php8.1-xml \
    php8.1-sqlite3 \
    nginx \
    supervisor
```

2. Application setup:
```bash
# Create application directory
sudo mkdir -p /opt/rako-mqtt-bridge
sudo chown $(whoami):$(whoami) /opt/rako-mqtt-bridge

# Clone repository
git clone https://github.com/yourusername/rako-mqtt-bridge.git /opt/rako-mqtt-bridge
cd /opt/rako-mqtt-bridge

# Install dependencies
composer install --no-dev --optimize-autoloader
npm install
npm run build

# Set up environment
cp .env.example .env
# Edit .env with production settings

# Initialize database
php bin/console migrate
```

3. Configure Supervisor:
```bash
sudo cp deployment/supervisor/rako-mqtt-bridge.conf /etc/supervisor/conf.d/
sudo supervisorctl reread
sudo supervisorctl update
```

4. Configure Nginx:
```bash
sudo cp deployment/nginx/rako-mqtt-bridge.conf /etc/nginx/sites-available/
sudo ln -s /etc/nginx/sites-available/rako-mqtt-bridge.conf /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Docker Deployment

### Single-node Deployment

1. Basic deployment:
```bash
docker-compose up -d
```

2. Scale application:
```bash
docker-compose up -d --scale app=2
```

### High-availability Deployment

1. Create Docker Swarm:
```bash
docker swarm init
```

2. Deploy stack:
```bash
docker stack deploy -c docker-compose.yml -c docker-compose.prod.yml rako-mqtt
```

3. Verify deployment:
```bash
docker stack ps rako-mqtt
```

## Configuration

### Essential Environment Variables

```bash
# Rako Configuration
RAKO_HOST=192.168.1.100    # Required: Rako bridge IP
RAKO_PORT=9761             # Required: Rako bridge port

# MQTT Configuration
MQTT_HOST=localhost        # Required: MQTT broker host
MQTT_PORT=1883            # Required: MQTT broker port
MQTT_USERNAME=            # Optional: MQTT username
MQTT_PASSWORD=            # Optional: MQTT password

# Web Interface
WEB_PORT=8080            # Required: Web interface port
WS_PORT=8081             # Required: WebSocket port

# Security
API_TOKEN=               # Required: Generate with bin/console token:generate
ALLOWED_IPS=            # Optional: Comma-separated IP addresses
```

### SSL Configuration

1. Using Let's Encrypt:
```bash
# Install certbot
sudo apt-get install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d your-domain.com
```

2. Using self-signed certificate:
```bash
# Generate certificate
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout /etc/ssl/private/rako-mqtt-bridge.key \
    -out /etc/ssl/certs/rako-mqtt-bridge.crt
```

### Database Configuration

```bash
# SQLite (default)
STORAGE_PATH=storage      # Database and logs location

# Optional: MySQL
DB_CONNECTION=mysql
DB_HOST=localhost
DB_PORT=3306
DB_DATABASE=rako_mqtt
DB_USERNAME=user
DB_PASSWORD=password
```

## Troubleshooting

### Common Issues

1. Connection Issues
```bash
# Check Rako bridge connectivity
ping ${RAKO_HOST}

# Test MQTT connectivity
mosquitto_sub -h ${MQTT_HOST} -p ${MQTT_PORT} -t 'test'
```

2. Permission Issues
```bash
# Fix storage permissions
sudo chown -R www-data:www-data storage/
sudo chmod -R 775 storage/
```

3. WebSocket Issues
```bash
# Check WebSocket port
sudo netstat -tulpn | grep ${WS_PORT}

# Test WebSocket
wscat -c ws://localhost:${WS_PORT}
```

### Log Locations

```bash
# Application logs
tail -f storage/logs/app.log

# Supervisor logs
sudo tail -f /var/log/supervisor/rako-mqtt-bridge*.log

# Nginx logs
sudo tail -f /var/log/nginx/rako-mqtt-bridge-error.log
```

### Health Checks

```bash
# Check application health
php bin/console health:check

# Check components
php bin/console status

# View metrics
curl http://localhost:9100/metrics
```

### Backup and Restore

1. Create backup:
```bash
php bin/console backup:create

# With custom path
php bin/console backup:create --path=/path/to/backup.sqlite
```

2. Restore from backup:
```bash
php bin/console backup:restore /path/to/backup.sqlite
```

### Recovery Steps

1. Application not starting:
```bash
# Check logs
tail -f storage/logs/app.log

# Verify configuration
php bin/console config:validate

# Reset database
php bin/console migrate:fresh
```

2. Bridge connection issues:
```bash
# Reset connections
php bin/console bridge:reset

# Force rediscovery
php bin/console device:discover --force
```

3. Performance issues:
```bash
# Clear cache
php bin/console cache:clear

# Optimize database
php bin/console db:optimize

# Monitor resource usage
php bin/console monitor:resources
```
