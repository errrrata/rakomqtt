# Rako MQTT Bridge - Monitoring and Observability Guide

## Overview

This guide provides comprehensive monitoring and observability strategies for the Rako MQTT Bridge in production environments, including metrics collection, alerting, log analysis, and performance optimization.

## Monitoring Architecture

### Monitoring Stack Overview
```mermaid
graph TB
    subgraph "Rako System"
        Bridge[Rako MQTT Bridge]
        RakoBridge[Rako Bridge]
        MQTT[MQTT Broker]
        HA[Home Assistant]
    end
    
    subgraph "Metrics Collection"
        Prometheus[Prometheus]
        NodeExporter[Node Exporter]
        MQTTExporter[MQTT Exporter]
        HAExporter[HA Exporter]
    end
    
    subgraph "Visualization"
        Grafana[Grafana]
        Dashboards[Custom Dashboards]
    end
    
    subgraph "Alerting"
        AlertManager[AlertManager]
        Notifications[Notifications]
    end
    
    subgraph "Log Management"
        Loki[Loki]
        Promtail[Promtail]
        LogAggregation[Log Aggregation]
    end
    
    Bridge --> Prometheus
    RakoBridge --> Prometheus
    MQTT --> MQTTExporter
    HA --> HAExporter
    NodeExporter --> Prometheus
    MQTTExporter --> Prometheus
    HAExporter --> Prometheus
    
    Prometheus --> Grafana
    Prometheus --> AlertManager
    AlertManager --> Notifications
    
    Grafana --> Dashboards
    
    Bridge --> Promtail
    MQTT --> Promtail
    HA --> Promtail
    Promtail --> Loki
    Loki --> Grafana
```

## Metrics and KPIs

### Bridge Performance Metrics

#### Core Metrics
```yaml
# Prometheus metrics exposed by Rako MQTT Bridge
metrics:
  # System metrics
  - name: rako_bridge_uptime_seconds
    type: counter
    description: "Total uptime of the bridge in seconds"
    
  - name: rako_bridge_info
    type: info
    description: "Bridge version and build information"
    labels: [version, build_date, git_commit]
    
  # Command metrics
  - name: rako_bridge_commands_total
    type: counter
    description: "Total number of commands processed"
    labels: [room_id, channel_id, command_type, status]
    
  - name: rako_bridge_command_duration_seconds
    type: histogram
    description: "Command processing duration"
    labels: [command_type, protocol]
    buckets: [0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0]
    
  # Protocol metrics
  - name: rako_bridge_udp_packets_total
    type: counter
    description: "Total UDP packets sent/received"
    labels: [direction, status]
    
  - name: rako_bridge_telnet_connections_total
    type: counter
    description: "Total telnet connections established"
    labels: [status]
    
  - name: rako_bridge_protocol_fallback_total
    type: counter
    description: "Protocol fallback events"
    labels: [from_protocol, to_protocol, reason]
    
  # Device metrics
  - name: rako_bridge_devices_discovered
    type: gauge
    description: "Number of discovered devices"
    labels: [room_id, device_type]
    
  - name: rako_bridge_device_state_changes_total
    type: counter
    description: "Device state changes"
    labels: [room_id, channel_id, device_type, source]
    
  # Error metrics
  - name: rako_bridge_errors_total
    type: counter
    description: "Total errors by category"
    labels: [error_type, severity, component]
    
  - name: rako_bridge_connection_errors_total
    type: counter
    description: "Connection errors"
    labels: [target, error_type]
```

#### Custom Metrics Configuration
```python
# metrics.py - Custom metrics implementation
from prometheus_client import Counter, Histogram, Gauge, Info
import time

class RakoMetrics:
    def __init__(self):
        # Command metrics
        self.commands_total = Counter(
            'rako_bridge_commands_total',
            'Total commands processed',
            ['room_id', 'channel_id', 'command_type', 'status']
        )
        
        self.command_duration = Histogram(
            'rako_bridge_command_duration_seconds',
            'Command processing duration',
            ['command_type', 'protocol'],
            buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 5.0, 10.0)
        )
        
        # Connection metrics
        self.connection_status = Gauge(
            'rako_bridge_connection_status',
            'Connection status (1=connected, 0=disconnected)',
            ['target', 'protocol']
        )
        
        # Discovery metrics
        self.devices_discovered = Gauge(
            'rako_bridge_devices_discovered',
            'Number of discovered devices',
            ['room_id', 'device_type']
        )
        
        # Error metrics
        self.errors_total = Counter(
            'rako_bridge_errors_total',
            'Total errors by category',
            ['error_type', 'severity', 'component']
        )
    
    def record_command(self, room_id, channel_id, command_type, status, duration, protocol):
        """Record command execution metrics."""
        self.commands_total.labels(
            room_id=str(room_id),
            channel_id=str(channel_id), 
            command_type=command_type,
            status=status
        ).inc()
        
        self.command_duration.labels(
            command_type=command_type,
            protocol=protocol
        ).observe(duration)
    
    def record_error(self, error_type, severity, component):
        """Record error occurrence."""
        self.errors_total.labels(
            error_type=error_type,
            severity=severity,
            component=component
        ).inc()
    
    def update_connection_status(self, target, protocol, connected):
        """Update connection status."""
        self.connection_status.labels(
            target=target,
            protocol=protocol
        ).set(1 if connected else 0)
    
    def update_device_count(self, room_id, device_type, count):
        """Update discovered device count."""
        self.devices_discovered.labels(
            room_id=str(room_id),
            device_type=device_type
        ).set(count)
```

### System Health Metrics

#### Infrastructure Metrics
```yaml
# System-level metrics to monitor
system_metrics:
  # Resource utilization
  - cpu_usage_percent
  - memory_usage_percent
  - disk_usage_percent
  - network_io_bytes_total
  
  # Docker metrics
  - container_memory_usage_bytes
  - container_cpu_usage_seconds_total
  - container_network_receive_bytes_total
  - container_network_transmit_bytes_total
  
  # Home Assistant metrics
  - homeassistant_entity_count
  - homeassistant_automation_count
  - homeassistant_integration_count
  - homeassistant_database_size_bytes
  
  # MQTT metrics
  - mosquitto_connected_clients
  - mosquitto_messages_sent_total
  - mosquitto_messages_received_total
  - mosquitto_bytes_sent_total
  - mosquitto_bytes_received_total
```

## Prometheus Configuration

### Prometheus Setup
```yaml
# prometheus.yml - Production configuration
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: 'rako-production'
    replica: 'prometheus-01'

rule_files:
  - "/etc/prometheus/rules/*.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - localhost:9093

scrape_configs:
  # Rako Bridge metrics
  - job_name: 'rako-bridge'
    static_configs:
      - targets: ['localhost:9100']
    scrape_interval: 15s
    metrics_path: '/metrics'
    honor_labels: true
    
  # Node Exporter (system metrics)
  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']
    scrape_interval: 15s
    
  # Home Assistant metrics
  - job_name: 'homeassistant'
    static_configs:
      - targets: ['localhost:8123']
    metrics_path: '/api/prometheus'
    authorization:
      credentials: 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...'  # Long-lived access token
    scrape_interval: 30s
    
  # MQTT Exporter
  - job_name: 'mqtt-exporter'
    static_configs:
      - targets: ['localhost:9234']
    scrape_interval: 30s
    
  # Docker metrics
  - job_name: 'docker'
    static_configs:
      - targets: ['localhost:9323']
    scrape_interval: 30s

# Recording rules for aggregations
recording_rules:
  - name: rako_aggregations
    interval: 30s
    rules:
      # Command rate by room
      - record: rako:command_rate_by_room
        expr: rate(rako_bridge_commands_total[5m])
        labels:
          aggregation_level: "room"
          
      # Error rate by component
      - record: rako:error_rate_by_component
        expr: rate(rako_bridge_errors_total[5m])
        labels:
          aggregation_level: "component"
          
      # Average command duration
      - record: rako:avg_command_duration
        expr: rate(rako_bridge_command_duration_seconds_sum[5m]) / rate(rako_bridge_command_duration_seconds_count[5m])
        
      # Connection availability
      - record: rako:connection_availability
        expr: avg_over_time(rako_bridge_connection_status[5m])
```

### Alert Rules Configuration
```yaml
# alert-rules.yml - Comprehensive alerting rules
groups:
  - name: rako-bridge-critical
    rules:
      - alert: RakoBridgeDown
        expr: up{job="rako-bridge"} == 0
        for: 2m
        labels:
          severity: critical
          component: bridge
        annotations:
          summary: "Rako Bridge is down"
          description: "Rako Bridge has been unreachable for more than 2 minutes"
          runbook_url: "https://docs.company.com/runbooks/rako-bridge-down"
          
      - alert: RakoBridgeHighCommandFailureRate
        expr: rate(rako_bridge_commands_total{status="failed"}[5m]) > 0.1
        for: 5m
        labels:
          severity: critical
          component: bridge
        annotations:
          summary: "High command failure rate"
          description: "Command failure rate is {{ $value | humanizePercentage }} over 5 minutes"
          
      - alert: RakoConnectionLost
        expr: rako_bridge_connection_status{target="rako_bridge"} == 0
        for: 3m
        labels:
          severity: critical
          component: connection
        annotations:
          summary: "Lost connection to Rako Bridge"
          description: "Connection to Rako Bridge has been lost for more than 3 minutes"

  - name: rako-bridge-warning
    rules:
      - alert: RakoBridgeHighLatency
        expr: histogram_quantile(0.95, rate(rako_bridge_command_duration_seconds_bucket[5m])) > 1.0
        for: 10m
        labels:
          severity: warning
          component: performance
        annotations:
          summary: "High command latency"
          description: "95th percentile command latency is {{ $value }}s over 10 minutes"
          
      - alert: RakoBridgeHighMemoryUsage
        expr: (container_memory_usage_bytes{name="rako_bridge_prod"} / container_spec_memory_limit_bytes{name="rako_bridge_prod"}) > 0.8
        for: 15m
        labels:
          severity: warning
          component: resources
        annotations:
          summary: "High memory usage"
          description: "Memory usage is {{ $value | humanizePercentage }} of limit"
          
      - alert: RakoProtocolFallbackHigh
        expr: increase(rako_bridge_protocol_fallback_total[1h]) > 10
        for: 5m
        labels:
          severity: warning
          component: protocol
        annotations:
          summary: "High protocol fallback rate"
          description: "{{ $value }} protocol fallbacks in the last hour"

  - name: rako-system-health
    rules:
      - alert: HomeAssistantDown
        expr: up{job="homeassistant"} == 0
        for: 5m
        labels:
          severity: critical
          component: homeassistant
        annotations:
          summary: "Home Assistant is down"
          description: "Home Assistant has been unreachable for more than 5 minutes"
          
      - alert: MQTTBrokerDown
        expr: up{job="mqtt-exporter"} == 0
        for: 2m
        labels:
          severity: critical
          component: mqtt
        annotations:
          summary: "MQTT Broker is down"
          description: "MQTT Broker has been unreachable for more than 2 minutes"
          
      - alert: HighDiskUsage
        expr: (node_filesystem_avail_bytes / node_filesystem_size_bytes) < 0.1
        for: 5m
        labels:
          severity: warning
          component: system
        annotations:
          summary: "High disk usage"
          description: "Disk usage is above 90% on {{ $labels.instance }}"

  - name: rako-device-health
    rules:
      - alert: DeviceDiscoveryFailure
        expr: increase(rako_bridge_errors_total{error_type="discovery_failed"}[1h]) > 0
        for: 5m
        labels:
          severity: warning
          component: discovery
        annotations:
          summary: "Device discovery failures"
          description: "{{ $value }} device discovery failures in the last hour"
          
      - alert: UnresponsiveDevices
        expr: increase(rako_bridge_errors_total{error_type="device_timeout"}[30m]) > 5
        for: 5m
        labels:
          severity: warning
          component: devices
        annotations:
          summary: "Multiple device timeouts"
          description: "{{ $value }} device timeouts in the last 30 minutes"
```

## Grafana Dashboards

### Main System Dashboard
```json
{
  "dashboard": {
    "id": null,
    "title": "Rako MQTT Bridge - System Overview",
    "tags": ["rako", "mqtt", "bridge", "production"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "System Status",
        "type": "stat",
        "targets": [
          {
            "expr": "up{job=\"rako-bridge\"}",
            "legendFormat": "Bridge Status",
            "refId": "A"
          },
          {
            "expr": "up{job=\"homeassistant\"}",
            "legendFormat": "Home Assistant",
            "refId": "B"
          },
          {
            "expr": "up{job=\"mqtt-exporter\"}",
            "legendFormat": "MQTT Broker", 
            "refId": "C"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "color": {
              "mode": "thresholds"
            },
            "thresholds": {
              "steps": [
                {"color": "red", "value": 0},
                {"color": "green", "value": 1}
              ]
            },
            "mappings": [
              {"options": {"0": {"text": "Down"}}, "type": "value"},
              {"options": {"1": {"text": "Up"}}, "type": "value"}
            ]
          }
        },
        "gridPos": {"h": 8, "w": 6, "x": 0, "y": 0}
      },
      {
        "id": 2,
        "title": "Command Processing Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(rako_bridge_commands_total[5m])",
            "legendFormat": "Commands/sec - {{status}}",
            "refId": "A"
          }
        ],
        "yAxes": [
          {
            "label": "Commands per second",
            "min": 0
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 6, "y": 0}
      },
      {
        "id": 3,
        "title": "Command Latency Distribution",
        "type": "heatmap",
        "targets": [
          {
            "expr": "rate(rako_bridge_command_duration_seconds_bucket[5m])",
            "legendFormat": "{{le}}",
            "refId": "A"
          }
        ],
        "heatmap": {
          "xBucketSize": 30,
          "yBucketSize": 0.1,
          "yAxis": {
            "min": 0,
            "max": 5,
            "unit": "s"
          }
        },
        "gridPos": {"h": 8, "w": 6, "x": 18, "y": 0}
      },
      {
        "id": 4,
        "title": "Error Rate by Component",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(rako_bridge_errors_total[5m])",
            "legendFormat": "{{component}} - {{severity}}",
            "refId": "A"
          }
        ],
        "yAxes": [
          {
            "label": "Errors per second",
            "min": 0
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8}
      },
      {
        "id": 5,
        "title": "Connection Status",
        "type": "stat",
        "targets": [
          {
            "expr": "rako_bridge_connection_status",
            "legendFormat": "{{target}} ({{protocol}})",
            "refId": "A"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "color": {
              "mode": "thresholds"
            },
            "thresholds": {
              "steps": [
                {"color": "red", "value": 0},
                {"color": "green", "value": 1}
              ]
            },
            "mappings": [
              {"options": {"0": {"text": "Disconnected"}}, "type": "value"},
              {"options": {"1": {"text": "Connected"}}, "type": "value"}
            ]
          }
        },
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8}
      },
      {
        "id": 6,
        "title": "Resource Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "(container_memory_usage_bytes{name=\"rako_bridge_prod\"} / container_spec_memory_limit_bytes{name=\"rako_bridge_prod\"}) * 100",
            "legendFormat": "Memory Usage %",
            "refId": "A"
          },
          {
            "expr": "rate(container_cpu_usage_seconds_total{name=\"rako_bridge_prod\"}[5m]) * 100",
            "legendFormat": "CPU Usage %",
            "refId": "B"
          }
        ],
        "yAxes": [
          {
            "label": "Percentage",
            "min": 0,
            "max": 100
          }
        ],
        "gridPos": {"h": 8, "w": 24, "x": 0, "y": 16}
      }
    ],
    "time": {"from": "now-1h", "to": "now"},
    "refresh": "30s"
  }
}
```

### Device Performance Dashboard
```json
{
  "dashboard": {
    "id": null,
    "title": "Rako MQTT Bridge - Device Performance",
    "tags": ["rako", "devices", "performance"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "Discovered Devices by Room",
        "type": "piechart",
        "targets": [
          {
            "expr": "rako_bridge_devices_discovered",
            "legendFormat": "Room {{room_id}} ({{device_type}})",
            "refId": "A"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0}
      },
      {
        "id": 2,
        "title": "Device State Changes",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(rako_bridge_device_state_changes_total[5m])",
            "legendFormat": "Room {{room_id}} Channel {{channel_id}} ({{source}})",
            "refId": "A"
          }
        ],
        "yAxes": [
          {
            "label": "State changes per second",
            "min": 0
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0}
      },
      {
        "id": 3,
        "title": "Command Success Rate by Room",
        "type": "table",
        "targets": [
          {
            "expr": "rate(rako_bridge_commands_total{status=\"success\"}[5m]) / rate(rako_bridge_commands_total[5m]) * 100",
            "legendFormat": "Room {{room_id}}",
            "refId": "A",
            "format": "table"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8}
      },
      {
        "id": 4,
        "title": "Protocol Usage Distribution",
        "type": "piechart", 
        "targets": [
          {
            "expr": "rate(rako_bridge_commands_total[5m])",
            "legendFormat": "{{protocol}}",
            "refId": "A"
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

## Log Management

### Structured Logging Configuration
```yaml
# logging configuration for production
logging:
  version: 1
  disable_existing_loggers: false
  
  formatters:
    detailed:
      format: '%(asctime)s - %(name)s - %(levelname)s - %(message)s - %(pathname)s:%(lineno)d'
      datefmt: '%Y-%m-%d %H:%M:%S'
    
    json:
      format: '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "logger": "%(name)s", "message": "%(message)s", "module": "%(module)s", "function": "%(funcName)s", "line": %(lineno)d}'
      datefmt: '%Y-%m-%dT%H:%M:%SZ'
  
  handlers:
    console:
      class: logging.StreamHandler
      level: INFO
      formatter: detailed
      stream: ext://sys.stdout
    
    file:
      class: logging.handlers.RotatingFileHandler
      level: DEBUG
      formatter: json
      filename: /var/log/rako/bridge.log
      maxBytes: 10485760  # 10MB
      backupCount: 10
    
    syslog:
      class: logging.handlers.SysLogHandler
      level: WARNING
      formatter: json
      address: ['localhost', 514]
  
  loggers:
    rako_mqtt_bridge:
      level: DEBUG
      handlers: [console, file, syslog]
      propagate: false
      
    rako_mqtt_bridge.bridge:
      level: INFO
      handlers: [file]
      propagate: true
      
    rako_mqtt_bridge.discovery:
      level: INFO
      handlers: [file]
      propagate: true
      
    paho.mqtt:
      level: WARNING
      handlers: [file]
      propagate: true
  
  root:
    level: INFO
    handlers: [console]
```

### Log Aggregation with Loki
```yaml
# promtail.yml - Log collection configuration
server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://loki:3100/loki/api/v1/push

scrape_configs:
  - job_name: rako-bridge
    static_configs:
      - targets:
          - localhost
        labels:
          job: rako-bridge
          __path__: /var/log/rako/*.log
    
    pipeline_stages:
      # Parse JSON logs
      - json:
          expressions:
            timestamp: timestamp
            level: level
            logger: logger
            message: message
            module: module
            function: function
            line: line
      
      # Convert timestamp
      - timestamp:
          source: timestamp
          format: '2006-01-02T15:04:05Z'
      
      # Add labels
      - labels:
          level:
          logger:
          module:
      
      # Filter sensitive information
      - regex:
          expression: '(?i)(password|token|key|secret)'
          replace: '[REDACTED]'
      
      # Structured output
      - output:
          source: message

  - job_name: system-logs
    static_configs:
      - targets:
          - localhost
        labels:
          job: system
          __path__: /var/log/{syslog,auth.log,kern.log}
    
    pipeline_stages:
      - regex:
          expression: '^(?P<timestamp>\w+\s+\d+\s+\d+:\d+:\d+)\s+(?P<host>\w+)\s+(?P<service>\w+)(\[(?P<pid>\d+)\])?\:\s*(?P<message>.*)$'
      
      - labels:
          service:
          host:
      
      - timestamp:
          source: timestamp
          format: 'Jan 02 15:04:05'
```

### Log Analysis Queries
```logql
# Loki LogQL queries for common analysis

# Error rate over time
rate({job="rako-bridge", level="ERROR"}[5m])

# Command failures by room
{job="rako-bridge"} |= "command failed" | json | room_id != "" | count by (room_id)

# Connection issues
{job="rako-bridge"} |~ "connection|disconnect|timeout" | json | line_format "{{.timestamp}} {{.level}} {{.message}}"

# Performance issues
{job="rako-bridge"} |= "slow" or |= "timeout" or |= "retry" | json | level="WARNING" or level="ERROR"

# Security events
{job="system"} |= "authentication" or |= "login" or |= "sudo" | line_format "{{.timestamp}} {{.service}} {{.message}}"

# Top error messages
topk(10, count by (message) ({job="rako-bridge", level="ERROR"}))

# Command latency analysis
{job="rako-bridge"} |= "command completed" | json | duration > 1000 | line_format "Room {{.room_id}} Channel {{.channel_id}} took {{.duration}}ms"
```

## Health Checks and Uptime Monitoring

### Health Check Endpoints
```python
# health_check.py - Comprehensive health checking
import asyncio
import aiohttp
import time
from enum import Enum
from dataclasses import dataclass
from typing import List, Dict, Any

class HealthStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded" 
    UNHEALTHY = "unhealthy"

@dataclass
class HealthCheckResult:
    component: str
    status: HealthStatus
    message: str
    response_time_ms: float
    details: Dict[str, Any] = None

class RakoBridgeHealthCheck:
    def __init__(self, config):
        self.config = config
        self.checks = {
            'rako_bridge': self._check_rako_bridge,
            'mqtt_broker': self._check_mqtt_broker,
            'home_assistant': self._check_home_assistant,
            'database': self._check_database,
            'disk_space': self._check_disk_space,
            'memory_usage': self._check_memory_usage
        }
    
    async def run_all_checks(self) -> List[HealthCheckResult]:
        """Run all health checks concurrently."""
        tasks = []
        for name, check_func in self.checks.items():
            task = asyncio.create_task(self._run_check(name, check_func))
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions and return results
        health_results = []
        for result in results:
            if isinstance(result, HealthCheckResult):
                health_results.append(result)
            else:
                # Log exception
                print(f"Health check failed: {result}")
        
        return health_results
    
    async def _run_check(self, name: str, check_func) -> HealthCheckResult:
        """Run individual health check with timing."""
        start_time = time.time()
        try:
            result = await check_func()
            end_time = time.time()
            result.response_time_ms = (end_time - start_time) * 1000
            return result
        except Exception as e:
            end_time = time.time()
            return HealthCheckResult(
                component=name,
                status=HealthStatus.UNHEALTHY,
                message=f"Health check failed: {str(e)}",
                response_time_ms=(end_time - start_time) * 1000
            )
    
    async def _check_rako_bridge(self) -> HealthCheckResult:
        """Check Rako Bridge connectivity."""
        try:
            # Test UDP connectivity
            import socket
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(2)
            sock.sendto(b'D', (self.config['rako_bridge_host'], 9761))
            response = sock.recv(256)
            sock.close()
            
            if response:
                return HealthCheckResult(
                    component='rako_bridge',
                    status=HealthStatus.HEALTHY,
                    message='UDP discovery successful',
                    details={'response_size': len(response)}
                )
        except Exception as e:
            # Try telnet fallback
            try:
                import telnetlib
                tn = telnetlib.Telnet(self.config['rako_bridge_host'], 9761, timeout=2)
                tn.close()
                return HealthCheckResult(
                    component='rako_bridge',
                    status=HealthStatus.DEGRADED,
                    message='Telnet available, UDP failed',
                    details={'udp_error': str(e)}
                )
            except Exception as e2:
                return HealthCheckResult(
                    component='rako_bridge',
                    status=HealthStatus.UNHEALTHY,
                    message='Both UDP and telnet failed',
                    details={'udp_error': str(e), 'telnet_error': str(e2)}
                )
    
    async def _check_mqtt_broker(self) -> HealthCheckResult:
        """Check MQTT broker connectivity."""
        try:
            import paho.mqtt.client as mqtt
            client = mqtt.Client()
            
            # Set up connection result tracking
            connection_result = {'connected': False, 'error': None}
            
            def on_connect(client, userdata, flags, rc):
                if rc == 0:
                    connection_result['connected'] = True
                else:
                    connection_result['error'] = f"Connection failed with code {rc}"
            
            client.on_connect = on_connect
            client.connect(self.config['mqtt_host'], self.config.get('mqtt_port', 1883), 60)
            
            # Wait for connection
            start_time = time.time()
            while not connection_result['connected'] and not connection_result['error']:
                client.loop(timeout=0.1)
                if time.time() - start_time > 5:  # 5 second timeout
                    break
            
            client.disconnect()
            
            if connection_result['connected']:
                return HealthCheckResult(
                    component='mqtt_broker',
                    status=HealthStatus.HEALTHY,
                    message='MQTT connection successful'
                )
            else:
                return HealthCheckResult(
                    component='mqtt_broker',
                    status=HealthStatus.UNHEALTHY,
                    message=connection_result['error'] or 'Connection timeout'
                )
                
        except Exception as e:
            return HealthCheckResult(
                component='mqtt_broker',
                status=HealthStatus.UNHEALTHY,
                message=f'MQTT check failed: {str(e)}'
            )
    
    async def _check_home_assistant(self) -> HealthCheckResult:
        """Check Home Assistant API."""
        try:
            async with aiohttp.ClientSession() as session:
                url = f"http://{self.config['ha_host']}:{self.config.get('ha_port', 8123)}/api/"
                async with session.get(url, timeout=5) as response:
                    if response.status == 200:
                        data = await response.json()
                        return HealthCheckResult(
                            component='home_assistant',
                            status=HealthStatus.HEALTHY,
                            message='Home Assistant API responding',
                            details={'version': data.get('version')}
                        )
                    else:
                        return HealthCheckResult(
                            component='home_assistant',
                            status=HealthStatus.UNHEALTHY,
                            message=f'HTTP {response.status}'
                        )
        except Exception as e:
            return HealthCheckResult(
                component='home_assistant',
                status=HealthStatus.UNHEALTHY,
                message=f'HA API check failed: {str(e)}'
            )
    
    async def _check_database(self) -> HealthCheckResult:
        """Check database connectivity."""
        # This would depend on your database setup
        # Example for PostgreSQL
        try:
            import asyncpg
            conn = await asyncpg.connect(self.config['database_url'])
            result = await conn.fetchval('SELECT 1')
            await conn.close()
            
            if result == 1:
                return HealthCheckResult(
                    component='database',
                    status=HealthStatus.HEALTHY,
                    message='Database connection successful'
                )
        except Exception as e:
            return HealthCheckResult(
                component='database',
                status=HealthStatus.UNHEALTHY,
                message=f'Database check failed: {str(e)}'
            )
    
    async def _check_disk_space(self) -> HealthCheckResult:
        """Check available disk space."""
        try:
            import shutil
            total, used, free = shutil.disk_usage('/')
            free_percent = (free / total) * 100
            
            if free_percent > 20:
                status = HealthStatus.HEALTHY
                message = f'{free_percent:.1f}% free space available'
            elif free_percent > 10:
                status = HealthStatus.DEGRADED
                message = f'Low disk space: {free_percent:.1f}% free'
            else:
                status = HealthStatus.UNHEALTHY
                message = f'Critical disk space: {free_percent:.1f}% free'
            
            return HealthCheckResult(
                component='disk_space',
                status=status,
                message=message,
                details={
                    'total_gb': total // (1024**3),
                    'used_gb': used // (1024**3),
                    'free_gb': free // (1024**3),
                    'free_percent': free_percent
                }
            )
        except Exception as e:
            return HealthCheckResult(
                component='disk_space',
                status=HealthStatus.UNHEALTHY,
                message=f'Disk space check failed: {str(e)}'
            )
    
    async def _check_memory_usage(self) -> HealthCheckResult:
        """Check memory usage."""
        try:
            import psutil
            memory = psutil.virtual_memory()
            used_percent = memory.percent
            
            if used_percent < 80:
                status = HealthStatus.HEALTHY
                message = f'Memory usage: {used_percent:.1f}%'
            elif used_percent < 90:
                status = HealthStatus.DEGRADED
                message = f'High memory usage: {used_percent:.1f}%'
            else:
                status = HealthStatus.UNHEALTHY
                message = f'Critical memory usage: {used_percent:.1f}%'
            
            return HealthCheckResult(
                component='memory_usage',
                status=status,
                message=message,
                details={
                    'total_mb': memory.total // (1024**2),
                    'available_mb': memory.available // (1024**2),
                    'used_percent': used_percent
                }
            )
        except Exception as e:
            return HealthCheckResult(
                component='memory_usage',
                status=HealthStatus.UNHEALTHY,
                message=f'Memory check failed: {str(e)}'
            )

# Health check endpoint for HTTP monitoring
async def health_check_endpoint(request):
    """HTTP endpoint for health checks."""
    config = request.app['config']
    health_checker = RakoBridgeHealthCheck(config)
    
    results = await health_checker.run_all_checks()
    
    # Determine overall status
    overall_status = HealthStatus.HEALTHY
    if any(r.status == HealthStatus.UNHEALTHY for r in results):
        overall_status = HealthStatus.UNHEALTHY
    elif any(r.status == HealthStatus.DEGRADED for r in results):
        overall_status = HealthStatus.DEGRADED
    
    response_data = {
        'status': overall_status.value,
        'timestamp': time.time(),
        'checks': {
            r.component: {
                'status': r.status.value,
                'message': r.message,
                'response_time_ms': r.response_time_ms,
                'details': r.details
            } for r in results
        }
    }
    
    status_code = 200 if overall_status == HealthStatus.HEALTHY else 503
    return aiohttp.web.json_response(response_data, status=status_code)
```

## AlertManager Configuration

### AlertManager Setup
```yaml
# alertmanager.yml - Comprehensive alerting configuration
global:
  smtp_smarthost: 'localhost:587'
  smtp_from: 'alerts@company.com'
  smtp_auth_username: 'alerts@company.com'
  smtp_auth_password: 'secure_password'

templates:
  - '/etc/alertmanager/templates/*.tmpl'

route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'default-receiver'
  
  routes:
    # Critical alerts go to on-call immediately
    - match:
        severity: critical
      receiver: 'critical-alerts'
      group_wait: 0s
      repeat_interval: 5m
      
    # Warning alerts during business hours
    - match:
        severity: warning
      receiver: 'warning-alerts'
      group_interval: 5m
      repeat_interval: 4h
      
    # Component-specific routing
    - match:
        component: bridge
      receiver: 'bridge-team'
      
    - match:
        component: network
      receiver: 'network-team'

inhibit_rules:
  # Inhibit warning alerts if critical alert is active
  - source_match:
      severity: 'critical'
    target_match:
      severity: 'warning'
    equal: ['alertname', 'instance']

receivers:
  - name: 'default-receiver'
    email_configs:
      - to: 'admin@company.com'
        subject: 'Rako Bridge Alert: {{ .GroupLabels.alertname }}'
        html: '{{ range .Alerts }}{{ .Annotations.description }}{{ end }}'

  - name: 'critical-alerts'
    email_configs:
      - to: 'oncall@company.com'
        subject: 'CRITICAL: Rako Bridge {{ .GroupLabels.alertname }}'
        html: |
          <h2>Critical Alert</h2>
          <p><strong>Alert:</strong> {{ .GroupLabels.alertname }}</p>
          <p><strong>Severity:</strong> {{ .GroupLabels.severity }}</p>
          <p><strong>Time:</strong> {{ .FiringAlerts | len }} firing, {{ .ResolvedAlerts | len }} resolved</p>
          
          {{ range .Alerts }}
          <h3>{{ .Labels.alertname }}</h3>
          <p><strong>Description:</strong> {{ .Annotations.description }}</p>
          <p><strong>Summary:</strong> {{ .Annotations.summary }}</p>
          <p><strong>Runbook:</strong> <a href="{{ .Annotations.runbook_url }}">{{ .Annotations.runbook_url }}</a></p>
          <p><strong>Instance:</strong> {{ .Labels.instance }}</p>
          <p><strong>Started:</strong> {{ .StartsAt }}</p>
          {{ end }}
          
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        channel: '#alerts-critical'
        title: 'Rako Bridge Critical Alert'
        text: |
          {{ range .Alerts }}
          *{{ .Labels.alertname }}* - {{ .Annotations.summary }}
          {{ .Annotations.description }}
          Runbook: {{ .Annotations.runbook_url }}
          {{ end }}
        
    pagerduty_configs:
      - service_key: 'your-pagerduty-service-key'
        description: 'Rako Bridge Critical Alert: {{ .GroupLabels.alertname }}'
        details:
          firing: '{{ .Alerts.Firing | len }}'
          resolved: '{{ .Alerts.Resolved | len }}'
          
  - name: 'warning-alerts'
    email_configs:
      - to: 'team@company.com'
        subject: 'Warning: Rako Bridge {{ .GroupLabels.alertname }}'
        html: '{{ template "email.default.html" . }}'
        
    slack_configs:
      - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        channel: '#alerts-warning'
        title: 'Rako Bridge Warning'
        text: |
          {{ range .Alerts }}
          {{ .Labels.alertname }}: {{ .Annotations.summary }}
          {{ end }}

  - name: 'bridge-team'
    email_configs:
      - to: 'bridge-team@company.com'
        subject: 'Rako Bridge Component Alert'
        
  - name: 'network-team'
    email_configs:
      - to: 'network-team@company.com'
        subject: 'Rako Network Alert'
```

## Performance Monitoring and Optimization

### Performance Baseline Metrics
```yaml
# Performance benchmarks and SLAs
performance_metrics:
  # Command processing SLAs
  command_response_time:
    p50: 50ms    # 50th percentile
    p95: 200ms   # 95th percentile  
    p99: 500ms   # 99th percentile
    max: 2000ms  # Maximum acceptable
    
  # System availability SLAs
  availability:
    bridge_uptime: 99.9%
    mqtt_uptime: 99.95%
    ha_uptime: 99.9%
    
  # Error rates
  error_rates:
    command_failure_rate: <1%
    connection_error_rate: <0.1%
    discovery_failure_rate: <0.5%
    
  # Resource usage thresholds
  resource_limits:
    cpu_usage: <80%
    memory_usage: <80%
    disk_usage: <90%
    network_utilization: <70%
    
  # Throughput targets  
  throughput:
    commands_per_second: 50
    state_updates_per_second: 100
    concurrent_devices: 100
```

### Performance Optimization Queries
```promql
# Prometheus queries for performance analysis

# Average command latency by protocol
avg(rate(rako_bridge_command_duration_seconds_sum[5m]) / rate(rako_bridge_command_duration_seconds_count[5m])) by (protocol)

# 95th percentile latency by room
histogram_quantile(0.95, rate(rako_bridge_command_duration_seconds_bucket[5m])) by (room_id)

# Error rate by component
rate(rako_bridge_errors_total[5m]) / rate(rako_bridge_commands_total[5m]) * 100

# Resource utilization trend
increase(container_memory_usage_bytes{name="rako_bridge_prod"}[1h]) / (1024*1024*1024)

# Connection stability
avg_over_time(rako_bridge_connection_status[1h])

# Protocol fallback rate
increase(rako_bridge_protocol_fallback_total[1h])

# Command queue depth (if available)
rako_bridge_command_queue_size

# Device response time distribution
histogram_quantile(0.50, rate(rako_bridge_command_duration_seconds_bucket[5m]))
histogram_quantile(0.95, rate(rako_bridge_command_duration_seconds_bucket[5m]))
histogram_quantile(0.99, rate(rako_bridge_command_duration_seconds_bucket[5m]))
```

## Capacity Planning and Scaling

### Capacity Monitoring
```python
# capacity_planning.py - Automated capacity analysis
import asyncio
import time
from dataclasses import dataclass
from typing import List, Dict, Any
import numpy as np

@dataclass
class CapacityMetric:
    name: str
    current_value: float
    historical_trend: List[float]
    capacity_limit: float
    projected_exhaustion_days: int = None
    recommendations: List[str] = None

class CapacityPlanner:
    def __init__(self, prometheus_client):
        self.prometheus = prometheus_client
        self.metrics_config = {
            'cpu_usage': {
                'query': 'rate(container_cpu_usage_seconds_total{name="rako_bridge_prod"}[5m]) * 100',
                'limit': 80.0,
                'unit': 'percent'
            },
            'memory_usage': {
                'query': '(container_memory_usage_bytes{name="rako_bridge_prod"} / container_spec_memory_limit_bytes{name="rako_bridge_prod"}) * 100',
                'limit': 80.0,
                'unit': 'percent'
            },
            'disk_usage': {
                'query': '(1 - (node_filesystem_avail_bytes / node_filesystem_size_bytes)) * 100',
                'limit': 85.0,
                'unit': 'percent'
            },
            'command_rate': {
                'query': 'rate(rako_bridge_commands_total[5m])',
                'limit': 100.0,
                'unit': 'commands/sec'
            },
            'device_count': {
                'query': 'sum(rako_bridge_devices_discovered)',
                'limit': 200.0,
                'unit': 'devices'
            }
        }
    
    async def analyze_capacity(self, days_history: int = 30) -> List[CapacityMetric]:
        """Analyze capacity trends and predict exhaustion."""
        results = []
        
        for metric_name, config in self.metrics_config.items():
            # Get current value
            current = await self._get_current_value(config['query'])
            
            # Get historical data
            historical = await self._get_historical_data(config['query'], days_history)
            
            # Calculate trend
            trend_slope = self._calculate_trend(historical)
            
            # Predict capacity exhaustion
            exhaustion_days = self._predict_exhaustion(
                current, config['limit'], trend_slope
            )
            
            # Generate recommendations
            recommendations = self._generate_recommendations(
                metric_name, current, config['limit'], trend_slope
            )
            
            metric = CapacityMetric(
                name=metric_name,
                current_value=current,
                historical_trend=historical[-7:],  # Last 7 days
                capacity_limit=config['limit'],
                projected_exhaustion_days=exhaustion_days,
                recommendations=recommendations
            )
            
            results.append(metric)
        
        return results
    
    async def _get_current_value(self, query: str) -> float:
        """Get current metric value from Prometheus."""
        result = await self.prometheus.query(query)
        if result and result['data']['result']:
            return float(result['data']['result'][0]['value'][1])
        return 0.0
    
    async def _get_historical_data(self, query: str, days: int) -> List[float]:
        """Get historical data points."""
        end_time = time.time()
        start_time = end_time - (days * 24 * 3600)
        
        result = await self.prometheus.query_range(
            query, start_time, end_time, '1d'
        )
        
        if result and result['data']['result']:
            values = result['data']['result'][0]['values']
            return [float(v[1]) for v in values]
        return []
    
    def _calculate_trend(self, data: List[float]) -> float:
        """Calculate linear trend slope."""
        if len(data) < 2:
            return 0.0
        
        x = np.arange(len(data))
        y = np.array(data)
        
        # Linear regression
        slope, intercept = np.polyfit(x, y, 1)
        return slope
    
    def _predict_exhaustion(self, current: float, limit: float, trend: float) -> int:
        """Predict days until capacity limit is reached."""
        if trend <= 0:
            return None  # Trend is flat or decreasing
        
        remaining_capacity = limit - current
        if remaining_capacity <= 0:
            return 0  # Already at or over limit
        
        days_to_exhaustion = remaining_capacity / trend
        return max(0, int(days_to_exhaustion))
    
    def _generate_recommendations(self, metric: str, current: float, 
                                limit: float, trend: float) -> List[str]:
        """Generate capacity planning recommendations."""
        recommendations = []
        utilization = current / limit
        
        if utilization > 0.9:
            recommendations.append(f"URGENT: {metric} is at {utilization:.1%} of capacity")
        elif utilization > 0.8:
            recommendations.append(f"WARNING: {metric} is at {utilization:.1%} of capacity")
        
        if trend > 0:
            if metric == 'cpu_usage':
                recommendations.extend([
                    "Consider increasing CPU allocation",
                    "Optimize command processing algorithms",
                    "Enable connection pooling if not already active"
                ])
            elif metric == 'memory_usage':
                recommendations.extend([
                    "Increase memory allocation",
                    "Review memory leaks",
                    "Optimize cache sizes"
                ])
            elif metric == 'disk_usage':
                recommendations.extend([
                    "Set up log rotation",
                    "Clean old backups", 
                    "Add more storage capacity"
                ])
            elif metric == 'command_rate':
                recommendations.extend([
                    "Consider horizontal scaling",
                    "Optimize command batching",
                    "Review command rate limiting"
                ])
            elif metric == 'device_count':
                recommendations.extend([
                    "Plan for multi-bridge architecture",
                    "Optimize device discovery",
                    "Consider device grouping strategies"
                ])
        
        return recommendations

# Usage example
async def run_capacity_analysis():
    prometheus_client = PrometheusClient('http://localhost:9090')
    planner = CapacityPlanner(prometheus_client)
    
    metrics = await planner.analyze_capacity(days_history=30)
    
    print("Capacity Planning Report")
    print("=" * 50)
    
    for metric in metrics:
        print(f"\n{metric.name.upper()}")
        print(f"Current: {metric.current_value:.2f}")
        print(f"Limit: {metric.capacity_limit:.2f}")
        print(f"Utilization: {(metric.current_value/metric.capacity_limit)*100:.1f}%")
        
        if metric.projected_exhaustion_days is not None:
            print(f"Projected exhaustion: {metric.projected_exhaustion_days} days")
        
        if metric.recommendations:
            print("Recommendations:")
            for rec in metric.recommendations:
                print(f"  - {rec}")
```

## Monitoring Automation

### Automated Monitoring Setup Script
```bash
# setup-monitoring.sh - Automated monitoring deployment
#!/bin/bash

set -e

MONITORING_DIR="/opt/monitoring"
PROMETHEUS_VERSION="2.40.7"
GRAFANA_VERSION="9.3.2"
ALERTMANAGER_VERSION="0.25.0"
LOKI_VERSION="2.7.1"

echo "=== Rako Bridge Monitoring Setup ==="

# Create directories
echo "Creating monitoring directories..."
mkdir -p $MONITORING_DIR/{prometheus,grafana,alertmanager,loki}/{config,data}

# Download and install Prometheus
echo "Installing Prometheus..."
cd /tmp
wget https://github.com/prometheus/prometheus/releases/download/v$PROMETHEUS_VERSION/prometheus-$PROMETHEUS_VERSION.linux-amd64.tar.gz
tar xzf prometheus-$PROMETHEUS_VERSION.linux-amd64.tar.gz
cp prometheus-$PROMETHEUS_VERSION.linux-amd64/{prometheus,promtool} /usr/local/bin/
cp -r prometheus-$PROMETHEUS_VERSION.linux-amd64/{consoles,console_libraries} $MONITORING_DIR/prometheus/

# Configure Prometheus
echo "Configuring Prometheus..."
cat > $MONITORING_DIR/prometheus/config/prometheus.yml << 'EOF'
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
  - job_name: 'rako-bridge'
    static_configs:
      - targets: ['localhost:9100']
    scrape_interval: 15s

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']
    scrape_interval: 15s

  - job_name: 'homeassistant'
    static_configs:
      - targets: ['localhost:8123']
    metrics_path: '/api/prometheus'
    authorization:
      credentials: 'YOUR_HA_TOKEN'
    scrape_interval: 30s
EOF

# Create alert rules
mkdir -p $MONITORING_DIR/prometheus/config/rules
cat > $MONITORING_DIR/prometheus/config/rules/rako-alerts.yml << 'EOF'
groups:
  - name: rako-bridge-alerts
    rules:
      - alert: RakoBridgeDown
        expr: up{job="rako-bridge"} == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Rako Bridge is down"
          description: "Rako Bridge has been down for more than 2 minutes"

      - alert: HighCommandFailureRate
        expr: rate(rako_bridge_commands_total{status="failed"}[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High command failure rate"
          description: "Command failure rate is {{ $value | humanizePercentage }}"
EOF

# Install and configure Grafana
echo "Installing Grafana..."
wget https://dl.grafana.com/oss/release/grafana-$GRAFANA_VERSION.linux-amd64.tar.gz
tar xzf grafana-$GRAFANA_VERSION.linux-amd64.tar.gz
cp -r grafana-$GRAFANA_VERSION/* $MONITORING_DIR/grafana/

# Configure Grafana
cat > $MONITORING_DIR/grafana/conf/defaults.ini << 'EOF'
[server]
http_port = 3000
domain = localhost

[database]
type = sqlite3
path = grafana.db

[security]
admin_user = admin
admin_password = secure_admin_password

[auth.anonymous]
enabled = false
EOF

# Create Grafana provisioning configuration
mkdir -p $MONITORING_DIR/grafana/conf/provisioning/{datasources,dashboards}

cat > $MONITORING_DIR/grafana/conf/provisioning/datasources/prometheus.yml << 'EOF'
apiVersion: 1
datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://localhost:9090
    isDefault: true
EOF

# Install AlertManager
echo "Installing AlertManager..."
wget https://github.com/prometheus/alertmanager/releases/download/v$ALERTMANAGER_VERSION/alertmanager-$ALERTMANAGER_VERSION.linux-amd64.tar.gz
tar xzf alertmanager-$ALERTMANAGER_VERSION.linux-amd64.tar.gz
cp alertmanager-$ALERTMANAGER_VERSION.linux-amd64/{alertmanager,amtool} /usr/local/bin/

# Configure AlertManager
cat > $MONITORING_DIR/alertmanager/config/alertmanager.yml << 'EOF'
global:
  smtp_smarthost: 'localhost:587'
  smtp_from: 'alerts@company.com'

route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'web.hook'

receivers:
  - name: 'web.hook'
    email_configs:
      - to: 'admin@company.com'
        subject: 'Rako Bridge Alert'
        body: |
          {{ range .Alerts }}
          Alert: {{ .Annotations.summary }}
          Description: {{ .Annotations.description }}
          {{ end }}
EOF

# Create systemd services
echo "Creating systemd services..."

# Prometheus service
cat > /etc/systemd/system/prometheus.service << EOF
[Unit]
Description=Prometheus Server
After=network.target

[Service]
User=prometheus
Group=prometheus
Type=simple
ExecStart=/usr/local/bin/prometheus \\
    --config.file=$MONITORING_DIR/prometheus/config/prometheus.yml \\
    --storage.tsdb.path=$MONITORING_DIR/prometheus/data \\
    --web.console.templates=$MONITORING_DIR/prometheus/consoles \\
    --web.console.libraries=$MONITORING_DIR/prometheus/console_libraries \\
    --web.listen-address=0.0.0.0:9090 \\
    --storage.tsdb.retention.time=30d

[Install]
WantedBy=multi-user.target
EOF

# Grafana service
cat > /etc/systemd/system/grafana.service << EOF
[Unit]
Description=Grafana instance
After=network.target

[Service]
Type=simple
User=grafana
Group=grafana
ExecStart=$MONITORING_DIR/grafana/bin/grafana-server \\
    --homepath=$MONITORING_DIR/grafana \\
    --config=$MONITORING_DIR/grafana/conf/defaults.ini
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# AlertManager service
cat > /etc/systemd/system/alertmanager.service << EOF
[Unit]
Description=AlertManager
After=network.target

[Service]
Type=simple
User=alertmanager
Group=alertmanager
ExecStart=/usr/local/bin/alertmanager \\
    --config.file=$MONITORING_DIR/alertmanager/config/alertmanager.yml \\
    --storage.path=$MONITORING_DIR/alertmanager/data \\
    --web.listen-address=0.0.0.0:9093

[Install]
WantedBy=multi-user.target
EOF

# Create users
echo "Creating monitoring users..."
useradd --no-create-home --shell /bin/false prometheus
useradd --no-create-home --shell /bin/false grafana
useradd --no-create-home --shell /bin/false alertmanager

# Set permissions
chown -R prometheus:prometheus $MONITORING_DIR/prometheus
chown -R grafana:grafana $MONITORING_DIR/grafana
chown -R alertmanager:alertmanager $MONITORING_DIR/alertmanager

# Enable and start services
echo "Starting monitoring services..."
systemctl daemon-reload
systemctl enable prometheus grafana alertmanager
systemctl start prometheus grafana alertmanager

# Verify services
echo "Verifying services..."
sleep 10

if systemctl is-active prometheus >/dev/null 2>&1; then
    echo "✓ Prometheus is running"
else
    echo "✗ Prometheus failed to start"
fi

if systemctl is-active grafana >/dev/null 2>&1; then
    echo "✓ Grafana is running"
else
    echo "✗ Grafana failed to start"
fi

if systemctl is-active alertmanager >/dev/null 2>&1; then
    echo "✓ AlertManager is running"
else
    echo "✗ AlertManager failed to start"
fi

echo ""
echo "=== Monitoring Setup Complete ==="
echo "Prometheus: http://localhost:9090"
echo "Grafana: http://localhost:3000 (admin/secure_admin_password)"
echo "AlertManager: http://localhost:9093"
echo ""
echo "Next steps:"
echo "1. Configure Grafana dashboards"
echo "2. Set up notification channels"
echo "3. Import Rako Bridge dashboards"
echo "4. Configure SSL certificates for production"
```

This comprehensive monitoring guide provides enterprise-grade observability for the Rako MQTT Bridge system. The setup includes metrics collection, alerting, log management, health checking, and capacity planning - all essential for production deployments.

---

**Last Updated**: January 2024  
**Version**: 1.0  
**Compatibility**: Rako MQTT Bridge 0.2.0+