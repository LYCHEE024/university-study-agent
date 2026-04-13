"""
Human Review Handler - Interactive review workflow for validation warnings

When validation produces warnings (not errors), this handler:
1. Pauses generation
2. Displays page preview and warnings
3. Prompts user for decision (Approve, Reject, Edit)
4. Handles user decision appropriately

This enables human oversight for edge cases that automated validation cannot definitively judge.
"""

from typing import Dict, List, Any, Optional
from enum import Enum
import logging

from app.validators import ValidationResult

logger = logging.getLogger(__name__)


class ReviewDecision(Enum):
    """User decision for human review"""
    APPROVE = "approve"      # Accept content with warnings
    REJECT = "reject"        # Discard and regenerate
    EDIT = "edit"            # Manually edit content
    SKIP = "skip"            # Skip this page (mark as reviewed)


class HumanReviewHandler:
    """
    Handles human review workflow for validation warnings

    Purpose: Enable human oversight for edge cases
    """

    def __init__(self, interactive: bool = True):
        """
        Initialize human review handler

        Args:
            interactive: If False, auto-approve all warnings (for batch processing)
        """
        self.interactive = interactive
        self.review_history = []  # Track all review decisions

    def review_warnings(
        self,
        page: Dict,
        validation_result: ValidationResult,
        page_number: int
    ) -> ReviewDecision:
        """
        Pause generation and ask user to review warnings

        Args:
            page: The generated page with warnings
            validation_result: Validation result with warnings
            page_number: Page number

        Returns:
            ReviewDecision (APPROVE, REJECT, EDIT, SKIP)
        """
        if not self.interactive:
            # Auto-approve in non-interactive mode
            logger.info(f"Page {page_number}: Auto-approving warnings (non-interactive mode)")
            self._record_decision(page_number, ReviewDecision.APPROVE, validation_result)
            return ReviewDecision.APPROVE

        # Display review interface
        self._display_review_interface(page, validation_result, page_number)

        # Prompt for decision
        decision = self._prompt_for_decision()

        # Record decision
        self._record_decision(page_number, decision, validation_result)

        return decision

    def _display_review_interface(
        self,
        page: Dict,
        validation_result: ValidationResult,
        page_number: int
    ):
        """Display review interface in terminal"""
        print("\n" + "=" * 80)
        print(f"⚠️  HUMAN REVIEW REQUIRED - Page {page_number}")
        print("=" * 80)

        # Display warnings
        print(f"\n📋 Warnings ({len(validation_result.warnings)}):")
        for i, warning in enumerate(validation_result.warnings, 1):
            print(f"\n  {i}. {warning.issue_type.upper()}")
            print(f"     Message: {warning.message}")
            if warning.context:
                print(f"     Context: {warning.context[:100]}...")
            if warning.suggestion:
                print(f"     Suggestion: {warning.suggestion}")

        # Display content preview
        content = page.get('content', '')
        print(f"\n📄 Generated Content Preview:")
        print("-" * 80)
        preview_length = 500
        if len(content) > preview_length:
            print(content[:preview_length] + "...")
            print(f"\n[Content truncated - showing first {preview_length} chars of {len(content)} total]")
        else:
            print(content)
        print("-" * 80)

    def _prompt_for_decision(self) -> ReviewDecision:
        """Prompt user for review decision"""
        print("\n🤔 What would you like to do?")
        print("  [A] Approve - Accept content with warnings")
        print("  [R] Reject - Discard and regenerate with stricter instructions")
        print("  [E] Edit - Manually edit the generated content (opens editor)")
        print("  [S] Skip - Skip this page and continue")

        while True:
            try:
                decision_input = input("\nYour decision [A/R/E/S]: ").strip().upper()

                if decision_input == 'A':
                    return ReviewDecision.APPROVE
                elif decision_input == 'R':
                    return ReviewDecision.REJECT
                elif decision_input == 'E':
                    return ReviewDecision.EDIT
                elif decision_input == 'S':
                    return ReviewDecision.SKIP
                else:
                    print("❌ Invalid input. Please enter A, R, E, or S.")

            except KeyboardInterrupt:
                print("\n\n⚠️  Review interrupted. Defaulting to APPROVE.")
                return ReviewDecision.APPROVE
            except EOFError:
                print("\n\n⚠️  No input available. Defaulting to APPROVE.")
                return ReviewDecision.APPROVE

    def manual_edit(self, page: Dict) -> Dict:
        """
        Open editor for manual content editing

        Args:
            page: Page dict to edit

        Returns:
            Edited page dict
        """
        import tempfile
        import subprocess
        import os

        content = page.get('content', '')

        # Create temporary file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write(content)
            temp_path = f.name

        try:
            # Open editor (use EDITOR env var, fallback to nano/vim/vi)
            editor = os.environ.get('EDITOR', 'nano')
            subprocess.call([editor, temp_path])

            # Read edited content
            with open(temp_path, 'r', encoding='utf-8') as f:
                edited_content = f.read()

            # Update page
            edited_page = page.copy()
            edited_page['content'] = edited_content
            edited_page['manually_edited'] = True

            logger.info(f"Page {page.get('page_number')} manually edited")
            return edited_page

        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    def _record_decision(
        self,
        page_number: int,
        decision: ReviewDecision,
        validation_result: ValidationResult
    ):
        """Record review decision for statistics"""
        self.review_history.append({
            'page_number': page_number,
            'decision': decision.value,
            'warnings': [
                {
                    'type': w.issue_type,
                    'message': w.message
                }
                for w in validation_result.warnings
            ],
            'warning_count': len(validation_result.warnings)
        })

        logger.info(
            f"Page {page_number}: Human review decision = {decision.value} "
            f"({len(validation_result.warnings)} warnings)"
        )

    def get_review_stats(self) -> Dict[str, Any]:
        """
        Get review statistics

        Returns:
            Dict with review stats
        """
        if not self.review_history:
            return {
                'total_reviews': 0,
                'decisions': {},
                'pages_reviewed': []
            }

        # Count decisions
        decision_counts = {}
        for record in self.review_history:
            decision = record['decision']
            decision_counts[decision] = decision_counts.get(decision, 0) + 1

        # Get pages reviewed
        pages_reviewed = [record['page_number'] for record in self.review_history]

        return {
            'total_reviews': len(self.review_history),
            'decisions': decision_counts,
            'pages_reviewed': pages_reviewed,
            'review_history': self.review_history
        }

    def reset(self):
        """Reset review history"""
        self.review_history = []


def review_page_warnings(
    page: Dict,
    validation_result: ValidationResult,
    page_number: int,
    interactive: bool = True
) -> ReviewDecision:
    """
    Convenience function to review page warnings

    Args:
        page: Generated page dict
        validation_result: Validation result with warnings
        page_number: Page number
        interactive: Enable interactive mode

    Returns:
        ReviewDecision
    """
    handler = HumanReviewHandler(interactive=interactive)
    return handler.review_warnings(page, validation_result, page_number)


if __name__ == "__main__":
    print("HumanReviewHandler module loaded successfully")
    print("Use HumanReviewHandler() to create a review handler instance")
