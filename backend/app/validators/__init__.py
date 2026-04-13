"""
Validators Package

Provides validation infrastructure for pre-generation and post-generation quality checks.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class ValidationSeverity(Enum):
    """Severity levels for validation issues"""
    ERROR = "error"      # Critical issue, must fail
    WARNING = "warning"  # Non-critical issue, may need review
    INFO = "info"        # Informational message


@dataclass
class ValidationIssue:
    """
    Represents a single validation issue

    Attributes:
        issue_type: Type of issue (e.g., 'professor_impersonation', 'forward_referencing')
        severity: Severity level (ERROR, WARNING, INFO)
        message: Human-readable description of the issue
        context: Optional context snippet showing the issue
        location: Optional location information (page number, line number, etc.)
        suggestion: Optional suggestion for fixing the issue
    """
    issue_type: str
    severity: ValidationSeverity
    message: str
    context: Optional[str] = None
    location: Optional[Dict[str, Any]] = None
    suggestion: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'issue_type': self.issue_type,
            'severity': self.severity.value,
            'message': self.message,
            'context': self.context,
            'location': self.location,
            'suggestion': self.suggestion
        }


@dataclass
class ValidationResult:
    """
    Result of a validation check

    Attributes:
        passed: Whether validation passed (no errors)
        errors: List of error-level issues
        warnings: List of warning-level issues
        info: List of informational messages
        validator_name: Name of the validator that produced this result
        metadata: Optional metadata about the validation
    """
    passed: bool
    errors: List[ValidationIssue] = field(default_factory=list)
    warnings: List[ValidationIssue] = field(default_factory=list)
    info: List[ValidationIssue] = field(default_factory=list)
    validator_name: str = "unknown"
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def has_errors(self) -> bool:
        """Check if there are any errors"""
        return len(self.errors) > 0

    @property
    def has_warnings(self) -> bool:
        """Check if there are any warnings"""
        return len(self.warnings) > 0

    @property
    def total_issues(self) -> int:
        """Total number of issues (errors + warnings)"""
        return len(self.errors) + len(self.warnings)

    def add_error(self, issue_type: str, message: str, context: str = None,
                  location: Dict = None, suggestion: str = None):
        """Add an error-level issue"""
        self.errors.append(ValidationIssue(
            issue_type=issue_type,
            severity=ValidationSeverity.ERROR,
            message=message,
            context=context,
            location=location,
            suggestion=suggestion
        ))
        self.passed = False

    def add_warning(self, issue_type: str, message: str, context: str = None,
                    location: Dict = None, suggestion: str = None):
        """Add a warning-level issue"""
        self.warnings.append(ValidationIssue(
            issue_type=issue_type,
            severity=ValidationSeverity.WARNING,
            message=message,
            context=context,
            location=location,
            suggestion=suggestion
        ))

    def add_info(self, issue_type: str, message: str, context: str = None,
                 location: Dict = None):
        """Add an informational message"""
        self.info.append(ValidationIssue(
            issue_type=issue_type,
            severity=ValidationSeverity.INFO,
            message=message,
            context=context,
            location=location
        ))

    def merge(self, other: 'ValidationResult'):
        """Merge another validation result into this one"""
        self.errors.extend(other.errors)
        self.warnings.extend(other.warnings)
        self.info.extend(other.info)
        if other.has_errors:
            self.passed = False
        self.metadata.update(other.metadata)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            'passed': self.passed,
            'validator_name': self.validator_name,
            'errors': [e.to_dict() for e in self.errors],
            'warnings': [w.to_dict() for w in self.warnings],
            'info': [i.to_dict() for i in self.info],
            'total_issues': self.total_issues,
            'metadata': self.metadata
        }

    def __str__(self) -> str:
        """Human-readable string representation"""
        status = "✅ PASSED" if self.passed else "❌ FAILED"
        lines = [f"{status} - {self.validator_name}"]

        if self.errors:
            lines.append(f"  Errors: {len(self.errors)}")
            for error in self.errors[:3]:  # Show first 3
                lines.append(f"    - {error.message}")
            if len(self.errors) > 3:
                lines.append(f"    ... and {len(self.errors) - 3} more")

        if self.warnings:
            lines.append(f"  Warnings: {len(self.warnings)}")
            for warning in self.warnings[:3]:  # Show first 3
                lines.append(f"    - {warning.message}")
            if len(self.warnings) > 3:
                lines.append(f"    ... and {len(self.warnings) - 3} more")

        return "\n".join(lines)


class BaseValidator:
    """
    Base class for all validators

    Subclasses should implement the validate() method.
    """

    def __init__(self, name: str = None):
        self.name = name or self.__class__.__name__

    def validate(self, data: Any) -> ValidationResult:
        """
        Validate the given data

        Args:
            data: Data to validate (type depends on validator)

        Returns:
            ValidationResult with errors, warnings, and info

        Raises:
            NotImplementedError: Must be implemented by subclasses
        """
        raise NotImplementedError("Subclasses must implement validate()")

    def _create_result(self, passed: bool = True) -> ValidationResult:
        """Create a new ValidationResult with this validator's name"""
        return ValidationResult(passed=passed, validator_name=self.name)


class ValidationError(Exception):
    """
    Exception raised when validation fails critically

    This is used for validation failures that should stop the generation process.
    """

    def __init__(self, message: str, validation_result: ValidationResult = None):
        super().__init__(message)
        self.validation_result = validation_result


# Export main classes
__all__ = [
    'ValidationSeverity',
    'ValidationIssue',
    'ValidationResult',
    'BaseValidator',
    'ValidationError'
]
