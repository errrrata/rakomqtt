"""Structured logging configuration for the Rako MQTT Bridge."""

import logging
import json
import sys
from typing import Dict, Any, Optional
from datetime import datetime
from contextlib import contextmanager


class StructuredFormatter(logging.Formatter):
    """Custom formatter that outputs structured JSON logs."""
    
    def __init__(self, include_extra: bool = True):
        super().__init__()
        self.include_extra = include_extra
        
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as structured JSON."""
        # Base log entry
        log_entry = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry['exception'] = self.formatException(record.exc_info)
            
        # Add any extra context
        if self.include_extra and hasattr(record, '__dict__'):
            # Add extra fields that aren't standard logging attributes
            standard_attrs = {
                'name', 'msg', 'args', 'levelname', 'levelno', 'pathname', 'filename',
                'module', 'exc_info', 'exc_text', 'stack_info', 'lineno', 'funcName',
                'created', 'msecs', 'relativeCreated', 'thread', 'threadName',
                'processName', 'process', 'message'
            }
            
            extra_data = {
                key: value for key, value in record.__dict__.items()
                if key not in standard_attrs and not key.startswith('_')
            }
            
            if extra_data:
                log_entry['context'] = extra_data
                
        return json.dumps(log_entry, ensure_ascii=False, default=str)


class ContextLogger:
    """Logger wrapper that supports structured logging with context."""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self._context: Dict[str, Any] = {}
        
    def add_context(self, **kwargs) -> None:
        """Add persistent context to all log messages."""
        self._context.update(kwargs)
        
    def remove_context(self, *keys) -> None:
        """Remove specific context keys."""
        for key in keys:
            self._context.pop(key, None)
            
    def clear_context(self) -> None:
        """Clear all context."""
        self._context.clear()
        
    @contextmanager
    def context(self, **kwargs):
        """Temporary context for a block of code."""
        old_context = self._context.copy()
        self._context.update(kwargs)
        try:
            yield self
        finally:
            self._context = old_context
            
    def _log_with_context(self, level: int, msg: str, *args, **kwargs):
        """Log message with context."""
        # Merge context with any additional kwargs
        extra = self._context.copy()
        extra.update(kwargs.pop('extra', {}))
        
        if extra:
            kwargs['extra'] = extra
            
        self.logger.log(level, msg, *args, **kwargs)
        
    def debug(self, msg: str, *args, **kwargs):
        """Log debug message with context."""
        self._log_with_context(logging.DEBUG, msg, *args, **kwargs)
        
    def info(self, msg: str, *args, **kwargs):
        """Log info message with context."""
        self._log_with_context(logging.INFO, msg, *args, **kwargs)
        
    def warning(self, msg: str, *args, **kwargs):
        """Log warning message with context."""
        self._log_with_context(logging.WARNING, msg, *args, **kwargs)
        
    def error(self, msg: str, *args, **kwargs):
        """Log error message with context."""
        self._log_with_context(logging.ERROR, msg, *args, **kwargs)
        
    def critical(self, msg: str, *args, **kwargs):
        """Log critical message with context."""
        self._log_with_context(logging.CRITICAL, msg, *args, **kwargs)
        
    def exception(self, msg: str, *args, **kwargs):
        """Log exception with context."""
        kwargs['exc_info'] = True
        self._log_with_context(logging.ERROR, msg, *args, **kwargs)


# Global logger instances for different components
bridge_logger = ContextLogger('rako_mqtt_bridge.bridge')
protocol_logger = ContextLogger('rako_mqtt_bridge.protocol') 
discovery_logger = ContextLogger('rako_mqtt_bridge.discovery')
channel_logger = ContextLogger('rako_mqtt_bridge.channel')
http_logger = ContextLogger('rako_mqtt_bridge.http')


def setup_structured_logging(level: str = "INFO", use_json: bool = False, 
                           log_file: Optional[str] = None) -> None:
    """Configure structured logging for the application."""
    
    # Convert string level to logging constant
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    
    # Configure root logger
    root_logger = logging.getLogger('rako_mqtt_bridge')
    root_logger.setLevel(numeric_level)
    
    # Remove existing handlers to avoid duplication
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    
    if use_json:
        console_handler.setFormatter(StructuredFormatter())
    else:
        # Human-readable format for development
        format_str = '%(asctime)s [%(levelname)8s] %(name)s: %(message)s'
        console_handler.setFormatter(logging.Formatter(format_str))
        
    root_logger.addHandler(console_handler)
    
    # File handler if specified
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(StructuredFormatter())
        root_logger.addHandler(file_handler)
        
    # Silence noisy third-party loggers
    logging.getLogger('aiohttp').setLevel(logging.WARNING)
    logging.getLogger('asyncio').setLevel(logging.WARNING)
    logging.getLogger('paho').setLevel(logging.WARNING)
    
    root_logger.info("Structured logging configured", extra={
        'level': level,
        'json_format': use_json,
        'log_file': log_file
    })


def log_rako_command(room_id: int, channel_id: int, command_type: str, 
                    data: Dict[str, Any] = None) -> ContextLogger:
    """Create logger with Rako command context."""
    logger = ContextLogger('rako_mqtt_bridge.command')
    context = {
        'room_id': room_id,
        'channel_id': channel_id,
        'command_type': command_type
    }
    if data:
        context['command_data'] = data
    logger.add_context(**context)
    return logger


def log_mqtt_message(topic: str, payload_size: int, qos: int = 1, 
                    direction: str = 'outbound') -> ContextLogger:
    """Create logger with MQTT message context."""
    logger = ContextLogger('rako_mqtt_bridge.mqtt')
    logger.add_context(
        mqtt_topic=topic,
        payload_size=payload_size,
        qos=qos,
        direction=direction
    )
    return logger


def log_bridge_operation(operation: str, bridge_host: str) -> ContextLogger:
    """Create logger with bridge operation context.""" 
    logger = ContextLogger('rako_mqtt_bridge.bridge_ops')
    logger.add_context(
        operation=operation,
        bridge_host=bridge_host
    )
    return logger