/*
 * Key design decisions in the code:
 * 
 * Data structure — 2-bit saturating counter array
 *  * One 2-bit slot for every possible uint32_t value → exactly 1 GB, fixed regardless of input
 *  * States: 00 = unseen, 01 = seen once, 10 = seen 2+ times (saturates, never wraps)
 *  * Solves both subtasks in a single pass — no second data structure needed
 * 
 * I/O — 32 MB read buffer
 *  * fread in 8M-integer chunks keeps the disk pipeline full and avoids per-element syscall cost
 * 
 * Final scan optimisation
 * 
 * Bytes that are 0x00 (all four entries unseen) are skipped immediately — very fast for sparse inputs
 * Each byte unpacks 4 entries with simple bit shifts, no branching per entry
 * 
 * 
 * count.cpp
 *
 * Task 1a: Count unique uint32_t values in a 4GB binary file.
 * Task 1b: Count values that appear EXACTLY once.
 *
 * Approach:
 *   - 2-bit array covering all 2^32 possible uint32_t values.
 *   - Total memory: 2 * 2^32 bits = 1 GB (fixed, input-independent).
 *   - Single O(n) pass over the file using buffered I/O.
 *   - Each value maps to a 2-bit "saturating counter":
 *       00 = never seen
 *       01 = seen exactly once
 *       10 = seen 2+ times  (saturates, never wraps)
 *
 * Build:
 *   g++ -O2 -std=c++17 -o count count.cpp
 *
 * Usage:
 *   ./count <input_file>
 */

#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>

// ---------------------------------------------------------------------------
// 2-bit array: 2^32 entries × 2 bits = 2^33 bits = 1 073 741 824 bytes (1 GB)
// ---------------------------------------------------------------------------
static constexpr uint64_t NUM_VALUES  = 1ULL << 32;          // 4 294 967 296
static constexpr uint64_t ARRAY_BYTES = NUM_VALUES / 4;      // 2 bits each → 1 073 741 824

// We store the array as a flat byte array.
// For value v:
//   byte index : v / 4
//   bit offset : (v % 4) * 2          (bits 1:0 for entry 0, bits 3:2 for entry 1, …)

static uint8_t g_bits[ARRAY_BYTES];    // BSS — zero-initialised by the OS, no stack/heap cost

// ---------------------------------------------------------------------------
// Inline helpers
// ---------------------------------------------------------------------------

// Read the 2-bit state for value v  (returns 0, 1, or 2)
static inline uint8_t get_state(uint32_t v)
{
    return (g_bits[v >> 2] >> ((v & 3u) << 1)) & 0x3u;
}

// Write a 2-bit state (only values 0–3 are valid; we only ever write 1 or 2)
static inline void set_state(uint32_t v, uint8_t s)
{
    uint8_t shift = (v & 3u) << 1;
    g_bits[v >> 2] = static_cast<uint8_t>(
        (g_bits[v >> 2] & ~(0x3u << shift)) | ((s & 0x3u) << shift)
    );
}

// Saturating increment: 0→1, 1→2, 2 stays 2
static inline void increment(uint32_t v)
{
    uint8_t s = get_state(v);
    if (s < 2) set_state(v, s + 1);
}

// ---------------------------------------------------------------------------
// I/O buffer
// ---------------------------------------------------------------------------
static constexpr size_t IO_BUFFER_INTS = 1 << 23;   // 8 M uint32_t = 32 MB per read
static uint32_t g_buf[IO_BUFFER_INTS];

// ---------------------------------------------------------------------------
// main
// ---------------------------------------------------------------------------
int main(int argc, char* argv[])
{
    if (argc != 2) {
        std::cerr << "Usage: " << argv[0] << " <binary_file>\n";
        return 1;
    }

    // --- open file ---
    FILE* fp = std::fopen(argv[1], "rb");
    if (!fp) {
        std::perror("fopen");
        return 1;
    }

    // --- single pass: fill 2-bit array ---
    size_t n;
    while ((n = std::fread(g_buf, sizeof(uint32_t), IO_BUFFER_INTS, fp)) > 0) {
        for (size_t i = 0; i < n; ++i) {
            increment(g_buf[i]);
        }
    }
    std::fclose(fp);

    // --- scan 2-bit array: count unique (state ≥ 1) and singletons (state == 1) ---
    uint64_t unique_count    = 0;
    uint64_t singleton_count = 0;

    // Process 4 entries per byte to stay cache-friendly
    for (uint64_t byte_idx = 0; byte_idx < ARRAY_BYTES; ++byte_idx) {
        uint8_t b = g_bits[byte_idx];
        if (b == 0) continue;   // fast-path: all four entries are 0 → skip

        // entry 0: bits 1:0
        uint8_t s0 = b & 0x03u;
        // entry 1: bits 3:2
        uint8_t s1 = (b >> 2) & 0x03u;
        // entry 2: bits 5:4
        uint8_t s2 = (b >> 4) & 0x03u;
        // entry 3: bits 7:6
        uint8_t s3 = (b >> 6) & 0x03u;

        unique_count    += (s0 >= 1) + (s1 >= 1) + (s2 >= 1) + (s3 >= 1);
        singleton_count += (s0 == 1) + (s1 == 1) + (s2 == 1) + (s3 == 1);
    }

    std::cout << "Unique numbers      : " << unique_count    << "\n";
    std::cout << "Seen only once      : " << singleton_count << "\n";

    return 0;
}
