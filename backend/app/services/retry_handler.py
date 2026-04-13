"""
Retry Handler - Error recovery and regeneration logic

When validation fails, this handler:
1. Analyzes validation errors to determine root cause
2. Builds error-specific fix instructions
3. Enhances prompt with targeted fixes
4. Regenerates page with custom prompt
5. Re-validates
6. Max 2 retries per page

This enables automatic error recovery without manual intervention.
"""

from typing import Dict, List, Any, Optional
import logging

from app.validators import ValidationResult
from app.config.validation_config import STRICT_CONFIG

logger = logging.getLogger(__name__)


class RetryHandler:
    """
    Handles automatic retry and error recovery for failed validations

    Purpose: Fix validation errors automatically by enhancing prompts
    """

    def __init__(self, max_retries: int = None):
        """
        Initialize retry handler

        Args:
            max_retries: Maximum retries per page (default from STRICT_CONFIG)
        """
        self.max_retries = max_retries or STRICT_CONFIG.max_retries
        self.retry_count = {}  # Track retries per page

    def should_retry(self, page_number: int, validation_result: ValidationResult) -> bool:
        """
        Determine if page should be retried

        Args:
            page_number: Page number
            validation_result: Validation result

        Returns:
            True if should retry, False otherwise
        """
        # Check if max retries reached
        current_retries = self.retry_count.get(page_number, 0)
        if current_retries >= self.max_retries:
            logger.warning(
                f"Page {page_number}: Max retries ({self.max_retries}) reached. "
                f"Accepting page with errors."
            )
            return False

        # Only retry if there are errors (not just warnings)
        if not validation_result.has_errors:
            return False

        return True

    def build_fix_instructions(self, validation_result: ValidationResult) -> str:
        """
        Build error-specific fix instructions for prompt enhancement

        Analyzes validation errors and creates targeted instructions to fix them.

        Args:
            validation_result: Validation result with errors

        Returns:
            Fix instructions string to append to prompt
        """
        fix_instructions = []

        # Group errors by type
        error_types = {}
        for error in validation_result.errors:
            error_type = error.issue_type
            if error_type not in error_types:
                error_types[error_type] = []
            error_types[error_type].append(error)

        # Build fix instructions for each error type
        for error_type, errors in error_types.items():
            if error_type == 'professor_impersonation':
                fix_instructions.append(
                    "🚨 CRITICAL FIX REQUIRED - Professor Impersonation:\n"
                    "- NEVER use first-person language like '我是', 'I am', '欢迎来到'\n"
                    "- Write in THIRD-PERSON educational style only\n"
                    "- Example: Instead of '我是教授', write '教授解释说' or '根据课程材料'\n"
                    "- This is a ZERO TOLERANCE issue - any first-person language will fail validation\n"
                )

            elif error_type == 'forward_referencing':
                # Extract referenced pages
                ref_pages = set()
                for error in errors:
                    location = error.location or {}
                    ref_page = location.get('referenced_page')
                    if ref_page:
                        ref_pages.add(ref_page)

                fix_instructions.append(
                    f"🚨 CRITICAL FIX REQUIRED - Forward-Referencing:\n"
                    f"- You referenced future pages: {sorted(ref_pages)}\n"
                    f"- ONLY reference CURRENT and EARLIER pages\n"
                    f"- When explaining this page, you can ONLY use information from this page and previous pages\n"
                    f"- Do NOT mention or use numbers from future pages\n"
                    f"- This is a ZERO TOLERANCE issue - any forward reference will fail validation\n"
                )

            elif error_type == 'uncertain_tone':
                # Extract uncertain phrases
                uncertain_phrases = set()
                for error in errors:
                    context = error.context or ""
                    # Extract the uncertain phrase from context
                    for phrase in ['可能是', '也许', '要么是', '或者是', 'might be', 'could be']:
                        if phrase in context:
                            uncertain_phrases.add(phrase)

                fix_instructions.append(
                    f"🚨 CRITICAL FIX REQUIRED - Uncertain Tone:\n"
                    f"- You used uncertain language: {', '.join(uncertain_phrases)}\n"
                    f"- NEVER use: '可能是', '也许', '要么是', '或者是', 'might be', 'could be'\n"
                    f"- Use DEFINITIVE language with citations\n"
                    f"- Example: Instead of '这可能是折旧额', write '根据第X页，这是折旧额'\n"
                    f"- If you don't know the source, search the page data more carefully\n"
                    f"- This is a ZERO TOLERANCE issue - any uncertain language will fail validation\n"
                )

            elif error_type == 'skipped_rows':
                fix_instructions.append(
                    "🚨 CRITICAL FIX REQUIRED - Skipped Table Rows:\n"
                    "- You skipped explaining some table rows\n"
                    "- NEVER use: '类似的计算', '其他行类似', 'similar calculation', 'and so on'\n"
                    "- Explain EVERY SINGLE ROW in the table\n"
                    "- Even if calculations are similar, explain each one explicitly\n"
                    "- This is a ZERO TOLERANCE issue - any row skipping will fail validation\n"
                )

            elif error_type == 'bad_analogy':
                fix_instructions.append(
                    "⚠️  WARNING - Analogy Quality:\n"
                    "- Your analogy may not map correctly to the concept\n"
                    "- Ensure structure mapping is accurate\n"
                    "- Avoid far-fetched analogies that confuse concepts\n"
                    "- Example: Don't compare 'portfolio returns' to 'class grades' - they have different structures\n"
                )

            elif error_type == 'ai_markers':
                fix_instructions.append(
                    "⚠️  WARNING - AI Formatting Markers:\n"
                    "- Remove excessive markdown formatting (asterisks, code blocks, etc.)\n"
                    "- Use clean, professional text\n"
                    "- Avoid unprofessional formatting artifacts\n"
                )

            elif error_type == 'number_not_in_source':
                fix_instructions.append(
                    "⚠️  WARNING - Number Not in Source:\n"
                    "- Some numbers may not be found in source pages\n"
                    "- Verify all numbers come from source pages or are correct calculations\n"
                    "- Cite the source page for each number\n"
                    "- If it's a calculation, show the formula and source numbers\n"
                )

        # Combine all fix instructions
        if fix_instructions:
            header = (
                "\n\n"
                "=" * 80 + "\n"
                "🔧 VALIDATION FAILED - RETRY WITH FIXES\n"
                "=" * 80 + "\n\n"
            )
            footer = (
                "\n"
                "=" * 80 + "\n"
                "⚠️  This is a RETRY. The previous generation failed validation.\n"
                "⚠️  Follow the fix instructions above EXACTLY to pass validation.\n"
                "=" * 80 + "\n\n"
            )
            return header + "\n\n".join(fix_instructions) + footer
        else:
            return ""

    async def retry_page_generation_async(
        self,
        page_number: int,
        validation_result: ValidationResult,
        generator,  # AsyncComprehensiveGenerator or BilingualGeneratorAsync
        page_map: Dict,
        processed_data: Dict,
        context: Dict,
        original_page: Dict
    ) -> Optional[Dict]:
        """
        Retry page generation with enhanced prompt (async version)

        Args:
            page_number: Page number
            validation_result: Validation result with errors
            generator: Generator instance (async)
            page_map: Page map for this page
            processed_data: Processed data
            context: Generation context
            original_page: Original failed page

        Returns:
            Regenerated page dict, or None if retry failed
        """
        # Check if should retry
        if not self.should_retry(page_number, validation_result):
            return None

        # Increment retry count
        current_retries = self.retry_count.get(page_number, 0)
        self.retry_count[page_number] = current_retries + 1

        logger.info(
            f"🔄 Retrying page {page_number} (attempt {self.retry_count[page_number]}/{self.max_retries})"
        )

        # Build fix instructions
        fix_instructions = self.build_fix_instructions(validation_result)

        # Enhance context with fix instructions
        enhanced_context = context.copy()
        enhanced_context['retry_fix_instructions'] = fix_instructions
        enhanced_context['is_retry'] = True
        enhanced_context['retry_attempt'] = self.retry_count[page_number]
        enhanced_context['previous_errors'] = [
            {
                'type': error.issue_type,
                'message': error.message,
                'context': error.context
            }
            for error in validation_result.errors
        ]

        # Regenerate page with enhanced prompt
        try:
            # Check if generator has async method
            if hasattr(generator, '_generate_page_explanation_async'):
                # Async generator
                regenerated_page = await generator._generate_page_explanation_async(
                    page_map=page_map,
                    processed_data=processed_data,
                    context=enhanced_context
                )
            else:
                # Sync generator (fallback)
                regenerated_page = generator._generate_page_explanation(
                    page_map=page_map,
                    processed_data=processed_data,
                    context=enhanced_context
                )

            if regenerated_page:
                logger.info(f"✅ Page {page_number} regenerated successfully")
                return regenerated_page
            else:
                logger.error(f"❌ Page {page_number} regeneration returned None")
                return None

        except Exception as e:
            logger.error(f"❌ Page {page_number} regeneration failed: {str(e)}")
            return None

    def retry_page_generation_sync(
        self,
        page_number: int,
        validation_result: ValidationResult,
        generator,  # ComprehensiveGenerator or BilingualGenerator
        page_map: Dict,
        processed_data: Dict,
        context: Dict,
        original_page: Dict
    ) -> Optional[Dict]:
        """
        Retry page generation with enhanced prompt (sync version)

        Args:
            page_number: Page number
            validation_result: Validation result with errors
            generator: Generator instance (sync)
            page_map: Page map for this page
            processed_data: Processed data
            context: Generation context
            original_page: Original failed page

        Returns:
            Regenerated page dict, or None if retry failed
        """
        # Check if should retry
        if not self.should_retry(page_number, validation_result):
            return None

        # Increment retry count
        current_retries = self.retry_count.get(page_number, 0)
        self.retry_count[page_number] = current_retries + 1

        logger.info(
            f"🔄 Retrying page {page_number} (attempt {self.retry_count[page_number]}/{self.max_retries})"
        )

        # Build fix instructions
        fix_instructions = self.build_fix_instructions(validation_result)

        # Enhance context with fix instructions
        enhanced_context = context.copy()
        enhanced_context['retry_fix_instructions'] = fix_instructions
        enhanced_context['is_retry'] = True
        enhanced_context['retry_attempt'] = self.retry_count[page_number]
        enhanced_context['previous_errors'] = [
            {
                'type': error.issue_type,
                'message': error.message,
                'context': error.context
            }
            for error in validation_result.errors
        ]

        # Regenerate page with enhanced prompt
        try:
            regenerated_page = generator._generate_page_explanation(
                page_map=page_map,
                processed_data=processed_data,
                context=enhanced_context
            )

            if regenerated_page:
                logger.info(f"✅ Page {page_number} regenerated successfully")
                return regenerated_page
            else:
                logger.error(f"❌ Page {page_number} regeneration returned None")
                return None

        except Exception as e:
            logger.error(f"❌ Page {page_number} regeneration failed: {str(e)}")
            return None

    def get_retry_stats(self) -> Dict[str, Any]:
        """
        Get retry statistics

        Returns:
            Dict with retry stats
        """
        total_retries = sum(self.retry_count.values())
        pages_retried = len(self.retry_count)

        return {
            'total_retries': total_retries,
            'pages_retried': pages_retried,
            'retry_count_by_page': dict(self.retry_count),
            'max_retries_per_page': self.max_retries
        }

    def reset(self):
        """Reset retry counter"""
        self.retry_count = {}


if __name__ == "__main__":
    print("RetryHandler module loaded successfully")
    print("Use RetryHandler() to create a retry handler instance")
