# Rako MQTT Bridge - Production Deployment Guide

## Overview

This guide covers enterprise-grade deployment of the Rako MQTT Bridge in production environments, including high availability, scalability, monitoring, and maintenance strategies for mission-critical installations.

## Production Architecture Patterns

### Single Instance Deployment

#### Architecture Overview
```mermaid
graph TB
    subgraph "Production Environment"
        HA[Home Assistant]
        MQTT[MQTT Broker]
        Bridge[Rako MQTT Bridge]
        Monitor[Monitoring Stack]
    end
    
    subgraph "Network Infrastructure"
        FW[Firewall]
        SW[Network Switch]
        Router[Router]
    end
    
    subgraph "Rako System"
        RB[Rako Bridge]
        Devices[Rako Devices]
    end
    
    HA --> MQTT
    MQTT --> Bridge
    Bridge --> RB
    RB --> Devices
    Monitor --> HA
    Monitor --> MQTT
    Monitor --> Bridge
    
    FW --> SW
    SW --> Router
```

#### Configuration Requirements
- **CPU**: 2+ vCPUs recommended for production
- **Memory**: 4GB+ RAM for Home Assistant + Bridge
- **Storage**: 32GB+ SSD with regular backups
- **Network**: Gigabit Ethernet, redundant connections recommended
- **OS**: Home Assistant OS or Linux with Docker

### High Availability Deployment

#### Active-Passive HA Architecture
```mermaid
graph TB
    subgraph "Primary Site"
        HA1[Home Assistant Primary]
        MQTT1[MQTT Primary]
        Bridge1[Bridge Primary]
        LB[Load Balancer]
    end
    
    subgraph "Secondary Site"
        HA2[Home Assistant Secondary]
        MQTT2[MQTT Secondary]  
        Bridge2[Bridge Secondary]
    end
    
    subgraph "Shared Storage"
        NFS[NFS/iSCSI Storage]
    end
    
    subgraph "Monitoring"
        Mon[Monitoring Stack]
        Alert[Alerting]
    end
    
    HA1 -.->|Heartbeat| HA2
    MQTT1 -.->|Replication| MQTT2
    Bridge1 -.->|Failover| Bridge2
    
    HA1 --> NFS
    HA2 --> NFS
    
    Mon --> HA1
    Mon --> HA2
    Alert --> Mon
```

#### Multi-Bridge Load Distribution
```yaml
# High availability configuration
high_availability:
  enabled: true
  mode: "active_passive"  # active_passive | active_active | load_balanced
  
  # Primary instance configuration
  primary:
    host: "192.168.1.10"
    rako_bridge_host: "192.168.1.100"
    priority: 100
    health_check_interval: 30
    
  # Secondary instance configuration  
  secondary:
    host: "192.168.1.11"
    rako_bridge_host: "192.168.1.100"  # Same bridge, different controller
    priority: 90
    health_check_interval: 30
    
  # Failover configuration
  failover:
    timeout: 60                    # Failover timeout (seconds)
    health_check_failures: 3       # Failures before failover
    auto_recovery: true            # Automatic failback
    recovery_delay: 300            # Delay before failback (seconds)
    
  # Virtual IP for seamless failover
  virtual_ip:
    enabled: true
    ip_address: "192.168.1.50"
    interface: "eth0"
    keepalived_config: "/etc/keepalived/keepalived.conf"
```

## Production Installation

### Prerequisites Checklist

#### Infrastructure Requirements
```bash
# Infrastructure validation script
#!/bin/bash

echo "=== Production Deployment Prerequisites ==="

# Check 1: Hardware Resources
echo "1. Hardware Resources:"
echo "   CPU Cores: $(nproc)"
echo "   Total Memory: $(free -h | awk '/^Mem:/ {print $2}')"
echo "   Available Disk: $(df -h / | awk 'NR==2 {print $4}')"

# Check 2: Network Configuration
echo "2. Network Configuration:"
echo "   IP Address: $(hostname -I | awk '{print $1}')"
echo "   Gateway: $(ip route | grep default | awk '{print $3}')"
echo "   DNS Servers: $(cat /etc/resolv.conf | grep nameserver | awk '{print $2}' | tr '\n' ' ')"

# Check 3: Operating System
echo "3. Operating System:"
echo "   OS: $(lsb_release -d 2>/dev/null | cut -f2 || uname -a)"
echo "   Kernel: $(uname -r)"
echo "   Uptime: $(uptime -p)"

# Check 4: Docker Environment
echo "4. Docker Environment:"
if command -v docker &> /dev/null; then
    echo "   Docker Version: $(docker --version)"
    echo "   Docker Status: $(systemctl is-active docker)"
else
    echo "   Docker: Not installed"
fi

# Check 5: Network Connectivity
echo "5. Network Connectivity Tests:"
echo "   Internet: $(ping -c 1 8.8.8.8 >/dev/null 2>&1 && echo "OK" || echo "FAILED")"
echo "   GitHub: $(ping -c 1 github.com >/dev/null 2>&1 && echo "OK" || echo "FAILED")"

# Check 6: Required Ports
echo "6. Port Availability:"
for port in 8123 1883 9761; do
    if ss -tlnp | grep -q ":$port "; then
        echo "   Port $port: In use"
    else
        echo "   Port $port: Available"
    fi
done

echo "=== Prerequisites Check Complete ==="
```

#### Network Security Configuration
```bash
# Production firewall configuration
#!/bin/bash

# UFW firewall rules for production deployment
echo "Configuring production firewall rules..."

# Reset firewall to default deny
ufw --force reset
ufw default deny incoming
ufw default allow outgoing

# SSH access (restrict to management network)
ufw allow from 192.168.100.0/24 to any port 22

# Home Assistant (restrict to internal network)
ufw allow from 192.168.1.0/24 to any port 8123

# MQTT (internal network only)
ufw allow from 192.168.1.0/24 to any port 1883
ufw allow from 192.168.1.0/24 to any port 8883  # MQTT over SSL

# Rako Bridge communication
ufw allow from 192.168.1.100 to any port 9761
ufw allow to 192.168.1.100 port 9761

# Monitoring (Prometheus/Grafana access)
ufw allow from 192.168.100.0/24 to any port 3000  # Grafana
ufw allow from 192.168.100.0/24 to any port 9090  # Prometheus

# NTP for time synchronization
ufw allow out 123

# Enable firewall
ufw --force enable

echo "Firewall configured for production deployment"
```

### Production Installation Steps

#### Step 1: System Preparation
```bash
# Production system preparation script
#!/bin/bash

set -e

echo "=== Production System Preparation ==="

# Update system packages
echo "1. Updating system packages..."
apt update && apt upgrade -y

# Install required packages
echo "2. Installing required packages..."
apt install -y \
    curl \
    wget \
    git \
    unzip \
    htop \
    iotop \
    net-tools \
    tcpdump \
    ntp \
    logrotate \
    fail2ban \
    ufw \
    certbot

# Configure NTP for accurate time synchronization
echo "3. Configuring NTP..."
systemctl enable ntp
systemctl start ntp

# Configure log rotation
echo "4. Configuring log rotation..."
cat > /etc/logrotate.d/rako-bridge << EOF
/var/log/rako/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 root root
    postrotate
        systemctl reload rsyslog >/dev/null 2>&1 || true
    endscript
}
EOF

# Create application directories
echo "5. Creating application directories..."
mkdir -p /opt/rako-bridge/{config,logs,backups}
mkdir -p /var/log/rako
mkdir -p /etc/ssl/rako

# Set appropriate permissions
chown -R homeassistant:homeassistant /opt/rako-bridge
chmod 755 /opt/rako-bridge
chmod 750 /opt/rako-bridge/config

echo "System preparation complete"
```

#### Step 2: SSL Certificate Setup
```bash
# SSL certificate setup for production
#!/bin/bash

DOMAIN="ha.company.com"
EMAIL="admin@company.com"

echo "=== SSL Certificate Setup ==="

# Generate Let's Encrypt certificate
echo "1. Generating SSL certificate..."
certbot certonly --standalone \
    --email $EMAIL \
    --agree-tos \
    --no-eff-email \
    -d $DOMAIN

# Copy certificates to application directory
echo "2. Installing certificates..."
cp /etc/letsencrypt/live/$DOMAIN/fullchain.pem /etc/ssl/rako/
cp /etc/letsencrypt/live/$DOMAIN/privkey.pem /etc/ssl/rako/
chown homeassistant:homeassistant /etc/ssl/rako/*
chmod 600 /etc/ssl/rako/*

# Setup automatic renewal
echo "3. Setting up automatic renewal..."
cat > /etc/cron.d/certbot << EOF
# Renew Let's Encrypt certificates
0 2 * * 0 root certbot renew --quiet --post-hook "systemctl restart homeassistant"
EOF

echo "SSL certificate setup complete"
```

#### Step 3: Home Assistant Production Installation
```yaml
# production-configuration.yaml
# Home Assistant production configuration

# Core configuration
homeassistant:
  name: "Production Home"
  latitude: !secret latitude
  longitude: !secret longitude
  elevation: !secret elevation
  unit_system: metric
  time_zone: "UTC"
  external_url: "https://ha.company.com"
  internal_url: "http://192.168.1.10:8123"
  
# Database configuration (PostgreSQL for production)
recorder:
  db_url: "postgresql://ha_user:secure_password@192.168.1.20:5432/homeassistant"
  auto_purge: true
  purge_keep_days: 30
  commit_interval: 5
  
# MQTT configuration with SSL
mqtt:
  broker: "192.168.1.15"
  port: 8883
  username: !secret mqtt_username
  password: !secret mqtt_password
  certificate: "/etc/ssl/rako/fullchain.pem"
  protocol: "3.1.1"
  keepalive: 60
  
# Logger configuration for production
logger:
  default: warning
  logs:
    homeassistant.core: info
    homeassistant.components.mqtt: info
    custom_components.rako: debug  # Adjust as needed

# HTTP configuration with SSL
http:
  ssl_certificate: /etc/ssl/rako/fullchain.pem
  ssl_key: /etc/ssl/rako/privkey.pem
  server_host: 0.0.0.0
  server_port: 8123
  use_x_forwarded_for: true
  trusted_proxies:
    - 192.168.1.5   # Load balancer IP
    - 127.0.0.1
    - ::1
    
# Security configuration
auth:
  providers:
    - type: homeassistant
    - type: trusted_networks
      trusted_networks:
        - 192.168.1.0/24
      allow_bypass_login: false

# System health monitoring
system_health:

# Prometheus metrics for monitoring
prometheus:
  namespace: homeassistant
```

#### Step 4: MQTT Broker Production Setup
```yaml
# mosquitto-production.conf
# Mosquitto MQTT broker production configuration

# Network configuration
listener 1883 192.168.1.15
listener 8883 192.168.1.15

# SSL/TLS configuration
cafile /etc/ssl/rako/ca.crt
certfile /etc/ssl/rako/server.crt  
keyfile /etc/ssl/rako/server.key
require_certificate false
use_identity_as_username false

# Authentication
auth_plugin /usr/lib/mosquitto_auth.so
auth_opt_backends files
auth_opt_password_file /etc/mosquitto/passwd
auth_opt_acl_file /etc/mosquitto/acl.conf

# Logging
log_dest file /var/log/mosquitto/mosquitto.log
log_type all
connection_messages true
log_timestamp true

# Persistence
persistence true
persistence_location /var/lib/mosquitto/
autosave_interval 300
autosave_on_changes false

# Connection limits
max_connections 1000
max_inflight_messages 100
max_queued_messages 1000

# Security settings
allow_anonymous false
```

#### Step 5: Rako MQTT Bridge Production Configuration
```yaml
# Production bridge configuration
environment: "production"

# Network configuration
network:
  rako_bridge_host: "192.168.1.100"
  rako_bridge_port: 9761
  discovery_timeout: 10
  command_timeout: 5
  max_retries: 3
  connection_pool_size: 10
  
# MQTT configuration
mqtt:
  host: "192.168.1.15"
  port: 8883
  username: "rako_bridge"
  password: "secure_production_password"
  client_id: "rako_bridge_prod_001"
  keepalive: 60
  qos: 1
  use_tls: true
  ca_cert: "/etc/ssl/rako/ca.crt"
  
# Logging configuration
logging:
  level: "INFO"
  console_output: true
  file_output: true
  log_file: "/var/log/rako/bridge.log"
  max_file_size: "10MB"
  backup_count: 10
  
# Performance configuration
performance:
  message_queue_size: 1000
  batch_processing: true
  batch_size: 10
  batch_timeout: 100
  worker_threads: 4
  connection_pooling: true
  cleanup_interval: 300
  
# Security configuration
security:
  allowed_subnets:
    - "192.168.1.0/24"
  rate_limiting:
    enabled: true
    max_commands_per_minute: 100
    burst_limit: 20
    
# Monitoring configuration
monitoring:
  health_check_enabled: true
  health_check_interval: 30
  metrics_enabled: true
  metrics_port: 9100
  
# High availability configuration
high_availability:
  enabled: false  # Set to true for HA deployment
  node_id: "primary"
  cluster_nodes:
    - "192.168.1.10"
    - "192.168.1.11"
```

## Container Orchestration

### Docker Compose Production Setup

#### Complete Production Stack
```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  homeassistant:
    image: ghcr.io/home-assistant/home-assistant:stable
    container_name: homeassistant_prod
    restart: unless-stopped
    privileged: true
    network_mode: host
    volumes:
      - /opt/homeassistant/config:/config
      - /etc/ssl/rako:/etc/ssl/rako:ro
      - /etc/localtime:/etc/localtime:ro
    environment:
      - TZ=UTC
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8123"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  mosquitto:
    image: eclipse-mosquitto:latest
    container_name: mosquitto_prod
    restart: unless-stopped
    ports:
      - "1883:1883"
      - "8883:8883"
    volumes:
      - /opt/mosquitto/config:/mosquitto/config
      - /opt/mosquitto/data:/mosquitto/data
      - /opt/mosquitto/log:/mosquitto/log
      - /etc/ssl/rako:/mosquitto/certs:ro
    healthcheck:
      test: ["CMD", "mosquitto_pub", "-h", "localhost", "-t", "health", "-m", "ping"]
      interval: 30s
      timeout: 5s
      retries: 3
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  rako-bridge:
    image: ghcr.io/errrrata/rakomqtt:latest
    container_name: rako_bridge_prod
    restart: unless-stopped
    network_mode: host
    depends_on:
      - mosquitto
      - homeassistant
    volumes:
      - /opt/rako-bridge/config:/config
      - /opt/rako-bridge/logs:/app/logs
      - /etc/ssl/rako:/etc/ssl/rako:ro
      - /etc/localtime:/etc/localtime:ro
    environment:
      - CONFIG_FILE=/config/production.yaml
      - LOG_LEVEL=INFO
    healthcheck:
      test: ["CMD", "python", "-m", "rako_mqtt_bridge", "--health-check"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 30s
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"

  # Monitoring stack
  prometheus:
    image: prom/prometheus:latest
    container_name: prometheus_prod
    restart: unless-stopped
    ports:
      - "9090:9090"
    volumes:
      - /opt/monitoring/prometheus:/etc/prometheus
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--storage.tsdb.retention.time=200h'
      - '--web.enable-lifecycle'

  grafana:
    image: grafana/grafana:latest
    container_name: grafana_prod
    restart: unless-stopped
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - /opt/monitoring/grafana:/etc/grafana/provisioning
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=secure_admin_password
      - GF_USERS_ALLOW_SIGN_UP=false
      - GF_INSTALL_PLUGINS=grafana-clock-panel,grafana-simple-json-datasource

volumes:
  prometheus_data:
  grafana_data:

networks:
  default:
    driver: bridge
```

#### Production Deployment Script
```bash
# deploy-production.sh
#!/bin/bash

set -e

DEPLOYMENT_DIR="/opt/rako-deployment"
BACKUP_DIR="/opt/backups"
LOG_FILE="/var/log/rako/deployment.log"

log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $LOG_FILE
}

# Pre-deployment checks
log_message "Starting pre-deployment checks..."

# Check disk space (minimum 5GB free)
AVAILABLE_SPACE=$(df /opt --output=avail | tail -1)
if [ $AVAILABLE_SPACE -lt 5242880 ]; then
    log_message "ERROR: Insufficient disk space. Need at least 5GB free."
    exit 1
fi

# Check network connectivity
if ! ping -c 1 192.168.1.100 > /dev/null 2>&1; then
    log_message "ERROR: Cannot reach Rako Bridge at 192.168.1.100"
    exit 1
fi

# Backup existing configuration
log_message "Creating backup of existing configuration..."
BACKUP_NAME="backup_$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR/$BACKUP_NAME

if [ -d "/opt/homeassistant" ]; then
    tar -czf $BACKUP_DIR/$BACKUP_NAME/homeassistant_config.tar.gz -C /opt homeassistant/config
fi

if [ -d "/opt/rako-bridge" ]; then
    tar -czf $BACKUP_DIR/$BACKUP_NAME/rako_bridge_config.tar.gz -C /opt rako-bridge
fi

# Deploy new configuration
log_message "Deploying production configuration..."

# Create directory structure
mkdir -p /opt/{homeassistant/config,mosquitto/{config,data,log},rako-bridge/{config,logs},monitoring/{prometheus,grafana}}

# Set permissions
chown -R homeassistant:homeassistant /opt/homeassistant
chown -R 1883:1883 /opt/mosquitto
chown -R 472:472 /opt/monitoring/grafana

# Deploy configuration files
cp $DEPLOYMENT_DIR/homeassistant/configuration.yaml /opt/homeassistant/config/
cp $DEPLOYMENT_DIR/mosquitto/mosquitto.conf /opt/mosquitto/config/
cp $DEPLOYMENT_DIR/rako-bridge/production.yaml /opt/rako-bridge/config/

# Deploy monitoring configuration
cp -r $DEPLOYMENT_DIR/monitoring/prometheus/* /opt/monitoring/prometheus/
cp -r $DEPLOYMENT_DIR/monitoring/grafana/* /opt/monitoring/grafana/

# Start services
log_message "Starting services..."
cd $DEPLOYMENT_DIR
docker-compose -f docker-compose.prod.yml up -d

# Wait for services to start
log_message "Waiting for services to start..."
sleep 30

# Verify deployment
log_message "Verifying deployment..."
HEALTH_CHECK_PASSED=0

# Check Home Assistant
if curl -f -s http://localhost:8123 > /dev/null; then
    log_message "✓ Home Assistant is responding"
    ((HEALTH_CHECK_PASSED++))
else
    log_message "✗ Home Assistant health check failed"
fi

# Check MQTT
if docker exec mosquitto_prod mosquitto_pub -h localhost -t test -m ping > /dev/null 2>&1; then
    log_message "✓ MQTT broker is responding"
    ((HEALTH_CHECK_PASSED++))
else
    log_message "✗ MQTT broker health check failed"
fi

# Check Rako Bridge
if docker exec rako_bridge_prod python -m rako_mqtt_bridge --health-check > /dev/null 2>&1; then
    log_message "✓ Rako Bridge is responding"
    ((HEALTH_CHECK_PASSED++))
else
    log_message "✗ Rako Bridge health check failed"
fi

# Check monitoring
if curl -f -s http://localhost:9090/-/healthy > /dev/null; then
    log_message "✓ Prometheus is responding"
    ((HEALTH_CHECK_PASSED++))
else
    log_message "✗ Prometheus health check failed"
fi

if curl -f -s http://localhost:3000/api/health > /dev/null; then
    log_message "✓ Grafana is responding"
    ((HEALTH_CHECK_PASSED++))
else
    log_message "✗ Grafana health check failed"
fi

# Deployment summary
if [ $HEALTH_CHECK_PASSED -eq 5 ]; then
    log_message "🎉 Deployment completed successfully! All services are healthy."
    exit 0
else
    log_message "⚠ Deployment completed with issues. $HEALTH_CHECK_PASSED/5 services healthy."
    log_message "Check individual service logs for details."
    exit 1
fi
```

### Kubernetes Deployment

#### Production Kubernetes Manifests
```yaml
# k8s-namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: rako-system
  labels:
    name: rako-system

---
# k8s-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: rako-bridge-config
  namespace: rako-system
data:
  production.yaml: |
    environment: "production"
    network:
      rako_bridge_host: "192.168.1.100"
      rako_bridge_port: 9761
    mqtt:
      host: "mosquitto-service"
      port: 1883
      username: "rako_bridge"
      password: "secure_password"
    logging:
      level: "INFO"
      console_output: true
    performance:
      message_queue_size: 1000
      batch_processing: true

---
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rako-bridge
  namespace: rako-system
  labels:
    app: rako-bridge
spec:
  replicas: 1
  selector:
    matchLabels:
      app: rako-bridge
  template:
    metadata:
      labels:
        app: rako-bridge
    spec:
      containers:
      - name: rako-bridge
        image: ghcr.io/errrrata/rakomqtt:latest
        ports:
        - containerPort: 9100  # Metrics port
        env:
        - name: CONFIG_FILE
          value: "/config/production.yaml"
        volumeMounts:
        - name: config
          mountPath: /config
        - name: logs
          mountPath: /app/logs
        livenessProbe:
          httpGet:
            path: /health
            port: 9100
          initialDelaySeconds: 30
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 9100
          initialDelaySeconds: 15
          periodSeconds: 10
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "500m"
      volumes:
      - name: config
        configMap:
          name: rako-bridge-config
      - name: logs
        emptyDir: {}

---
# k8s-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: rako-bridge-service
  namespace: rako-system
  labels:
    app: rako-bridge
spec:
  selector:
    app: rako-bridge
  ports:
  - name: metrics
    port: 9100
    targetPort: 9100
  type: ClusterIP

---
# k8s-servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: rako-bridge-monitor
  namespace: rako-system
  labels:
    app: rako-bridge
spec:
  selector:
    matchLabels:
      app: rako-bridge
  endpoints:
  - port: metrics
    interval: 30s
    path: /metrics
```

## Load Balancing and Scaling

### HAProxy Configuration
```
# haproxy.cfg for Rako MQTT Bridge load balancing
global
    daemon
    maxconn 4096
    log stdout local0 info

defaults
    mode http
    timeout connect 5000ms
    timeout client 50000ms
    timeout server 50000ms
    option httplog
    
# Home Assistant frontend load balancing
frontend ha_frontend
    bind *:80
    bind *:443 ssl crt /etc/ssl/rako/ha.pem
    redirect scheme https if !{ ssl_fc }
    default_backend ha_backend
    
backend ha_backend
    balance roundrobin
    option httpchk GET /
    http-check expect status 200
    server ha1 192.168.1.10:8123 check
    server ha2 192.168.1.11:8123 check backup

# MQTT load balancing  
frontend mqtt_frontend
    mode tcp
    bind *:1883
    default_backend mqtt_backend
    
backend mqtt_backend
    mode tcp
    balance leastconn
    option tcp-check
    server mqtt1 192.168.1.15:1883 check
    server mqtt2 192.168.1.16:1883 check backup

# Statistics interface
stats enable
stats uri /stats
stats realm HAProxy\ Statistics
stats auth admin:secure_password
```

### Scaling Strategies

#### Horizontal Scaling
```yaml
# Horizontal scaling configuration
scaling:
  enabled: true
  strategy: "horizontal"
  
  # Auto-scaling parameters
  min_replicas: 2
  max_replicas: 5
  target_cpu_utilization: 70
  target_memory_utilization: 80
  
  # Load distribution
  load_balancer:
    algorithm: "round_robin"  # round_robin|least_connections|hash
    health_checks: true
    session_affinity: false   # MQTT doesn't require session affinity
    
  # Regional distribution
  regions:
    primary: "us-west-1"
    secondary: "us-east-1"
    
  # Data consistency
  data_synchronization:
    enabled: true
    sync_interval: 30
    conflict_resolution: "timestamp"
```

## Backup and Recovery

### Automated Backup System
```bash
# automated-backup.sh
#!/bin/bash

BACKUP_BASE="/opt/backups"
RETENTION_DAYS=30
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$BACKUP_BASE/backup_$DATE"

# Create backup directory
mkdir -p $BACKUP_DIR

# Database backup
echo "Backing up Home Assistant database..."
pg_dump -h 192.168.1.20 -U ha_user homeassistant | gzip > $BACKUP_DIR/homeassistant_db.sql.gz

# Configuration backup
echo "Backing up configurations..."
tar -czf $BACKUP_DIR/homeassistant_config.tar.gz -C /opt homeassistant/config
tar -czf $BACKUP_DIR/mosquitto_config.tar.gz -C /opt mosquitto
tar -czf $BACKUP_DIR/rako_bridge_config.tar.gz -C /opt rako-bridge

# SSL certificates backup
echo "Backing up SSL certificates..."
tar -czf $BACKUP_DIR/ssl_certificates.tar.gz -C /etc/ssl rako

# Docker volumes backup
echo "Backing up Docker volumes..."
docker run --rm -v prometheus_data:/data -v $BACKUP_DIR:/backup alpine tar -czf /backup/prometheus_data.tar.gz -C /data .
docker run --rm -v grafana_data:/data -v $BACKUP_DIR:/backup alpine tar -czf /backup/grafana_data.tar.gz -C /data .

# Create backup manifest
echo "Creating backup manifest..."
cat > $BACKUP_DIR/manifest.txt << EOF
Backup Date: $(date)
Backup Type: Full System Backup
Components:
- Home Assistant Database
- Home Assistant Configuration
- Mosquitto Configuration  
- Rako Bridge Configuration
- SSL Certificates
- Prometheus Data
- Grafana Data

File Checksums:
$(cd $BACKUP_DIR && sha256sum *.gz *.txt)
EOF

# Compress entire backup
echo "Compressing backup..."
tar -czf $BACKUP_BASE/backup_$DATE.tar.gz -C $BACKUP_BASE backup_$DATE
rm -rf $BACKUP_DIR

# Upload to remote storage (optional)
if command -v aws &> /dev/null; then
    echo "Uploading to S3..."
    aws s3 cp $BACKUP_BASE/backup_$DATE.tar.gz s3://company-backups/rako-bridge/
fi

# Cleanup old backups
echo "Cleaning up old backups..."
find $BACKUP_BASE -name "backup_*.tar.gz" -mtime +$RETENTION_DAYS -delete

echo "Backup completed: backup_$DATE.tar.gz"
```

### Disaster Recovery Procedures
```bash
# disaster-recovery.sh
#!/bin/bash

BACKUP_FILE="$1"
RECOVERY_MODE="$2"  # full|config|data

if [ -z "$BACKUP_FILE" ]; then
    echo "Usage: $0 <backup_file> [full|config|data]"
    exit 1
fi

RECOVERY_MODE=${RECOVERY_MODE:-full}
TEMP_DIR="/tmp/recovery_$(date +%s)"

echo "=== Disaster Recovery Started ==="
echo "Backup file: $BACKUP_FILE"
echo "Recovery mode: $RECOVERY_MODE"
echo "Recovery directory: $TEMP_DIR"

# Extract backup
mkdir -p $TEMP_DIR
tar -xzf $BACKUP_FILE -C $TEMP_DIR

BACKUP_DIR=$(find $TEMP_DIR -name "backup_*" -type d | head -1)

if [ ! -d "$BACKUP_DIR" ]; then
    echo "Error: Invalid backup file"
    exit 1
fi

# Stop services
echo "Stopping services..."
docker-compose -f /opt/rako-deployment/docker-compose.prod.yml down

case $RECOVERY_MODE in
    "full")
        echo "Performing full system recovery..."
        
        # Restore database
        echo "Restoring database..."
        dropdb -h 192.168.1.20 -U postgres homeassistant --if-exists
        createdb -h 192.168.1.20 -U postgres -O ha_user homeassistant
        gunzip -c $BACKUP_DIR/homeassistant_db.sql.gz | psql -h 192.168.1.20 -U ha_user homeassistant
        
        # Restore configurations
        echo "Restoring configurations..."
        rm -rf /opt/homeassistant/config/*
        tar -xzf $BACKUP_DIR/homeassistant_config.tar.gz -C /opt
        
        rm -rf /opt/mosquitto/*  
        tar -xzf $BACKUP_DIR/mosquitto_config.tar.gz -C /opt
        
        rm -rf /opt/rako-bridge/*
        tar -xzf $BACKUP_DIR/rako_bridge_config.tar.gz -C /opt
        
        # Restore SSL certificates
        echo "Restoring SSL certificates..."
        rm -rf /etc/ssl/rako/*
        tar -xzf $BACKUP_DIR/ssl_certificates.tar.gz -C /etc/ssl
        
        # Restore Docker volumes
        echo "Restoring Docker volumes..."
        docker volume rm prometheus_data grafana_data 2>/dev/null || true
        docker volume create prometheus_data
        docker volume create grafana_data
        
        docker run --rm -v prometheus_data:/data -v $BACKUP_DIR:/backup alpine tar -xzf /backup/prometheus_data.tar.gz -C /data
        docker run --rm -v grafana_data:/data -v $BACKUP_DIR:/backup alpine tar -xzf /backup/grafana_data.tar.gz -C /data
        ;;
        
    "config")
        echo "Performing configuration-only recovery..."
        tar -xzf $BACKUP_DIR/homeassistant_config.tar.gz -C /opt
        tar -xzf $BACKUP_DIR/mosquitto_config.tar.gz -C /opt  
        tar -xzf $BACKUP_DIR/rako_bridge_config.tar.gz -C /opt
        ;;
        
    "data")
        echo "Performing data-only recovery..."
        gunzip -c $BACKUP_DIR/homeassistant_db.sql.gz | psql -h 192.168.1.20 -U ha_user homeassistant
        docker run --rm -v prometheus_data:/data -v $BACKUP_DIR:/backup alpine tar -xzf /backup/prometheus_data.tar.gz -C /data
        ;;
esac

# Set permissions
echo "Setting permissions..."
chown -R homeassistant:homeassistant /opt/homeassistant
chown -R 1883:1883 /opt/mosquitto
chmod 600 /etc/ssl/rako/*

# Start services
echo "Starting services..."
docker-compose -f /opt/rako-deployment/docker-compose.prod.yml up -d

# Wait and verify
echo "Waiting for services to start..."
sleep 60

# Verify recovery
echo "Verifying recovery..."
curl -f http://localhost:8123 && echo "✓ Home Assistant OK" || echo "✗ Home Assistant failed"
docker exec mosquitto_prod mosquitto_pub -h localhost -t test -m ping && echo "✓ MQTT OK" || echo "✗ MQTT failed"

# Cleanup
rm -rf $TEMP_DIR

echo "=== Disaster Recovery Completed ==="
```

## Security Hardening

### System Security Configuration
```bash
# security-hardening.sh
#!/bin/bash

echo "=== Security Hardening for Production ==="

# 1. System updates and security patches
echo "1. Applying system updates..."
apt update && apt upgrade -y
apt install -y unattended-upgrades
dpkg-reconfigure -plow unattended-upgrades

# 2. Fail2Ban configuration for SSH and web services
echo "2. Configuring Fail2Ban..."
cat > /etc/fail2ban/jail.local << EOF
[DEFAULT]
bantime = 3600
findtime = 600  
maxretry = 3

[sshd]
enabled = true
port = ssh
logpath = %(sshd_log)s
backend = %(sshd_backend)s

[homeassistant]
enabled = true
port = 8123
filter = homeassistant
logpath = /opt/homeassistant/config/home-assistant.log
maxretry = 3
bantime = 3600

[mosquitto]
enabled = true  
port = 1883
filter = mosquitto
logpath = /opt/mosquitto/log/mosquitto.log
maxretry = 5
bantime = 3600
EOF

# Create custom filters
cat > /etc/fail2ban/filter.d/homeassistant.conf << EOF
[Definition]
failregex = ^.*Login attempt or request with invalid authentication from <HOST>.*$
            ^.*Invalid authentication.*from <HOST>.*$
ignoreregex =
EOF

cat > /etc/fail2ban/filter.d/mosquitto.conf << EOF
[Definition]  
failregex = ^.*Bad username or password for user .* from <HOST>.*$
            ^.*Connection from <HOST> denied.*$
ignoreregex =
EOF

systemctl enable fail2ban
systemctl restart fail2ban

# 3. SSH hardening
echo "3. Hardening SSH configuration..."
cp /etc/ssh/sshd_config /etc/ssh/sshd_config.backup

cat > /etc/ssh/sshd_config << EOF
Port 22
Protocol 2
PermitRootLogin no
PasswordAuthentication no
PubkeyAuthentication yes
AuthorizedKeysFile %h/.ssh/authorized_keys
UsePAM yes
X11Forwarding no
AllowUsers homeassistant admin
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2
LoginGraceTime 60
Banner /etc/issue.net
EOF

# 4. Create security banner
echo "4. Creating security banner..."
cat > /etc/issue.net << EOF
*******************************************************************
*                   AUTHORIZED ACCESS ONLY                       *
*******************************************************************
This system is for authorized users only. All activities are
monitored and logged. Unauthorized access is prohibited and will
be prosecuted to the full extent of the law.
EOF

# 5. Configure automatic security updates
echo "5. Configuring automatic security updates..."
cat > /etc/apt/apt.conf.d/50unattended-upgrades << EOF
Unattended-Upgrade::Allowed-Origins {
    "\${distro_id}:\${distro_codename}-security";
    "\${distro_id} ESM:\${distro_codename}-infra-security";
};
Unattended-Upgrade::AutoFixInterruptedDpkg "true";
Unattended-Upgrade::MinimalSteps "true";  
Unattended-Upgrade::Remove-Unused-Dependencies "true";
Unattended-Upgrade::Automatic-Reboot "false";
EOF

# 6. Set up log monitoring
echo "6. Setting up log monitoring..."
cat > /etc/logrotate.d/rako-security << EOF
/var/log/auth.log {
    daily
    rotate 90
    compress
    delaycompress
    missingok
    notifempty  
    create 0640 root adm
    postrotate
        /bin/systemctl reload rsyslog >/dev/null 2>&1 || true
    endscript
}
EOF

# 7. Network security
echo "7. Configuring network security..."
# Disable IPv6 if not needed
echo "net.ipv6.conf.all.disable_ipv6 = 1" >> /etc/sysctl.conf

# Enable IP spoofing protection
echo "net.ipv4.conf.all.rp_filter = 1" >> /etc/sysctl.conf

# Disable ICMP redirects
echo "net.ipv4.conf.all.accept_redirects = 0" >> /etc/sysctl.conf
echo "net.ipv6.conf.all.accept_redirects = 0" >> /etc/sysctl.conf

# Apply sysctl changes
sysctl -p

echo "Security hardening completed"
```

## Monitoring and Alerting

### Comprehensive Monitoring Setup
```yaml
# prometheus.yml - Production monitoring configuration
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "rules/*.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - localhost:9093

scrape_configs:
  # Home Assistant monitoring
  - job_name: 'homeassistant'
    static_configs:
      - targets: ['192.168.1.10:8123']
    metrics_path: '/api/prometheus'
    authorization:
      credentials: 'your_long_lived_access_token'

  # MQTT broker monitoring  
  - job_name: 'mosquitto'
    static_configs:
      - targets: ['192.168.1.15:9234']

  # Rako Bridge monitoring
  - job_name: 'rako-bridge'
    static_configs:
      - targets: ['192.168.1.10:9100']
    
  # System monitoring
  - job_name: 'node-exporter'
    static_configs:
      - targets: ['192.168.1.10:9100', '192.168.1.11:9100']

  # Docker monitoring
  - job_name: 'docker'
    static_configs:
      - targets: ['192.168.1.10:9323']
```

### Alert Rules Configuration
```yaml
# rules/rako-alerts.yml
groups:
- name: rako-bridge-alerts
  rules:
  - alert: RakoBridgeDown
    expr: up{job="rako-bridge"} == 0
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Rako Bridge is down"
      description: "Rako Bridge has been down for more than 5 minutes"

  - alert: RakoBridgeHighMemory
    expr: (process_resident_memory_bytes{job="rako-bridge"} / 1024 / 1024) > 500
    for: 10m
    labels:
      severity: warning
    annotations:
      summary: "Rako Bridge high memory usage"
      description: "Rako Bridge memory usage is {{ $value }}MB"

  - alert: MQTTBrokerDown
    expr: up{job="mosquitto"} == 0
    for: 2m
    labels:
      severity: critical
    annotations:
      summary: "MQTT Broker is down"
      description: "MQTT Broker has been unreachable for more than 2 minutes"

  - alert: HomeAssistantDown
    expr: up{job="homeassistant"} == 0
    for: 5m
    labels:
      severity: critical
    annotations:
      summary: "Home Assistant is down"
      description: "Home Assistant has been down for more than 5 minutes"

  - alert: HighCommandFailureRate  
    expr: rate(rako_bridge_commands_failed_total[5m]) > 0.1
    for: 5m
    labels:
      severity: warning
    annotations:
      summary: "High command failure rate"
      description: "Rako Bridge command failure rate is {{ $value }} per second"
```

### Grafana Dashboard Configuration
```json
{
  "dashboard": {
    "id": null,
    "title": "Rako MQTT Bridge Production Dashboard",
    "tags": ["rako", "production"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "System Overview",
        "type": "stat",
        "targets": [
          {
            "expr": "up{job=\"rako-bridge\"}",
            "legendFormat": "Bridge Status"
          },
          {
            "expr": "up{job=\"homeassistant\"}",
            "legendFormat": "Home Assistant Status"
          },
          {
            "expr": "up{job=\"mosquitto\"}",
            "legendFormat": "MQTT Broker Status"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0}
      },
      {
        "id": 2,
        "title": "Command Processing Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(rako_bridge_commands_total[5m])",
            "legendFormat": "Commands/sec"
          },
          {
            "expr": "rate(rako_bridge_commands_failed_total[5m])",
            "legendFormat": "Failures/sec"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0}
      },
      {
        "id": 3,
        "title": "Memory Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "process_resident_memory_bytes{job=\"rako-bridge\"} / 1024 / 1024",
            "legendFormat": "Memory Usage (MB)"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8}
      },
      {
        "id": 4,
        "title": "Network Latency",
        "type": "graph", 
        "targets": [
          {
            "expr": "rako_bridge_command_duration_seconds",
            "legendFormat": "Command Latency"
          },
          {
            "expr": "rako_bridge_udp_response_time_seconds",
            "legendFormat": "UDP Response Time"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8}
      }
    ],
    "time": {"from": "now-1h", "to": "now"},
    "refresh": "30s"
  }
}
```

## Performance Optimization

### Production Performance Tuning
```yaml
# performance-tuning.yml
# Production performance optimization configuration

system:
  # Kernel parameters optimization
  kernel_parameters:
    net.core.rmem_max: 134217728
    net.core.wmem_max: 134217728
    net.ipv4.tcp_rmem: "4096 65536 134217728"
    net.ipv4.tcp_wmem: "4096 65536 134217728"
    net.core.netdev_max_backlog: 5000
    net.ipv4.tcp_congestion_control: bbr

  # File descriptor limits
  file_limits:
    hard_limit: 65536
    soft_limit: 32768

# Docker optimization
docker:
  # Docker daemon configuration
  daemon_config:
    log-driver: "json-file"
    log-opts:
      max-size: "10m"
      max-file: "3"
    storage-driver: "overlay2"
    default-runtime: "runc"
    
  # Container resource limits
  container_limits:
    homeassistant:
      memory: "2g"
      cpus: "1.5"
      memory_swappiness: 0
      
    mosquitto:
      memory: "512m"
      cpus: "0.5"
      
    rako_bridge:
      memory: "1g"
      cpus: "1.0"

# Application optimization
applications:
  homeassistant:
    recorder:
      purge_keep_days: 7        # Reduce database size
      commit_interval: 10       # Batch database writes
      auto_purge: true
      include:                  # Only record necessary entities
        domains:
          - light
          - switch
          - cover
          - sensor
        entity_globs:
          - "sensor.rako_*"
          - "light.rako_*"
          
  mqtt:
    mosquitto_config:
      max_connections: 1000
      max_inflight_messages: 100
      max_queued_messages: 1000
      message_size_limit: 65536
      persistence_file: /mosquitto/data/mosquitto.db
      autosave_interval: 300
      
  rako_bridge:
    performance_config:
      worker_threads: 4
      connection_pool_size: 20
      message_queue_size: 2000
      batch_size: 20
      batch_timeout_ms: 100
      udp_buffer_size: 65536
      command_timeout: 3
      max_retries: 2
```

### Database Optimization
```sql
-- PostgreSQL optimization for Home Assistant
-- Run as database administrator

-- Optimize PostgreSQL configuration for HA workload
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
ALTER SYSTEM SET checkpoint_completion_target = 0.9;
ALTER SYSTEM SET wal_buffers = '16MB';
ALTER SYSTEM SET default_statistics_target = 100;
ALTER SYSTEM SET random_page_cost = 1.1;
ALTER SYSTEM SET effective_io_concurrency = 200;

-- Create indexes for better query performance
CREATE INDEX CONCURRENTLY idx_states_entity_id_last_updated 
ON states(entity_id, last_updated DESC);

CREATE INDEX CONCURRENTLY idx_events_time_fired_event_type 
ON events(time_fired, event_type);

-- Set up automatic vacuum
ALTER TABLE states SET (
  autovacuum_vacuum_scale_factor = 0.1,
  autovacuum_analyze_scale_factor = 0.05
);

-- Restart PostgreSQL to apply configuration changes
SELECT pg_reload_conf();
```

## Maintenance Procedures

### Routine Maintenance Schedule
```bash
# maintenance-schedule.sh
#!/bin/bash

MAINTENANCE_LOG="/var/log/rako/maintenance.log"

log_maintenance() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $MAINTENANCE_LOG
}

# Daily maintenance (run at 2 AM)
daily_maintenance() {
    log_maintenance "Starting daily maintenance"
    
    # 1. Log rotation
    /usr/sbin/logrotate /etc/logrotate.conf
    
    # 2. Database maintenance
    docker exec postgres_prod psql -U postgres -d homeassistant -c "VACUUM ANALYZE;"
    
    # 3. Clean Docker resources
    docker system prune -f --volumes
    
    # 4. Backup configuration (incremental)
    rsync -av --delete /opt/homeassistant/config/ /opt/backups/daily/homeassistant/
    rsync -av --delete /opt/rako-bridge/config/ /opt/backups/daily/rako-bridge/
    
    # 5. Check disk space
    DISK_USAGE=$(df /opt --output=pcent | tail -1 | tr -d '% ')
    if [ $DISK_USAGE -gt 80 ]; then
        log_maintenance "WARNING: Disk usage is ${DISK_USAGE}%"
        # Send alert
        echo "Disk usage warning: ${DISK_USAGE}%" | mail -s "Rako System Alert" admin@company.com
    fi
    
    log_maintenance "Daily maintenance completed"
}

# Weekly maintenance (run on Sunday at 3 AM)
weekly_maintenance() {
    log_maintenance "Starting weekly maintenance"
    
    # 1. Full system backup
    /opt/scripts/automated-backup.sh
    
    # 2. Update container images
    docker-compose -f /opt/rako-deployment/docker-compose.prod.yml pull
    
    # 3. Certificate renewal check
    certbot renew --quiet --post-hook "systemctl reload nginx"
    
    # 4. Security updates
    apt update && apt list --upgradable | grep -i security
    
    # 5. Performance report generation
    /opt/scripts/generate-performance-report.sh
    
    # 6. Clean old logs and backups
    find /var/log/rako -name "*.log.*" -mtime +30 -delete
    find /opt/backups/daily -mtime +7 -delete
    find /opt/backups/weekly -mtime +30 -delete
    
    log_maintenance "Weekly maintenance completed"
}

# Monthly maintenance (run on first Sunday at 4 AM)
monthly_maintenance() {
    log_maintenance "Starting monthly maintenance"
    
    # 1. System security audit
    /opt/scripts/security-audit.sh
    
    # 2. Performance optimization review
    /opt/scripts/performance-review.sh
    
    # 3. Disaster recovery test
    /opt/scripts/dr-test.sh
    
    # 4. Documentation update check
    /opt/scripts/docs-update-check.sh
    
    # 5. Capacity planning review
    /opt/scripts/capacity-planning.sh
    
    log_maintenance "Monthly maintenance completed"
}

# Execute based on parameter
case "$1" in
    daily)
        daily_maintenance
        ;;
    weekly)
        weekly_maintenance
        ;;
    monthly)
        monthly_maintenance
        ;;
    *)
        echo "Usage: $0 {daily|weekly|monthly}"
        exit 1
        ;;
esac
```

### Update Procedures
```bash
# update-procedure.sh
#!/bin/bash

UPDATE_LOG="/var/log/rako/updates.log"
BACKUP_DIR="/opt/backups/pre-update-$(date +%Y%m%d_%H%M%S)"

log_update() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $UPDATE_LOG
}

# Pre-update backup
create_pre_update_backup() {
    log_update "Creating pre-update backup"
    
    mkdir -p $BACKUP_DIR
    
    # Backup configurations
    tar -czf $BACKUP_DIR/homeassistant_config.tar.gz -C /opt homeassistant/config
    tar -czf $BACKUP_DIR/mosquitto_config.tar.gz -C /opt mosquitto
    tar -czf $BACKUP_DIR/rako_bridge_config.tar.gz -C /opt rako-bridge
    
    # Backup database
    docker exec postgres_prod pg_dump -U ha_user homeassistant | gzip > $BACKUP_DIR/database.sql.gz
    
    # Save current container versions
    docker-compose -f /opt/rako-deployment/docker-compose.prod.yml images > $BACKUP_DIR/container_versions.txt
    
    log_update "Pre-update backup completed: $BACKUP_DIR"
}

# Update Home Assistant
update_homeassistant() {
    log_update "Updating Home Assistant"
    
    # Pull new image
    docker pull ghcr.io/home-assistant/home-assistant:stable
    
    # Update container
    docker-compose -f /opt/rako-deployment/docker-compose.prod.yml up -d homeassistant
    
    # Wait for startup
    sleep 60
    
    # Verify update
    if curl -f -s http://localhost:8123 > /dev/null; then
        log_update "Home Assistant update successful"
    else
        log_update "ERROR: Home Assistant update failed"
        return 1
    fi
}

# Update Rako Bridge
update_rako_bridge() {
    log_update "Updating Rako Bridge"
    
    # Pull new image
    docker pull ghcr.io/errrrata/rakomqtt:latest
    
    # Update container
    docker-compose -f /opt/rako-deployment/docker-compose.prod.yml up -d rako-bridge
    
    # Wait for startup
    sleep 30
    
    # Verify update
    if docker exec rako_bridge_prod python -m rako_mqtt_bridge --health-check; then
        log_update "Rako Bridge update successful"
    else
        log_update "ERROR: Rako Bridge update failed"
        return 1
    fi
}

# Rollback procedure
rollback_update() {
    log_update "Starting rollback procedure"
    
    # Stop services
    docker-compose -f /opt/rako-deployment/docker-compose.prod.yml down
    
    # Restore configurations
    tar -xzf $BACKUP_DIR/homeassistant_config.tar.gz -C /opt
    tar -xzf $BACKUP_DIR/mosquitto_config.tar.gz -C /opt
    tar -xzf $BACKUP_DIR/rako_bridge_config.tar.gz -C /opt
    
    # Restore database
    docker exec postgres_prod dropdb -U postgres homeassistant --if-exists
    docker exec postgres_prod createdb -U postgres -O ha_user homeassistant
    gunzip -c $BACKUP_DIR/database.sql.gz | docker exec -i postgres_prod psql -U ha_user homeassistant
    
    # Restart with previous versions
    docker-compose -f /opt/rako-deployment/docker-compose.prod.yml up -d
    
    log_update "Rollback completed"
}

# Main update procedure
main() {
    log_update "Starting update procedure"
    
    # Create backup
    create_pre_update_backup
    
    # Update components
    if ! update_homeassistant; then
        log_update "Home Assistant update failed, initiating rollback"
        rollback_update
        exit 1
    fi
    
    if ! update_rako_bridge; then
        log_update "Rako Bridge update failed, initiating rollback"
        rollback_update
        exit 1
    fi
    
    # Post-update verification
    sleep 60
    
    # Run integration tests
    if /opt/scripts/integration-tests.sh; then
        log_update "Update completed successfully"
        
        # Cleanup old backup after successful update
        find /opt/backups -name "pre-update-*" -mtime +7 -exec rm -rf {} \;
    else
        log_update "Post-update tests failed, initiating rollback"
        rollback_update
        exit 1
    fi
}

# Execute main procedure
main "$@"
```

## Compliance and Auditing

### Security Compliance Checklist
```bash
# compliance-audit.sh
#!/bin/bash

AUDIT_LOG="/var/log/rako/compliance-audit.log"
AUDIT_REPORT="/tmp/compliance-report-$(date +%Y%m%d).html"

log_audit() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a $AUDIT_LOG
}

generate_html_report() {
    cat > $AUDIT_REPORT << EOF
<!DOCTYPE html>
<html>
<head>
    <title>Rako MQTT Bridge Compliance Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }
        .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
        .section { margin: 20px 0; }
        .pass { color: green; }
        .fail { color: red; }
        .warning { color: orange; }
        table { width: 100%; border-collapse: collapse; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Rako MQTT Bridge Security Compliance Report</h1>
        <p>Generated on: $(date)</p>
        <p>System: Production Environment</p>
    </div>

    <div class="section">
        <h2>Executive Summary</h2>
        <p>This report provides a comprehensive security and compliance audit of the Rako MQTT Bridge production deployment.</p>
    </div>

    <div class="section">
        <h2>Compliance Checklist</h2>
        <table>
            <tr><th>Check</th><th>Status</th><th>Details</th></tr>
EOF
}

check_ssl_certificates() {
    log_audit "Checking SSL certificates"
    
    local status="PASS"
    local details="SSL certificates are valid"
    
    # Check certificate expiry
    CERT_EXPIRY=$(openssl x509 -enddate -noout -in /etc/ssl/rako/fullchain.pem | cut -d= -f2)
    EXPIRY_DATE=$(date -d "$CERT_EXPIRY" +%s)
    CURRENT_DATE=$(date +%s)
    DAYS_UNTIL_EXPIRY=$(( ($EXPIRY_DATE - $CURRENT_DATE) / 86400 ))
    
    if [ $DAYS_UNTIL_EXPIRY -lt 30 ]; then
        status="WARNING"
        details="Certificate expires in $DAYS_UNTIL_EXPIRY days"
    elif [ $DAYS_UNTIL_EXPIRY -lt 7 ]; then
        status="FAIL"
        details="Certificate expires in $DAYS_UNTIL_EXPIRY days - URGENT"
    fi
    
    echo "<tr><td>SSL Certificate Validity</td><td class=\"$(echo $status | tr A-Z a-z)\">$status</td><td>$details</td></tr>" >> $AUDIT_REPORT
}

check_authentication() {
    log_audit "Checking authentication configuration"
    
    local mqtt_auth="PASS"
    local ha_auth="PASS"
    
    # Check MQTT authentication
    if docker exec mosquitto_prod grep -q "allow_anonymous true" /mosquitto/config/mosquitto.conf; then
        mqtt_auth="FAIL"
    fi
    
    # Check Home Assistant authentication
    if ! docker exec homeassistant_prod grep -q "auth:" /config/configuration.yaml; then
        ha_auth="WARNING"
    fi
    
    echo "<tr><td>MQTT Authentication</td><td class=\"$(echo $mqtt_auth | tr A-Z a-z)\">$mqtt_auth</td><td>Anonymous access disabled</td></tr>" >> $AUDIT_REPORT
    echo "<tr><td>Home Assistant Authentication</td><td class=\"$(echo $ha_auth | tr A-Z a-z)\">$ha_auth</td><td>Authentication provider configured</td></tr>" >> $AUDIT_REPORT
}

check_firewall_rules() {
    log_audit "Checking firewall configuration"
    
    local status="PASS"
    local details="Firewall properly configured"
    
    if ! ufw status | grep -q "Status: active"; then
        status="FAIL"
        details="Firewall is not active"
    fi
    
    echo "<tr><td>Firewall Status</td><td class=\"$(echo $status | tr A-Z a-z)\">$status</td><td>$details</td></tr>" >> $AUDIT_REPORT
}

check_log_security() {
    log_audit "Checking log security"
    
    local status="PASS"
    local details="Log files properly secured"
    
    # Check log file permissions
    if find /var/log/rako -type f ! -perm 640; then
        status="WARNING"  
        details="Some log files have incorrect permissions"
    fi
    
    echo "<tr><td>Log File Security</td><td class=\"$(echo $status | tr A-Z a-z)\">$status</td><td>$details</td></tr>" >> $AUDIT_REPORT
}

check_backup_encryption() {
    log_audit "Checking backup encryption"
    
    local status="WARNING"
    local details="Backup encryption should be implemented"
    
    # This would check if backups are encrypted
    # Implementation depends on backup strategy
    
    echo "<tr><td>Backup Encryption</td><td class=\"$(echo $status | tr A-Z a-z)\">$status</td><td>$details</td></tr>" >> $AUDIT_REPORT
}

# Generate full compliance report
generate_compliance_report() {
    log_audit "Starting compliance audit"
    
    generate_html_report
    
    check_ssl_certificates
    check_authentication
    check_firewall_rules  
    check_log_security
    check_backup_encryption
    
    # Close HTML report
    cat >> $AUDIT_REPORT << EOF
        </table>
    </div>

    <div class="section">
        <h2>Recommendations</h2>
        <ul>
            <li>Implement backup encryption for sensitive data</li>
            <li>Regular security updates and patches</li>
            <li>Monitor certificate expiry dates</li>
            <li>Review and audit user access regularly</li>
            <li>Implement intrusion detection system</li>
        </ul>
    </div>

    <div class="section">
        <h2>Audit Trail</h2>
        <pre>$(tail -20 $AUDIT_LOG)</pre>
    </div>
</body>
</html>
EOF

    log_audit "Compliance report generated: $AUDIT_REPORT"
    echo "Compliance report available at: $AUDIT_REPORT"
}

# Run compliance audit
generate_compliance_report
```

## Next Steps

After completing production deployment:

1. **Monitor System Performance**: [Monitoring Guide](monitoring.md)
2. **Implement Security Measures**: [Security Guide](security.md)
3. **Set Up Disaster Recovery**: [Disaster Recovery Procedures](#disaster-recovery-procedures)
4. **Configure Alerting**: [Alerting Configuration](#alert-rules-configuration)
5. **Plan Capacity Scaling**: [Scaling Strategies](#scaling-strategies)

## Support and Professional Services

For enterprise deployment assistance:
- **Professional Services**: Custom deployment and integration
- **Training Programs**: Administrative and developer training
- **Support Contracts**: 24/7 enterprise support available
- **Consultation**: Architecture and security reviews

Contact: enterprise@company.com

---

**Document Version**: 1.0  
**Last Updated**: January 2024  
**Target Audience**: DevOps Engineers, System Administrators  
**Environment**: Production