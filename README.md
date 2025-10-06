# Memory Allocator / Deallocator Simulator (Python)

An educational simulation of `malloc`/`free` using a doubly linked free list. Great for learning allocation strategies, coalescing, and fragmentation behavior — without touching real memory.

## Features

- Free list kept sorted by address for simple, fast coalescing
- Allocation strategies: First-Fit, Best-Fit, Worst-Fit, Next-Fit
- Splitting on allocation; in-order insertion on free; coalescing neighbors
- Deterministic built-in demo for easy comparison across strategies

## Quick start

```bash
python allocator.py
```

The demo:

1. Builds a heap of size 4096 (customizable)
2. Runs a deterministic sequence (seeded RNG) of 50 allocations and 30 frees, interleaved
3. Prints a readable log and final allocator state for each strategy

## Usage in code

```python
from allocator import MemoryAllocator

A = MemoryAllocator(heap_size=1024, strategy="first_fit")
addr = A.malloc(64)      # returns start address or None
A.free_block(addr)       # returns True if freed, False otherwise
```

Supported strategies: `first_fit`, `best_fit`, `worst_fit`, `next_fit`.

## Design overview

- Simulated heap: numeric range `[0, HEAP_SIZE)`; we track `(start, size)` only
- Allocated blocks: Python dict `allocated[start] = size`
- Free list: doubly linked list, sorted by `start`
- Split on allocation: consume from the front of a free block; leave leftover
- Freeing: insert in order, then coalesce with adjacent neighbors if contiguous

### Strategy notes

- First-Fit: scan from head, pick first block with `size >= request`
- Best-Fit: scan all, pick smallest block with `size >= request`
- Worst-Fit: scan all, pick largest block with `size >= request`
- Next-Fit: continue scanning from the previous find position (wrap once)

## Tests

Run unit tests:

```bash
python -m unittest -v
```

## Files

- `allocator.py` — implementation and CLI demo
- `test_allocator.py` — unit tests covering basics of allocation, freeing, and strategies
