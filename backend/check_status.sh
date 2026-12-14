#!/bin/bash
# Quick status checker for comprehensive learning generation

DOC_ID="comp-f6fb9d9a-4736-4bcf-830a-8a3227268e0a"

echo "==================================="
echo "Comprehensive Learning Status Check"
echo "==================================="
echo "Document ID: $DOC_ID"
echo ""

# Check database
echo "Database Status:"
sqlite3 data/university_agent.db "SELECT 'Status: ' || status || '\nTotal Pages: ' || COALESCE(total_pages, 'processing...') || '\nCoverage: ' || COALESCE(coverage_percentage, '...') || '%\nGeneration Time: ' || COALESCE(generation_time, '...') || ' seconds\nError: ' || COALESCE(error_message, 'None') FROM comprehensive_learning_docs WHERE doc_id = '$DOC_ID';"

echo ""
echo "-----------------------------------"
echo "Output Files:"
ls -lh data/comprehensive_learning/comp-f6fb9d9a* 2>/dev/null || echo "No files generated yet..."

echo ""
echo "-----------------------------------"
echo "To check again, run: bash check_status.sh"
echo "==================================="
