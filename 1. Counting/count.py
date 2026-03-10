"""
Key design points
    * Bit-packing is essential — the naive version (1 byte per value) allocates 4 GB × 2 = 8 GB and immediately OOMs. 
    Packing 8 values per byte brings this down to exactly 512 MB × 2 = 1 GB.
    * _get_bits / _set_bits_to use array indexing (indices >> 3) and bitwise shifts (indices & 7) 
    — these are NumPy ufuncs that operate on the whole chunk at once with no Python loop.
    * np.bitwise_and.at / np.bitwise_or.at handle the case where the same value appears multiple times within a single chunk correctly
    — regular indexed assignment (plane[idx] |= mask) would only apply the last write for duplicate indices.

count.py  —  1a unique count  +  1b singleton count

Memory layout: two bit-packed uint8 arrays (lo-plane + hi-plane)
  Each = 2^32 bits / 8 = 512 MB  →  1 GB total, fixed regardless of input.

State per value v:
  lo=0 hi=0  →  never seen
  lo=1 hi=0  →  seen exactly once
  lo=0 hi=1  →  seen 2+ times (saturated)

Saturating increment (fully vectorised, no Python loop over values):
  new_hi = lo | hi
  new_lo = lo ^ new_hi

Usage:  python count.py <binary_file>
"""

import sys
import numpy as np

PACK_BYTES = 1 << 29      # 512 MB per plane
CHUNK_INTS = 1 << 22      # 16 MB per file read


def _get_bits(plane, indices):
    return (plane[indices >> 3] >> (indices & 7).astype(np.uint8)) & np.uint8(1)


def _set_bits_to(plane, indices, values):
    bytes_idx = indices >> 3
    bit_mask  = (np.uint8(1) << (indices & 7).astype(np.uint8)).astype(np.uint8)
    np.bitwise_and.at(plane, bytes_idx, ~bit_mask)
    np.bitwise_or.at(plane, bytes_idx, bit_mask * values.astype(np.uint8))


def count(filepath):
    lo = np.zeros(PACK_BYTES, dtype=np.uint8)
    hi = np.zeros(PACK_BYTES, dtype=np.uint8)

    with open(filepath, "rb") as f:
        while True:
            raw = f.read(CHUNK_INTS * 4)
            if not raw:
                break
            chunk  = np.frombuffer(raw, dtype=np.uint32)
            lo_v   = _get_bits(lo, chunk)
            hi_v   = _get_bits(hi, chunk)
            new_hi = lo_v | hi_v
            new_lo = lo_v ^ new_hi
            _set_bits_to(lo, chunk, new_lo)
            _set_bits_to(hi, chunk, new_hi)

    print(f"Unique numbers : {int(np.unpackbits(lo | hi).sum())}")
    print(f"Seen only once : {int(np.unpackbits(lo & ~hi).sum())}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: python {sys.argv[0]} <binary_file>")
        sys.exit(1)
    count(sys.argv[1])
    
    
"""
Why this is still slower than C++ — the np.bitwise_X.at unbuffered scatter operations are the bottleneck. 
C++ can do the same bit manipulation with a direct array write in ~1 ns; NumPy's scatter path has overhead per unique index. 
For a 4 GB file expect ~3–5× slower than C++, but still far better than any pure-Python approach.
"""