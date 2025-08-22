"""Result pattern for consistent error handling across the codebase."""

import logging
from typing import Generic, TypeVar, Optional, Union, Any, Callable, Awaitable
from dataclasses import dataclass
from enum import Enum

_LOGGER = logging.getLogger(__name__)

T = TypeVar('T')
U = TypeVar('U')


class ErrorSeverity(Enum):
    """Error severity levels for better error categorization."""
    LOW = "low"           # Minor issues, system continues normally
    MEDIUM = "medium"     # Notable issues that may affect functionality  
    HIGH = "high"         # Serious issues that significantly impact functionality
    CRITICAL = "critical" # Critical failures that may cause system instability


@dataclass(frozen=True)
class Error:
    """Structured error information."""
    message: str
    code: Optional[str] = None
    severity: ErrorSeverity = ErrorSeverity.MEDIUM
    details: Optional[dict] = None
    cause: Optional[Exception] = None
    
    def log(self) -> None:
        """Log the error with appropriate level based on severity."""
        log_message = f"{self.message}"
        if self.code:
            log_message = f"[{self.code}] {log_message}"
            
        context = {}
        if self.details:
            context.update(self.details)
        if self.cause:
            context['cause'] = str(self.cause)
            
        match self.severity:
            case ErrorSeverity.LOW:
                _LOGGER.debug(log_message, extra=context)
            case ErrorSeverity.MEDIUM:
                _LOGGER.warning(log_message, extra=context)
            case ErrorSeverity.HIGH:
                _LOGGER.error(log_message, extra=context)
            case ErrorSeverity.CRITICAL:
                _LOGGER.critical(log_message, extra=context)


@dataclass(frozen=True)
class Result(Generic[T]):
    """Result type for consistent error handling."""
    _value: Optional[T] = None
    _error: Optional[Error] = None
    
    @property
    def is_ok(self) -> bool:
        """Check if result represents success."""
        return self._error is None
        
    @property
    def is_error(self) -> bool:
        """Check if result represents an error."""
        return self._error is not None
        
    @property 
    def value(self) -> T:
        """Get the success value, raising if result is an error."""
        if self._error is not None:
            self._error.log()
            raise RuntimeError(f"Result contains error: {self._error.message}")
        return self._value
        
    @property
    def error(self) -> Error:
        """Get the error, raising if result is successful."""
        if self._error is None:
            raise RuntimeError("Result contains no error")
        return self._error
        
    def value_or(self, default: T) -> T:
        """Get value or return default if error."""
        return self._value if self.is_ok else default
        
    def value_or_none(self) -> Optional[T]:
        """Get value or None if error."""
        return self._value if self.is_ok else None
        
    def map(self, func: Callable[[T], U]) -> 'Result[U]':
        """Transform success value, preserving errors."""
        if self.is_error:
            return Result.error(self._error)
        try:
            return Result.ok(func(self._value))
        except Exception as e:
            return Result.error(Error(
                message=f"Map operation failed: {e}",
                severity=ErrorSeverity.HIGH,
                cause=e
            ))
            
    def and_then(self, func: Callable[[T], 'Result[U]']) -> 'Result[U]':
        """Chain operations that return Results."""
        if self.is_error:
            return Result.error(self._error)
        try:
            return func(self._value)
        except Exception as e:
            return Result.error(Error(
                message=f"Chained operation failed: {e}",
                severity=ErrorSeverity.HIGH,
                cause=e
            ))
            
    def log_if_error(self) -> 'Result[T]':
        """Log error if present and return self."""
        if self.is_error:
            self._error.log()
        return self
        
    @staticmethod
    def ok(value: T) -> 'Result[T]':
        """Create successful result."""
        return Result(_value=value)
        
    @staticmethod
    def error(error: Error) -> 'Result[T]':
        """Create error result."""
        return Result(_error=error)
        
    @staticmethod
    def from_exception(exc: Exception, message: str = None, 
                      code: str = None, severity: ErrorSeverity = ErrorSeverity.MEDIUM) -> 'Result[T]':
        """Create error result from exception."""
        error_message = message or str(exc)
        return Result.error(Error(
            message=error_message,
            code=code,
            severity=severity,
            cause=exc
        ))
        
    @staticmethod
    def wrap(func: Callable[[], T], error_message: str = None, 
            code: str = None, severity: ErrorSeverity = ErrorSeverity.MEDIUM) -> 'Result[T]':
        """Wrap a function call in Result error handling."""
        try:
            return Result.ok(func())
        except Exception as e:
            return Result.from_exception(e, error_message, code, severity)
            
    @staticmethod
    async def wrap_async(func: Callable[[], Awaitable[T]], error_message: str = None,
                        code: str = None, severity: ErrorSeverity = ErrorSeverity.MEDIUM) -> 'Result[T]':
        """Wrap an async function call in Result error handling."""
        try:
            result = await func()
            return Result.ok(result)
        except Exception as e:
            return Result.from_exception(e, error_message, code, severity)


# Convenience functions for common error types
def network_error(message: str, cause: Exception = None) -> Error:
    """Create network-related error."""
    return Error(
        message=message,
        code="NETWORK_ERROR", 
        severity=ErrorSeverity.HIGH,
        cause=cause
    )


def protocol_error(message: str, cause: Exception = None) -> Error:
    """Create protocol-related error."""
    return Error(
        message=message,
        code="PROTOCOL_ERROR",
        severity=ErrorSeverity.HIGH,
        cause=cause
    )


def config_error(message: str, cause: Exception = None) -> Error:
    """Create configuration-related error."""
    return Error(
        message=message,
        code="CONFIG_ERROR",
        severity=ErrorSeverity.HIGH,
        cause=cause
    )


def bridge_error(message: str, cause: Exception = None) -> Error:
    """Create bridge communication error.""" 
    return Error(
        message=message,
        code="BRIDGE_ERROR",
        severity=ErrorSeverity.HIGH,
        cause=cause
    )


def mqtt_error(message: str, cause: Exception = None) -> Error:
    """Create MQTT-related error."""
    return Error(
        message=message,
        code="MQTT_ERROR",
        severity=ErrorSeverity.HIGH,
        cause=cause
    )


# Type aliases for common Result types
NetworkResult = Result[Any]
BridgeResult = Result[Any] 
ConfigResult = Result[Any]