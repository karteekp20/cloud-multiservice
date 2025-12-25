"""Shared exceptions"""


class CloudServiceException(Exception):
    """Base exception for cloud services"""
    pass


class ResourceNotFoundError(CloudServiceException):
    """Raised when a resource is not found"""
    pass


class ValidationError(CloudServiceException):
    """Raised when validation fails"""
    pass


class UnauthorizedError(CloudServiceException):
    """Raised when user is not authorized"""
    pass


class ExternalServiceError(CloudServiceException):
    """Raised when external service fails"""
    pass
