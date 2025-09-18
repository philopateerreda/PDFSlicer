#!/usr/bin/env python3
"""Simple test script to verify TOC.json loading"""

import sys
from pathlib import Path
import json

# Test the TOC.json file loading
script_path = Path(__file__).resolve()
script_dir = script_path.parent
json_path = script_dir / "TOC.json"

print(f"Script file: {script_path}")
print(f"Script directory: {script_dir}")
print(f"TOC.json path: {json_path}")
print(f"TOC.json exists: {json_path.exists()}")

if json_path.exists():
    print(f"TOC.json size: {json_path.stat().st_size} bytes")
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            toc_data = json.load(f)
        
        print(f"TOC contains {len(toc_data)} chapters:")
        for i, chapter in enumerate(toc_data, 1):
            print(f"  {i}. {chapter['title']} (pages {chapter['start_page']}-{chapter['end_page']})")
            
    except Exception as e:
        print(f"Error reading TOC.json: {e}")
else:
    print("Files in directory:")
    for f in script_dir.iterdir():
        print(f"  {f.name}")