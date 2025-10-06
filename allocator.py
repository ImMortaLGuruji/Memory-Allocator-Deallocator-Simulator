"""
allocator.py — Educational simulation of malloc/free using a doubly linked free list.

Highlights:
- Strategies: First-Fit, Best-Fit, Worst-Fit, and Next-Fit
- Splitting on allocation
- In-order insertion on free + coalescing with adjacent free blocks
- Deterministic demo sequence (seeded RNG)

Quick start:
    python allocator.py
"""

from __future__ import annotations
from dataclasses import dataclass
import random
from typing import Optional, Dict, List, Tuple


@dataclass
class Node:
    """A node in the doubly linked free list describing a free memory block."""

    start: int
    size: int
    prev: Optional["Node"] = None
    next: Optional["Node"] = None


class FreeList:
    """
    Doubly linked list of free blocks, kept **sorted by start address**.
    This makes coalescing after a free simple and efficient (just check neighbors).
    """

    def __init__(self):
        self.head: Optional[Node] = None

    def __iter__(self):
        cur = self.head
        while cur:
            yield cur
            cur = cur.next

    def insert_sorted(self, node: Node) -> None:
        """Insert a free block into the list by ascending start address.

        This maintains the invariant required for O(1) neighbor checks when
        coalescing during frees (only prev/next can be adjacent).
        """
        if self.head is None:
            self.head = node
            node.prev = node.next = None
            return
        cur = self.head
        prev = None
        while cur and cur.start < node.start:
            prev = cur
            cur = cur.next
        node.prev = prev
        node.next = cur
        if prev:
            prev.next = node
        else:
            self.head = node
        if cur:
            cur.prev = node

    def remove(self, node: Node) -> None:
        """Remove a node from the list in O(1)."""
        if node.prev:
            node.prev.next = node.next
        else:
            self.head = node.next
        if node.next:
            node.next.prev = node.prev
        node.prev = node.next = None

    def find_first_fit(self, size: int) -> Optional[Node]:
        """Return the first node with size >= requested size."""
        cur = self.head
        while cur:
            if cur.size >= size:
                return cur
            cur = cur.next
        return None

    def find_best_fit(self, size: int) -> Optional[Node]:
        """Return the smallest node with size >= requested size."""
        best = None
        cur = self.head
        while cur:
            if cur.size >= size and (best is None or cur.size < best.size):
                best = cur
            cur = cur.next
        return best

    def find_worst_fit(self, size: int) -> Optional[Node]:
        """Return the largest node with size >= requested size."""
        worst = None
        cur = self.head
        while cur:
            if cur.size >= size and (worst is None or cur.size > worst.size):
                worst = cur
            cur = cur.next
        return worst

    def contains(self, node: Optional[Node]) -> bool:
        """Return True if the given node object is currently in this list."""
        if node is None:
            return False
        cur = self.head
        while cur:
            if cur is node:
                return True
            cur = cur.next
        return False

    def find_next_fit(self, size: int, start_from: Optional[Node]) -> Optional[Node]:
        """Next-Fit search.

        Start from `start_from` if it is still in the list, otherwise start
        from head, and wrap around at most once. Returns the first block large
        enough, or None if no block can satisfy the request.
        """
        if self.head is None:
            return None
        start = start_from if self.contains(start_from) else self.head
        cur = start
        first_loop = True
        while first_loop or cur is not start:
            first_loop = False
            if cur.size >= size:
                return cur
            cur = cur.next if cur.next is not None else self.head
        return None

    def coalesce_around(self, node: Node) -> Node:
        """Merge `node` with adjacent free blocks if directly contiguous.

        Returns the final (possibly expanded) node, which will continue to be
        in-place in the list. Because the list is sorted by address, adjacency
        can only occur with `prev` or `next`.
        """
        # Merge with previous if adjacent
        if node.prev and (node.prev.start + node.prev.size == node.start):
            prev = node.prev  # keep reference before remove() clears links
            prev.size += node.size
            self.remove(node)
            node = prev

        # Merge with next if adjacent
        if node.next and (node.start + node.size == node.next.start):
            nxt = node.next
            node.size += nxt.size
            self.remove(nxt)

        return node

    def snapshot(self) -> List[Tuple[int, int]]:
        """Return a Python list of (start, size) for easy printing/testing."""
        out = []
        cur = self.head
        while cur:
            out.append((cur.start, cur.size))
            cur = cur.next
        return out


class MemoryAllocator:
    """
    A simple heap allocator simulation.

    - `heap_size`: total simulated memory.
    - `strategy`: one of "first_fit", "best_fit", "worst_fit", "next_fit".
    """

    def __init__(self, heap_size: int = 4096, strategy: str = "first_fit"):
        # All four strategies supported.
        assert strategy in (
            "first_fit",
            "best_fit",
            "worst_fit",
            "next_fit",
        ), "strategy must be one of: first_fit, best_fit, worst_fit, next_fit"
        self.heap_size = heap_size
        self.strategy = strategy
        self.free = FreeList()
        # Initially, all memory is free as one big block.
        self.free.insert_sorted(Node(0, heap_size))
        # Map from allocated start address to size
        self.allocated: Dict[int, int] = {}
        # For next-fit: keep a cursor in the free list to continue searches
        self._next_cursor: Optional[Node] = self.free.head

    def _choose_block(self, size: int) -> Optional[Node]:
        if self.strategy == "first_fit":
            return self.free.find_first_fit(size)
        if self.strategy == "best_fit":
            return self.free.find_best_fit(size)
        if self.strategy == "worst_fit":
            return self.free.find_worst_fit(size)
        return self.free.find_next_fit(size, self._next_cursor)

    def malloc(self, size: int) -> Optional[int]:
        """Allocate a block of `size` units.

        Returns the start address if successful, otherwise `None` if there is
        no sufficiently large free block or the request is invalid.
        """
        if size <= 0:
            return None
        node = self._choose_block(size)
        if node is None:
            return None
        start = node.start
        if node.size == size:
            # Perfect fit: remove the entire node from free list
            # For next-fit, remember the next node before removal to position the cursor
            next_after = node.next
            self.free.remove(node)
            if self.strategy == "next_fit":
                # Advance cursor to the successor (or head if none)
                self._next_cursor = (
                    next_after if next_after is not None else self.free.head
                )
        else:
            # Split: allocate from the beginning
            node.start += size
            node.size -= size
            if self.strategy == "next_fit":
                # Keep cursor at this node (now the leftover)
                self._next_cursor = node
        self.allocated[start] = size
        return start

    def free_block(self, addr: int) -> bool:
        """Free a previously-allocated block at `addr`.

        Returns True if the address was valid and the block was freed; False
        for invalid addresses or double frees.
        """
        size = self.allocated.pop(addr, None)
        if size is None:
            return False
        # Insert back into free list keeping address order
        n = Node(addr, size)
        self.free.insert_sorted(n)
        n = self.free.coalesce_around(n)
        # For next-fit, reset the cursor to the newly freed/coalesced node so that
        # the next search starts near recent activity (common next-fit variant).
        if self.strategy == "next_fit":
            self._next_cursor = n
        return True

    def dump_state(self) -> None:
        """Print the current free list and allocated blocks (for learning/debugging)."""
        print(f"\n=== Allocator State ({self.strategy}) ===")
        print("Allocated blocks:")
        for a in sorted(self.allocated):
            print(f"  [addr={a}, size={self.allocated[a]}]")
        print("Free list:")
        for s, z in self.free.snapshot():
            print(f"  [start={s}, size={z}]")


def demo(
    seed: int = 42, heap_size: int = 4096, num_allocs: int = 50, num_frees: int = 30
) -> None:
    """
    Run an interleaved sequence of allocations and frees.
    We keep a bag of currently allocated addresses to randomly free from.
    """
    random.seed(seed)

    def run_one(strategy: str) -> None:
        print("\n" + "=" * 60)
        print(f"DEMO — Strategy: {strategy}")
        print("=" * 60)
        alloc = MemoryAllocator(heap_size=heap_size, strategy=strategy)

        live_addrs: List[int] = []
        ops = 0
        # Interleave: do 2 allocations then 1 free (when possible), repeat.
        while ops < (num_allocs + num_frees):
            # Try two allocations if we still need to reach num_allocs
            for _ in range(2):
                if len(live_addrs) < num_allocs:
                    req = random.randint(8, 128)  # random size (units)
                    addr = alloc.malloc(req)
                    if addr is not None:
                        live_addrs.append(addr)
                        print(f"[ALLOC] addr={addr:4d} size={req:3d}")
                    else:
                        print(f"[ALLOC FAIL] size={req:3d}")
                    ops += 1
            # Then a free, if we still need to reach num_frees
            if len(live_addrs) > 0 and ops < (num_allocs + num_frees):
                victim_idx = random.randrange(len(live_addrs))
                victim = live_addrs.pop(victim_idx)
                ok = alloc.free_block(victim)
                print(f"[FREE ] addr={victim:4d}  -> {'OK' if ok else 'FAIL'}")
                ops += 1

        alloc.dump_state()

    run_one("first_fit")
    run_one("best_fit")
    run_one("worst_fit")
    run_one("next_fit")


if __name__ == "__main__":
    demo()
