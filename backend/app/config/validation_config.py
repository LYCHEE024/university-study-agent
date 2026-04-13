"""
Validation Strictness Configuration

Defines validation modes and strictness levels for quality checks.
User selected: STRICT mode with human review on warnings.
"""

from enum import Enum
from dataclasses import dataclass
from typing import Dict, Any


class ValidationMode(Enum):
    """Validation strictness levels"""
    STRICT = "strict"      # Auto-fail on all 6 issues, max quality
    BALANCED = "balanced"  # Fail on critical issues, warn on minor
    LENIENT = "lenient"    # Warn only, no auto-failures


class ValidationAction(Enum):
    """Actions to take when validation detects an issue"""
    FAIL = "fail"          # Fail validation, trigger retry
    WARN = "warn"          # Issue warning, request human review
    IGNORE = "ignore"      # Log but don't act


@dataclass
class ValidationConfig:
    """
    Configuration for validation pipeline

    Attributes:
        mode: Validation strictness mode
        actions: Dict mapping issue types to actions
        max_retries: Maximum retry attempts per page
        retry_timeout: Timeout in seconds for each retry
        human_review_on_warnings: Whether to pause for human review on warnings
        quality_score_threshold: Minimum quality score to pass (0-1 scale)
    """
    mode: ValidationMode
    actions: Dict[str, ValidationAction]
    max_retries: int
    retry_timeout: int
    human_review_on_warnings: bool
    quality_score_threshold: float


# ============================================================================
# STRICT MODE CONFIGURATION (User Selected)
# ============================================================================

STRICT_CONFIG = ValidationConfig(
    mode=ValidationMode.STRICT,

    actions={
        # All 6 quality issues auto-fail in strict mode
        'professor_impersonation': ValidationAction.FAIL,
        'forward_referencing': ValidationAction.FAIL,
        'uncertain_tone': ValidationAction.FAIL,
        'skipped_rows': ValidationAction.FAIL,
        'bad_analogies': ValidationAction.FAIL,
        'ai_markers': ValidationAction.FAIL,

        # Accuracy issues also fail
        'number_hallucination': ValidationAction.FAIL,
        'calculation_error': ValidationAction.FAIL,

        # Input validation issues fail immediately
        'missing_content': ValidationAction.FAIL,
        'missing_ocr': ValidationAction.FAIL,
        'corrupted_data': ValidationAction.FAIL,
    },

    max_retries=0,
    retry_timeout=120,
    human_review_on_warnings=False,
    quality_score_threshold=0.95
)


# ============================================================================
# BALANCED MODE CONFIGURATION
# ============================================================================

BALANCED_CONFIG = ValidationConfig(
    mode=ValidationMode.BALANCED,

    actions={
        # Critical issues fail
        'professor_impersonation': ValidationAction.FAIL,
        'forward_referencing': ValidationAction.FAIL,
        'uncertain_tone': ValidationAction.FAIL,
        'skipped_rows': ValidationAction.FAIL,

        # Minor issues warn
        'bad_analogies': ValidationAction.WARN,
        'ai_markers': ValidationAction.WARN,

        # Accuracy issues fail
        'number_hallucination': ValidationAction.FAIL,
        'calculation_error': ValidationAction.WARN,

        # Input validation issues fail
        'missing_content': ValidationAction.FAIL,
        'missing_ocr': ValidationAction.WARN,
        'corrupted_data': ValidationAction.FAIL,
    },

    max_retries=2,
    retry_timeout=120,
    human_review_on_warnings=True,
    quality_score_threshold=0.90  # 90% minimum
)


# ============================================================================
# LENIENT MODE CONFIGURATION
# ============================================================================

LENIENT_CONFIG = ValidationConfig(
    mode=ValidationMode.LENIENT,

    actions={
        # All quality issues only warn
        'professor_impersonation': ValidationAction.WARN,
        'forward_referencing': ValidationAction.WARN,
        'uncertain_tone': ValidationAction.WARN,
        'skipped_rows': ValidationAction.WARN,
        'bad_analogies': ValidationAction.WARN,
        'ai_markers': ValidationAction.IGNORE,

        # Accuracy issues warn
        'number_hallucination': ValidationAction.WARN,
        'calculation_error': ValidationAction.WARN,

        # Only critical input issues fail
        'missing_content': ValidationAction.FAIL,
        'missing_ocr': ValidationAction.WARN,
        'corrupted_data': ValidationAction.FAIL,
    },

    max_retries=1,
    retry_timeout=60,
    human_review_on_warnings=False,  # No human review in lenient mode
    quality_score_threshold=0.80  # 80% minimum
)


# ============================================================================
# CURRENT CONFIGURATION (User Selected: STRICT)
# ============================================================================

CURRENT_MODE = ValidationMode.STRICT
CURRENT_CONFIG = STRICT_CONFIG


# ============================================================================
# CONFIGURATION REGISTRY
# ============================================================================

VALIDATION_CONFIGS: Dict[ValidationMode, ValidationConfig] = {
    ValidationMode.STRICT: STRICT_CONFIG,
    ValidationMode.BALANCED: BALANCED_CONFIG,
    ValidationMode.LENIENT: LENIENT_CONFIG,
}


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_validation_config(mode: ValidationMode = None) -> ValidationConfig:
    """
    Get validation configuration for a mode

    Args:
        mode: ValidationMode enum (defaults to CURRENT_MODE)

    Returns:
        ValidationConfig for the mode
    """
    if mode is None:
        mode = CURRENT_MODE
    return VALIDATION_CONFIGS.get(mode, STRICT_CONFIG)


def should_fail(issue_type: str, config: ValidationConfig = None) -> bool:
    """
    Check if an issue type should fail validation

    Args:
        issue_type: Type of validation issue
        config: ValidationConfig (defaults to CURRENT_CONFIG)

    Returns:
        True if should fail, False otherwise
    """
    if config is None:
        config = CURRENT_CONFIG

    action = config.actions.get(issue_type, ValidationAction.WARN)
    return action == ValidationAction.FAIL


def should_warn(issue_type: str, config: ValidationConfig = None) -> bool:
    """
    Check if an issue type should trigger a warning

    Args:
        issue_type: Type of validation issue
        config: ValidationConfig (defaults to CURRENT_CONFIG)

    Returns:
        True if should warn, False otherwise
    """
    if config is None:
        config = CURRENT_CONFIG

    action = config.actions.get(issue_type, ValidationAction.WARN)
    return action == ValidationAction.WARN


def get_action(issue_type: str, config: ValidationConfig = None) -> ValidationAction:
    """
    Get the action for an issue type

    Args:
        issue_type: Type of validation issue
        config: ValidationConfig (defaults to CURRENT_CONFIG)

    Returns:
        ValidationAction enum
    """
    if config is None:
        config = CURRENT_CONFIG

    return config.actions.get(issue_type, ValidationAction.WARN)


# ============================================================================
# QUALITY SCORE WEIGHTS
# ============================================================================

QUALITY_WEIGHTS = {
    'accuracy': 0.40,        # 40% - Most important
    'completeness': 0.30,    # 30% - Second most important
    'professionalism': 0.20, # 20% - Third
    'subject_alignment': 0.10 # 10% - Fourth
}


if __name__ == "__main__":
    print("Validation Configuration System loaded successfully")
    print(f"Current mode: {CURRENT_MODE.value}")
    print(f"Max retries: {CURRENT_CONFIG.max_retries}")
    print(f"Human review on warnings: {CURRENT_CONFIG.human_review_on_warnings}")
    print(f"Quality threshold: {CURRENT_CONFIG.quality_score_threshold}")
