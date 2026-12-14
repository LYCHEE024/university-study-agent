#!/bin/bash
while true; do
    if grep -q "✅ BILINGUAL COMPREHENSIVE LEARNING GENERATED SUCCESSFULLY" bilingual_generation_FIXED.log 2>/dev/null; then
        echo ""
        echo "=========================================="
        echo "✅ GENERATION COMPLETE!"
        echo "=========================================="
        tail -40 bilingual_generation_FIXED.log | grep -A 30 "✅ BILINGUAL"
        break
    fi
    if ! ps aux | grep -v grep | grep -q "generate_bilingual_version.py"; then
        echo "⚠️ Process stopped"
        break
    fi
    sleep 30
done
