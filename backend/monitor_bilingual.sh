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
    ps aux | grep "generate_bilingual" | grep -v grep | awk '{print "  PID: "$2"  CPU: "$3"%  MEM: "$4"%  TIME: "$10}'
    echo ""
    echo "Recent Activity:"
    tail -50 nohup.out 2>/dev/null | grep -E "Processing page|Generating|completed|Page.*:" | tail -10
    echo ""
    echo "Generated Files:"
    ls -lh data/comprehensive_learning/bilingual-* 2>/dev/null | tail -5
    echo ""
    echo "=========================================="
    echo "Press Ctrl+C to stop monitoring"
    echo "Generation typically takes 10-15 minutes for 65 pages"
    sleep 10
done
