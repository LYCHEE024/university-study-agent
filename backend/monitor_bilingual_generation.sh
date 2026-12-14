#!/bin/bash
# Monitor bilingual generation progress

echo "🌏 BILINGUAL GENERATION PROGRESS MONITOR"
echo "=========================================="
echo ""

while true; do
    clear
    echo "🌏 BILINGUAL GENERATION PROGRESS MONITOR"
    echo "=========================================="
    echo ""
    echo "Process Status:"
    ps aux | grep "generate_bilingual_version" | grep -v grep | awk '{print "  PID: "$2"  CPU: "$3"%  MEM: "$4"%  TIME: "$10}'
    echo ""
    echo "Recent Activity (last 15 lines):"
    tail -15 bilingual_generation.log 2>/dev/null | grep -E "Processing|Generating|Tranche|completed|Page|✅|🌏" | tail -10
    echo ""
    echo "Generated Files:"
    ls -lh data/comprehensive_learning/bilingual-* 2>/dev/null | tail -5
    echo ""
    echo "=========================================="
    echo "Press Ctrl+C to stop monitoring"
    echo "With async processing, 65 pages should complete in ~6-8 minutes (10× faster!)"
    sleep 10
done
