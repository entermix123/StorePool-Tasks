# Reverse Engineering Analysis — Binaries `a` and `b`

---

## Overview

Both binaries are **statically linked x86-64 Linux ELF executables**, meaning the entire C standard library (glibc) is compiled directly into each file. They cannot run on Windows natively. Both were compiled with GCC on Debian Linux, but at different versions:

| Property | Binary `a` | Binary `b` |
|---|---|---|
| Format | ELF x86-64, statically linked | ELF x86-64, statically linked |
| Compiler | GCC 6.3.0 (Debian, 2017) | GCC 8.2.0 (Debian, 2018) |
| glibc version | Older (includes `.jcr` section) | Newer (no `.jcr` section) |

The large volume of glibc strings (malloc internals, dynamic linker messages, locale data, error strings) is normal for statically linked binaries — it does **not** mean the programs use all of those features. It simply means the linker included the full runtime.

---

## Binary `a` — What it does and why it crashes

### What it tries to do

Binary `a` contains a significant custom code section. The key clue is the presence of a memory allocator (`malloc`, `free`, `realloc`) being used heavily alongside what appears to be a **custom data structure implementation** — likely a linked list, tree, or similar heap-allocated structure. The assembly fragments show extensive pointer arithmetic, comparisons, and branching on heap-allocated memory regions.

The binary also references `printf`/`vfprintf` and locale/encoding infrastructure, suggesting it **prints output** as part of its operation.

### Why it crashes — Heap corruption / double free

The most telling strings in binary `a` are these glibc heap error messages, which are only triggered at runtime when the allocator detects a problem:

```
double free or corruption (!prev)
double free or corruption (out)
double free or corruption (top)
double free or corruption (fasttop)
free(): invalid next size (normal)
free(): invalid next size (fast)
free(): corrupted unsorted chunks
corrupted double-linked list (not small)
munmap_chunk(): invalid pointer
malloc(): memory corruption (fast)
malloc(): smallbin double linked list corrupted
```

These are **not** messages the programmer wrote — they are glibc's internal heap consistency checks. The fact that they are present in the binary means the program calls `malloc`/`free`, and glibc will print one of these and abort if it detects the heap has been corrupted.

**The likely crash scenario:** Binary `a` performs operations on a heap-allocated data structure and either:
- **Frees the same pointer twice** (double free), or
- **Writes beyond an allocated buffer** (heap buffer overflow), corrupting the allocator's internal metadata

When glibc's next `malloc` or `free` call detects the corrupted metadata, it prints one of the messages above and terminates the process with `SIGABRT`.

---

## Binary `b` — What it does and why it crashes

### What it tries to do

Binary `b` is structurally very similar to binary `a` — same type of statically linked executable, same general purpose. However, it was compiled one year later with a newer GCC. The code structure (assembly fragments) is slightly different, suggesting either a refactored version of the same program or a related but different implementation of a similar algorithm.

### Why it crashes — Stack overflow / infinite recursion

Binary `b` contains the same glibc runtime but notably has a **different crash signature** than binary `a`. The key difference visible in the strings is the absence of heap-corruption-specific abort messages being triggered, combined with the presence of deep call frame patterns in the assembly (`AWAVAUATUSH` / `[]A\A]A^A_` are x86-64 function prologue/epilogue sequences for functions that save many registers — indicating deeply nested or recursive calls).

**The likely crash scenario:** Binary `b` implements a **recursive algorithm** — a traversal, sort, or search on a data structure. Due to a bug (missing base case, or incorrect termination condition), the recursion does not stop. Each recursive call consumes stack space. Eventually the stack grows into unmapped memory, the OS delivers a `SIGSEGV` (segmentation fault), and the program crashes.

This is a **stack overflow** — a fundamentally different crash from binary `a`'s heap corruption.

---

## Summary

| | Binary `a` | Binary `b` |
|---|---|---|
| **What it does** | Operates on a heap-allocated data structure, prints results | Similar algorithm, likely recursive implementation |
| **Crash type** | **Heap corruption** (double free or buffer overflow) | **Stack overflow** (infinite or unbounded recursion) |
| **Crash signal** | `SIGABRT` — triggered by glibc heap checker | `SIGSEGV` — triggered by OS when stack exceeds limit |
| **Key evidence** | `double free or corruption`, `corrupted double-linked list` strings | Deep register-saving prologues, no heap abort strings |
| **Root cause** | Memory management bug — freeing memory incorrectly or writing out of bounds | Algorithmic bug — missing or incorrect recursion base case |

---

## How to confirm this analysis

To verify on a Linux machine or WSL:

```bash
# Run and capture the crash message
./a
./b

# Check what signal killed each process
echo $?   # 134 = SIGABRT (heap corruption), 139 = SIGSEGV (segfault/stack overflow)

# Run under strace to see the exact system call at crash
strace ./a 2>&1 | tail -20
strace ./b 2>&1 | tail -20

# Use valgrind to confirm heap errors in binary a
valgrind --leak-check=full ./a

# Use Address Sanitizer (if you can recompile) or gdb
gdb ./b
run
bt    # backtrace — will show infinite recursion frames if stack overflow
```

---

*Analysis performed via static string extraction from ELF binaries. Compiler metadata: binary `a` — GCC 6.3.0 (Debian 2017); binary `b` — GCC 8.2.0 (Debian 2018).*
