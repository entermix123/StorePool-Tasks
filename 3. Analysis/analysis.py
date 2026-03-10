
# 1. Find the JSON structure
# with open(r"D:\repos\StorePool Tasks\bigf.json\bigf.json", "r", encoding="utf-8") as f:
#     print(f.read(5000))

"""
analysis.py

Counts how many distinct disk models exist in bigf.json
and how many times each model appears.

Uses ijson for streaming - reads the 21 GB file in small chunks,
never loads the whole file into memory.

Install dependency:
    pip install ijson
"""

import os
import ijson
from collections import Counter

# Always find the file relative to this script's location
base = os.path.dirname(os.path.abspath(__file__))
filepath = os.path.join(base, "..", "bigf.json", "bigf.json")

print(f"Reading: {filepath}")
print("This may take a few minutes for a 21 GB file...\n")

model_counts = Counter()

with open(filepath, "rb") as f:  # open as binary - ijson handles encoding
    # item = each object {} in the top-level array []
    for i, record in enumerate(ijson.items(f, "item")):
        model_counts[record["model"]] += 1

        # Progress indicator every 1 million records
        if (i + 1) % 1_000_000 == 0:
            print(f"  Processed {i + 1:,} records...")

# --- Results ---
print(f"\n{'='*40}")
print(f"Total unique models: {len(model_counts)}")
print(f"{'='*40}")
print(f"\n{'Model':<20} {'Count':>12}")
print(f"{'-'*20} {'-'*12}")

for model, count in sorted(model_counts.items(), key=lambda x: -x[1]):
    print(f"{model:<20} {count:>12,}")


"""
Results:

  Processed 400,000,000 records...

========================================
Total unique models: 13
========================================

Model                       Count
-------------------- ------------
SSDLP2                 33,345,174
DRV1                   33,338,513
HGST8T                 33,337,967
HGST3T                 33,337,292
DSD07461               33,333,959
RDV2                   33,332,954
HGST2048T              33,332,531
SCSI3HD                33,329,611
broken                 33,328,584
SSDF1                  33,328,579
SSDDC1                 33,327,742
123456789              33,327,094
MODEL                           1
"""