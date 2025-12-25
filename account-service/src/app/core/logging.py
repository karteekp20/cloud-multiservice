"""Structured Logging Configuration"""

import logging
import json
import sys
from typing import Any, Dict
from datetime import datetime, UTC


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        correlation_id = getattr(record, "correlation_id", None)
        if correlation_id:
            log_data["correlation_id"] = correlation_id
        
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)
        
        return json.dumps(log_data)


class CorrelationIdFilter(logging.Filter):
    """Filter to add correlation ID to all log records"""
    
    def filter(self, record: logging.LogRecord) -> bool:
        correlation_id = getattr(record, "correlation_id", None)
        if not correlation_id:
            correlation_id = "no-correlation-id"
        record.correlation_id = correlation_id
        return True


def setup_logging(settings) -> None:
    """Initialize logging configuration"""
    
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.LOG_LEVEL)
    
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.LOG_LEVEL)
    console_handler.addFilter(CorrelationIdFilter())
    
    if settings.LOG_FORMAT == "json":
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
    
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    logging.getLogger("sqlalchemy").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.LoggerAdapter:
    """Get logger with correlation ID support"""
    base_logger = logging.getLogger(name)
    
    class CorrelationIdAdapter(logging.LoggerAdapter):
        def process(self, msg: str, kwargs: Dict[str, Any]):
            extra = kwargs.pop("extra", {})
            if extra:
                kwargs["extra"] = {"extra_data": extra}
            return msg, kwargs
    
    return CorrelationIdAdapter(base_logger, {})
