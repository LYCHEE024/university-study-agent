"""
Tranche Orchestrator Service - Orchestrates tranche-based comprehensive learning generation

This service:
- Splits large PPTs into 30-page tranches
- Generates comprehensive learning for each tranche sequentially
- Tracks progress for each tranche
- Stitches all tranches into a single unified document
- Ensures 100% content coverage
"""

from typing import Dict, List, Optional
from datetime import datetime
import logging
import json
from pathlib import Path
import asyncio

from app.services.comprehensive_generator import ComprehensiveGenerator
from app.services.comprehensive_generator_async import AsyncComprehensiveGenerator
from app.services.content_mapper import ContentMapper
from app.services.semantic_relationship_detector import SemanticRelationshipDetector
from app.services.quality_reporter import QualityReporter
from app.validators.input_validator import validate_input
from app.validators import ValidationError

logger = logging.getLogger(__name__)


class TrancheOrchestrator:
    """Orchestrates tranche-based comprehensive learning generation with semantic understanding"""

    def __init__(
        self,
        comprehensive_generator: ComprehensiveGenerator,
        content_mapper: ContentMapper,
        tranche_size: int = 30,
        async_generator: Optional[AsyncComprehensiveGenerator] = None,
        max_concurrent: int = 10,
        semantic_detector: Optional[SemanticRelationshipDetector] = None
    ):
        """
        Initialize tranche orchestrator

        Args:
            comprehensive_generator: Generator for comprehensive learning (sync fallback)
            content_mapper: Content mapper service
            tranche_size: Number of pages per tranche (default: 30)
            async_generator: Optional async generator for parallel processing
            max_concurrent: Maximum pages to process in parallel (default: 10)
            semantic_detector: Optional detector for semantic page relationships
        """
        self.comprehensive_generator = comprehensive_generator
        self.async_generator = async_generator
        self.content_mapper = content_mapper
        self.tranche_size = tranche_size
        self.max_concurrent = max_concurrent
        self.semantic_detector = semantic_detector or SemanticRelationshipDetector()
        self.semantic_relationships = None  # Will store full relationship graph
        self.quality_reporter = QualityReporter(quality_threshold=0.95)  # Initialize quality reporter

        if async_generator:
            logger.info(f"TrancheOrchestrator initialized with ASYNC mode + SEMANTIC UNDERSTANDING: tranche_size={tranche_size}, max_concurrent={max_concurrent}")
        else:
            logger.info(f"TrancheOrchestrator initialized with SYNC mode + SEMANTIC UNDERSTANDING: tranche_size={tranche_size}")

    def split_into_tranches(
        self,
        content_map: Dict,
        processed_data: Dict
    ) -> List[Dict]:
        """
        Split content map into tranches using SEMANTIC BOUNDARIES

        Instead of rigid 30-page splits, this:
        1. Analyzes document for semantic relationships
        2. Finds pages that reference each other (numbers, figures, cross-refs)
        3. Splits at natural boundaries where pages are less connected
        4. Keeps related pages together for better context

        Args:
            content_map: Full content map from ContentMapper
            processed_data: Full processed data from PPTProcessor/PDFProcessor

        Returns:
            List of tranche dicts with semantic relationship data
        """
        total_pages = content_map['document_info']['total_pages']
        logger.info(f"🧠 Analyzing {total_pages} pages for semantic relationships...")

        # STEP 1: Build semantic relationship graph
        self.semantic_relationships = self.semantic_detector.analyze_document(processed_data)

        logger.info("📊 Semantic Analysis Results:")
        logger.info(f"  - {len(self.semantic_relationships['shared_numbers'])} shared number groups")
        logger.info(f"  - {len(self.semantic_relationships['shared_figures'])} shared figure references")
        logger.info(f"  - {len(self.semantic_relationships['cross_references'])} cross-references between pages")
        logger.info(f"  - {len(self.semantic_relationships['topic_clusters'])} semantic topic clusters")

        # STEP 2: Build cluster-aware tranche boundaries
        logger.info(f"\n🎯 Building CLUSTER-AWARE tranches (target size: ~{self.tranche_size} pages)...")
        logger.info(f"  Strategy: Keep semantic clusters together, never split them")

        # Build tranches respecting cluster boundaries
        tranche_boundaries = self._build_cluster_aware_boundaries(
            total_pages,
            self.semantic_relationships['topic_clusters']
        )

        tranches = []
        for tranche_idx, (start_page, end_page) in enumerate(tranche_boundaries):
            current_page = start_page
            actual_end = end_page

            # Create tranche
            tranche_pages = list(range(current_page, actual_end + 1))

            # Create tranche content map (subset)
            tranche_content_map = self._extract_content_map_subset(
                content_map, current_page, actual_end
            )

            # Create tranche processed data (subset)
            tranche_processed_data = self._extract_processed_data_subset(
                processed_data, current_page, actual_end
            )

            # STEP 3: Find topic clusters in this tranche
            tranche_clusters = [
                cluster for cluster in self.semantic_relationships['topic_clusters']
                if any(p in tranche_pages for p in cluster)
            ]

            # STEP 4: Convert topic_clusters to case_study_groups format
            # Format: [(start_page, end_page, title), ...]
            case_study_groups = []
            for cluster in tranche_clusters:
                if len(cluster) >= 2:  # Only multi-page clusters
                    start = min(cluster)
                    end = max(cluster)
                    # Get title from first page in cluster
                    first_page = next((p for p in content_map['pages'] if p['page_number'] == start), None)
                    title = first_page['title'] if first_page else f"Topic Cluster {start}-{end}"
                    case_study_groups.append((start, end, title))

            tranche = {
                'tranche_index': len(tranches),
                'start_page': current_page,
                'end_page': actual_end,
                'total_pages': actual_end - current_page + 1,
                'content_map': tranche_content_map,
                'processed_data': tranche_processed_data,
                'full_processed_data': processed_data,  # FULL document for cross-tranche context
                'semantic_relationships': self.semantic_relationships,  # Full graph for context
                'topic_clusters': tranche_clusters,  # Clusters in this tranche
                'case_study_groups': case_study_groups  # Converted format for generator
            }

            tranches.append(tranche)
            logger.info(
                f"✅ Tranche {len(tranches)}: Pages {current_page}-{actual_end} "
                f"({tranche['total_pages']} pages, {len(tranche_clusters)} topic clusters, "
                f"{len(case_study_groups)} case study groups)"
            )

            # Log case study groups for debugging
            if case_study_groups:
                for start, end, title in case_study_groups:
                    logger.info(f"   📚 Case Study: Pages {start}-{end} - {title}")

        logger.info(f"🎉 Created {len(tranches)} CLUSTER-AWARE tranches for {total_pages} pages")
        return tranches

    def _build_cluster_aware_boundaries(
        self,
        total_pages: int,
        topic_clusters: List[List[int]]
    ) -> List[tuple]:
        """
        Build tranche boundaries that RESPECT semantic clusters

        Strategy:
        1. Identify all clusters and their boundaries
        2. Build tranches that never split clusters
        3. Try to keep tranches near target size, but prioritize cluster integrity

        Args:
            total_pages: Total pages in document
            topic_clusters: List of clusters, each cluster is list of page numbers

        Returns:
            List of (start_page, end_page) tuples for each tranche
        """
        if not topic_clusters:
            # No clusters detected, use simple fixed-size tranches
            logger.info("  No clusters detected, using fixed-size tranches")
            boundaries = []
            current = 1
            while current <= total_pages:
                end = min(current + self.tranche_size - 1, total_pages)
                boundaries.append((current, end))
                current = end + 1
            return boundaries

        # Sort clusters by start page
        sorted_clusters = sorted(topic_clusters, key=lambda c: min(c))

        logger.info(f"  Found {len(sorted_clusters)} clusters to respect:")
        for cluster in sorted_clusters:
            start, end = min(cluster), max(cluster)
            logger.info(f"    - Cluster: Pages {start}-{end} ({end-start+1} pages)")

        boundaries = []
        current_page = 1

        for cluster in sorted_clusters:
            cluster_start = min(cluster)
            cluster_end = max(cluster)
            cluster_size = cluster_end - cluster_start + 1

            # Skip clusters already fully covered by a previous tranche
            if cluster_end < current_page:
                continue

            # Pages before this cluster
            pages_before = cluster_start - current_page

            if pages_before > 0:
                # Decide: include these pages in current tranche or create separate tranche
                if pages_before >= self.tranche_size * 0.5:
                    # Enough pages to make a separate tranche
                    boundaries.append((current_page, cluster_start - 1))
                    logger.info(f"  📦 Tranche: Pages {current_page}-{cluster_start-1} ({pages_before} pages) - before cluster")
                    current_page = cluster_start
                # else: will include with cluster

            # The cluster itself
            if cluster_size > self.tranche_size * 1.5:
                # Large cluster gets its own tranche(s)
                boundaries.append((cluster_start, cluster_end))
                logger.info(f"  📦 Tranche: Pages {cluster_start}-{cluster_end} ({cluster_size} pages) - LARGE CLUSTER")
                current_page = cluster_end + 1
            else:
                # Try to include cluster with surrounding pages
                # Look ahead to see if we can include more pages
                potential_end = min(cluster_end + (self.tranche_size - cluster_size), total_pages)

                # Check if potential_end would split next cluster
                next_cluster_start = None
                for next_cluster in sorted_clusters:
                    if min(next_cluster) > cluster_end:
                        next_cluster_start = min(next_cluster)
                        break

                if next_cluster_start and potential_end >= next_cluster_start:
                    # Would split next cluster, stop before it
                    actual_end = next_cluster_start - 1
                else:
                    actual_end = potential_end

                boundaries.append((current_page, actual_end))
                logger.info(f"  📦 Tranche: Pages {current_page}-{actual_end} ({actual_end-current_page+1} pages) - includes cluster {cluster_start}-{cluster_end}")
                current_page = actual_end + 1

        # Handle remaining pages after last cluster
        if current_page <= total_pages:
            boundaries.append((current_page, total_pages))
            logger.info(f"  📦 Tranche: Pages {current_page}-{total_pages} ({total_pages-current_page+1} pages) - after clusters")

        return boundaries

    def _find_best_split_point(
        self,
        ideal_end: int,
        total_pages: int,
        search_window: int = 5
    ) -> int:
        """
        Find the best page to end the tranche near ideal_end

        Looks for a page with minimal forward references to next pages

        Args:
            ideal_end: Target end page
            total_pages: Total pages in document
            search_window: How many pages before/after ideal to search

        Returns:
            Best page number to end tranche at
        """
        if ideal_end >= total_pages:
            return total_pages

        # Search in window around ideal_end
        start_search = max(ideal_end - search_window, 1)
        end_search = min(ideal_end + search_window, total_pages)

        best_page = ideal_end
        best_score = float('inf')  # Lower score = better split point

        for candidate in range(start_search, end_search + 1):
            # Check if this is a good split point
            is_good = self.semantic_detector.should_split_tranche_here(
                candidate,
                self.semantic_relationships,
                next_n_pages=10
            )

            if is_good:
                # Calculate how close to ideal
                distance_from_ideal = abs(candidate - ideal_end)
                score = distance_from_ideal

                if score < best_score:
                    best_score = score
                    best_page = candidate

        if best_page != ideal_end:
            logger.info(f"   📍 Adjusted boundary from page {ideal_end} → {best_page} (better semantic split)")

        return best_page

    def generate_tranched_document(
        self,
        content_map: Dict,
        processed_data: Dict,
        subject: str,
        week_number: int,
        student_level: str,
        language: str,
        progress_callback: Optional[callable] = None
    ) -> Dict:
        """
        Generate comprehensive learning document using tranches

        Args:
            content_map: Full content map
            processed_data: Full processed data
            subject: Subject name
            week_number: Week number
            student_level: Student level
            language: Language code
            progress_callback: Optional callback(tranche_idx, total_tranches, status)

        Returns:
            Complete unified document with all tranches stitched together

        Raises:
            ValidationError: If input validation fails
        """
        logger.info(f"Starting tranched generation for {subject} Week {week_number}")

        # PRE-GENERATION VALIDATION: Catch bad inputs before wasting LLM calls
        logger.info("🔍 Validating input data...")
        validation_result = validate_input(processed_data, content_map)

        if not validation_result.passed:
            logger.error(f"❌ Input validation failed:\n{validation_result}")
            raise ValidationError(
                f"Input validation failed with {len(validation_result.errors)} errors",
                validation_result=validation_result
            )

        if validation_result.has_warnings:
            logger.warning(f"⚠️  Input validation warnings:\n{validation_result}")

        logger.info("✅ Input validation passed")

        # Split into tranches
        tranches = self.split_into_tranches(content_map, processed_data)

        # Generate each tranche sequentially
        tranche_results = []
        previous_pages_context = []  # Track last 3 pages for context continuity

        for tranche in tranches:
            tranche_idx = tranche['tranche_index']
            total_tranches = len(tranches)

            logger.info(
                f"Generating Tranche {tranche_idx + 1}/{total_tranches}: "
                f"Pages {tranche['start_page']}-{tranche['end_page']}"
            )

            # Call progress callback
            if progress_callback:
                progress_callback(tranche_idx, total_tranches, "generating")

            # Generate tranche (only generate pages and prerequisites for first tranche)
            tranche_result = self._generate_single_tranche(
                tranche=tranche,
                subject=subject,
                week_number=week_number,
                student_level=student_level,
                language=language,
                previous_pages_context=previous_pages_context,
                is_first_tranche=(tranche_idx == 0)
            )

            tranche_results.append(tranche_result)

            # Update context with last 3 pages from this tranche
            if tranche_result['pages']:
                previous_pages_context = tranche_result['pages'][-3:]

            # Call progress callback
            if progress_callback:
                progress_callback(tranche_idx, total_tranches, "completed")

            logger.info(
                f"Completed Tranche {tranche_idx + 1}/{total_tranches}: "
                f"{len(tranche_result['pages'])} pages generated"
            )

        # Stitch all tranches into unified document
        logger.info("Stitching all tranches into unified document...")
        unified_document = self._stitch_tranches(
            tranche_results=tranche_results,
            content_map=content_map,
            subject=subject,
            week_number=week_number,
            student_level=student_level,
            language=language
        )

        logger.info(
            f"Tranched generation complete: {len(unified_document['pages'])} pages total"
        )

        # Generate quality report
        logger.info("Generating quality report...")
        quality_report = self._generate_quality_report(
            unified_document=unified_document,
            subject=subject,
            week_number=week_number,
            student_level=student_level,
            language=language
        )

        # Add quality report to unified document
        unified_document['quality_report'] = quality_report

        logger.info(
            f"Quality report generated: {quality_report['overall_status']} "
            f"(score: {quality_report['overall_score']:.3f})"
        )

        return unified_document

    def _generate_single_tranche(
        self,
        tranche: Dict,
        subject: str,
        week_number: int,
        student_level: str,
        language: str,
        previous_pages_context: List[Dict],
        is_first_tranche: bool
    ) -> Dict:
        """
        Generate comprehensive learning for a single tranche

        Args:
            tranche: Tranche dict with content_map and processed_data
            subject: Subject name
            week_number: Week number
            student_level: Student level
            language: Language code
            previous_pages_context: Last 3 pages from previous tranche
            is_first_tranche: Whether this is the first tranche

        Returns:
            Tranche result dict with pages and metadata
        """
        tranche_content_map = tranche['content_map']
        tranche_processed_data = tranche['processed_data']
        full_processed_data = tranche['full_processed_data']  # Full document for cross-tranche context

        # Build context for this tranche
        context = {
            'subject': subject,
            'week_number': week_number,
            'student_level': student_level,
            'language': language,
            'previous_pages': previous_pages_context,
            'case_study_groups': tranche.get('case_study_groups', [])  # Pass case study metadata
        }

        # Choose async or sync processing
        if self.async_generator:
            # ASYNC PARALLEL PROCESSING - Process ALL pages in tranche in batches
            logger.info(
                f"Using ASYNC batch processing for Tranche {tranche['tranche_index'] + 1}: "
                f"{len(tranche_content_map['pages'])} pages in batches of {self.max_concurrent}"
            )
            pages = self._generate_tranche_pages_async(
                tranche_content_map, full_processed_data, context  # Use FULL data for cross-tranche context
            )
        else:
            # SYNC SEQUENTIAL PROCESSING - Original implementation
            logger.info(
                f"Using SYNC sequential processing for Tranche {tranche['tranche_index'] + 1}"
            )
            pages = self._generate_tranche_pages_sync(
                tranche_content_map, full_processed_data, context, previous_pages_context  # Use FULL data
            )

        # Generate prerequisites only for first tranche
        prerequisites = None
        if is_first_tranche:
            logger.info("Generating prerequisites for first tranche...")
            if self.async_generator:
                prerequisites = asyncio.run(
                    self.async_generator._generate_prerequisites_async(
                        tranche_content_map, subject
                    )
                )
            else:
                prerequisites = self.comprehensive_generator._generate_prerequisites(
                    tranche_content_map, subject
                )

        return {
            'tranche_index': tranche['tranche_index'],
            'start_page': tranche['start_page'],
            'end_page': tranche['end_page'],
            'total_pages': tranche['total_pages'],
            'pages_generated': len(pages),
            'pages': pages,
            'prerequisites': prerequisites
        }

    def _generate_tranche_pages_async(
        self,
        tranche_content_map: Dict,
        full_processed_data: Dict,
        context: Dict
    ) -> List[Dict]:
        """
        Generate pages using ASYNC batch processing (FAST!)

        Args:
            tranche_content_map: Content map for this tranche
            full_processed_data: FULL document processed data (for cross-tranche context)
            context: Generation context

        Returns:
            List of generated page dicts
        """
        all_page_maps = tranche_content_map['pages']
        total_pages = len(all_page_maps)

        logger.info(f"Processing {total_pages} pages in parallel batches of {self.max_concurrent}")

        # Process pages in batches
        all_pages = []
        for batch_start in range(0, total_pages, self.max_concurrent):
            batch_end = min(batch_start + self.max_concurrent, total_pages)
            batch_page_maps = all_page_maps[batch_start:batch_end]

            logger.info(
                f"Batch {batch_start // self.max_concurrent + 1}: "
                f"Processing pages {batch_start + 1}-{batch_end} in parallel"
            )

            # Run async batch processing with FULL document data for cross-tranche context
            batch_results = asyncio.run(
                self.async_generator.generate_pages_batch_async(
                    page_maps=batch_page_maps,
                    processed_data=full_processed_data,  # Full document for dynamic context windows
                    context=context
                )
            )

            all_pages.extend(batch_results)

            logger.info(
                f"Batch {batch_start // self.max_concurrent + 1} complete: "
                f"{len(batch_results)} pages generated"
            )

        return all_pages

    def _generate_tranche_pages_sync(
        self,
        tranche_content_map: Dict,
        full_processed_data: Dict,
        context: Dict,
        previous_pages_context: List[Dict]
    ) -> List[Dict]:
        """
        Generate pages using SYNC sequential processing (original implementation)

        Args:
            tranche_content_map: Content map for this tranche
            full_processed_data: FULL document processed data (for cross-tranche context)
            context: Generation context
            previous_pages_context: Previous pages for context

        Returns:
            List of generated page dicts
        """
        pages = []

        for i, page_map in enumerate(tranche_content_map['pages']):
            logger.info(f"Processing page {page_map['page_number']}")

            # Build context (use previous_pages_context if at start of tranche)
            if i == 0 and previous_pages_context:
                context_pages = previous_pages_context
            else:
                context_pages = pages[-3:] if pages else []

            current_context = context.copy()
            current_context['previous_pages'] = context_pages

            page_explanation = self.comprehensive_generator._generate_page_explanation(
                page_map=page_map,
                processed_data=full_processed_data,  # Full document for cross-tranche context
                context=current_context
            )

            # Only add page if it has academic content
            if page_explanation is not None:
                pages.append(page_explanation)

        return pages

    def _stitch_tranches(
        self,
        tranche_results: List[Dict],
        content_map: Dict,
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict:
        """
        Stitch all tranche results into a unified document

        Args:
            tranche_results: List of tranche result dicts
            content_map: Full original content map
            subject: Subject name
            week_number: Week number
            student_level: Student level
            language: Language code

        Returns:
            Unified comprehensive learning document
        """
        logger.info("Stitching tranches into unified document...")

        # Combine all pages from all tranches
        all_pages = []
        for tranche_result in tranche_results:
            all_pages.extend(tranche_result['pages'])

        logger.info(f"Total pages after stitching: {len(all_pages)}")

        # Use prerequisites from first tranche
        prerequisites = tranche_results[0]['prerequisites']

        # Generate comprehensive summary across all tranches
        logger.info("Generating comprehensive summary for unified document...")
        if self.async_generator:
            summary = asyncio.run(
                self.async_generator._generate_comprehensive_summary_async(
                    content_map, all_pages, subject
                )
            )
        else:
            summary = self.comprehensive_generator._generate_comprehensive_summary(
                content_map, all_pages, subject
            )

        # Generate exam checklist across all tranches
        logger.info("Generating exam checklist for unified document...")
        if self.async_generator:
            exam_checklist = self.async_generator._generate_exam_checklist(
                content_map, all_pages
            )
        else:
            exam_checklist = self.comprehensive_generator._generate_exam_checklist(
                content_map, all_pages
            )

        # Build unified document
        unified_document = {
            'metadata': {
                'subject': subject,
                'week_number': week_number,
                'student_level': student_level,
                'language': language,
                'generated_at': datetime.now().isoformat(),
                'generation_type': 'comprehensive_tranched_async' if self.async_generator else 'comprehensive_tranched',
                'total_tranches': len(tranche_results),
                'tranche_size': self.tranche_size,
                'max_concurrent': self.max_concurrent if self.async_generator else 1,
                'tranche_breakdown': [
                    {
                        'tranche_index': tr['tranche_index'],
                        'start_page': tr['start_page'],
                        'end_page': tr['end_page'],
                        'pages_generated': tr['pages_generated']
                    }
                    for tr in tranche_results
                ]
            },
            'prerequisites': prerequisites,
            'pages': all_pages,
            'summary': summary,
            'exam_checklist': exam_checklist
        }

        logger.info("Unified document created successfully")

        return unified_document

    def _extract_content_map_subset(
        self,
        content_map: Dict,
        start_page: int,
        end_page: int
    ) -> Dict:
        """
        Extract a subset of content_map for a page range

        Args:
            content_map: Full content map
            start_page: Start page number (inclusive)
            end_page: End page number (inclusive)

        Returns:
            Subset content map with only pages in range
        """
        subset_pages = [
            page for page in content_map['pages']
            if start_page <= page['page_number'] <= end_page
        ]

        subset_content_map = {
            'document_info': {
                'total_pages': len(subset_pages),
                'has_formulas': any(
                    any(block.get('type') == 'formula' for block in page['blocks'])
                    for page in subset_pages
                ),
                'has_images': any(
                    any(block.get('type') == 'image' for block in page['blocks'])
                    for page in subset_pages
                )
            },
            'pages': subset_pages
        }

        return subset_content_map

    def _extract_processed_data_subset(
        self,
        processed_data: Dict,
        start_page: int,
        end_page: int
    ) -> Dict:
        """
        Extract a subset of processed_data for a page range

        Args:
            processed_data: Full processed data
            start_page: Start page number (inclusive)
            end_page: End page number (inclusive)

        Returns:
            Subset processed data with only pages in range
        """
        subset_pages = [
            page for page in processed_data['pages']
            if start_page <= page['page_number'] <= end_page
        ]

        # Note: process_ppt_comprehensive() returns {'pages': [...], 'summary': {...}}
        # NOT 'metadata', so we just return pages without copying metadata
        subset_processed_data = {
            'pages': subset_pages
        }

        return subset_processed_data


    def _generate_quality_report(
        self,
        unified_document: Dict,
        subject: str,
        week_number: int,
        student_level: str,
        language: str
    ) -> Dict:
        """
        Generate quality report for unified document

        Args:
            unified_document: Complete unified document with all pages
            subject: Subject name
            week_number: Week number
            student_level: Student level
            language: Language code

        Returns:
            Quality report dict
        """
        pages = unified_document.get('pages', [])

        # Collect validation results from pages
        # Note: In the current implementation, validation metadata is stored in each page
        # We need to reconstruct ValidationResult objects for the reporter
        from app.validators import ValidationResult, ValidationIssue, ValidationSeverity

        validation_results = []
        for page in pages:
            validation_meta = page.get('validation', {})

            # Create a ValidationResult for this page
            result = ValidationResult(
                passed=validation_meta.get('quality_passed', True) and validation_meta.get('accuracy_passed', True),
                validator_name="PageValidator"
            )

            # Add placeholder errors/warnings based on counts
            # (In a real implementation, we'd store the actual ValidationResult objects)
            error_count = validation_meta.get('errors_count', 0)
            warning_count = validation_meta.get('warnings_count', 0)

            for i in range(error_count):
                result.errors.append(ValidationIssue(
                    issue_type='validation_error',
                    severity=ValidationSeverity.ERROR,
                    message=f'Validation error on page {page.get("page_number")}',
                    location={'page': page.get('page_number')}
                ))

            for i in range(warning_count):
                result.warnings.append(ValidationIssue(
                    issue_type='validation_warning',
                    severity=ValidationSeverity.WARNING,
                    message=f'Validation warning on page {page.get("page_number")}',
                    location={'page': page.get('page_number')}
                ))

            validation_results.append(result)

        # Build metadata
        metadata = {
            'subject': subject,
            'week_number': week_number,
            'student_level': student_level,
            'language': language,
            'total_pages': len(pages),
            'generation_type': unified_document.get('metadata', {}).get('generation_type', 'unknown')
        }

        # Generate report
        quality_report = self.quality_reporter.generate_report(
            pages=pages,
            validation_results=validation_results,
            metadata=metadata
        )

        return quality_report


if __name__ == "__main__":
    print("TrancheOrchestrator module loaded successfully")
    print("This module orchestrates tranche-based comprehensive learning generation")
