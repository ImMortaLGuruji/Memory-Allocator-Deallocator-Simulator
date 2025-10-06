"""
Deterministic tests for the memory allocator simulator.

Run:
    python -m unittest -v
"""

import unittest

from allocator import MemoryAllocator


class TestAllocator(unittest.TestCase):
    def test_simple_alloc_free_coalesce(self):
        A = MemoryAllocator(heap_size=64, strategy="first_fit")
        a = A.malloc(16)
        b = A.malloc(8)
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        self.assertTrue(A.free_block(a))
        self.assertTrue(A.free_block(b))
        self.assertEqual(A.free.snapshot(), [(0, 64)])

    def test_invalid_alloc_sizes(self):
        A = MemoryAllocator(heap_size=32, strategy="first_fit")
        self.assertIsNone(A.malloc(0))
        self.assertIsNone(A.malloc(-1))
        self.assertEqual(A.free.snapshot(), [(0, 32)])

    def test_exhaustion(self):
        A = MemoryAllocator(heap_size=32, strategy="first_fit")
        a = A.malloc(20)
        b = A.malloc(12)
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        self.assertIsNone(A.malloc(1))  # no space left
        self.assertEqual(A.free.snapshot(), [])  # perfect fits consumed all

    def test_split_first_fit(self):
        A = MemoryAllocator(heap_size=50, strategy="first_fit")
        a = A.malloc(10)
        b = A.malloc(5)
        self.assertEqual(a, 0)
        self.assertEqual(b, 10)
        self.assertEqual(A.free.snapshot(), [(15, 35)])

    def test_best_fit_chooses_smallest_hole(self):
        A = MemoryAllocator(heap_size=60, strategy="best_fit")
        a = A.malloc(10)  # free list: (10,50)
        b = A.malloc(30)  # free list: (40,20)
        self.assertTrue(A.free_block(a))  # holes: (0,10) and (40,20)
        d = A.malloc(8)
        self.assertEqual(d, 0)  # best-fit should use the 10-sized hole at 0

    def test_worst_fit_prefers_largest_hole(self):
        A = MemoryAllocator(heap_size=80, strategy="worst_fit")
        a0 = A.malloc(10)  # 0..10
        a1 = A.malloc(20)  # 10..30
        a2 = A.malloc(10)  # 30..40
        a3 = A.malloc(20)  # 40..60
        a4 = A.malloc(20)  # 60..80 (no free left)
        # Create two non-adjacent holes of sizes 20 and 30
        self.assertTrue(A.free_block(a1))  # hole (10,20)
        self.assertTrue(A.free_block(a4))  # hole (60,20)
        self.assertTrue(A.free_block(a0))  # coalesce (0,10) + (10,20) => (0,30)
        # Largest hole is (0,30); worst-fit(8) should pick addr 0
        d = A.malloc(8)
        self.assertEqual(d, 0)

    def test_next_fit_cursor_and_reuse(self):
        A = MemoryAllocator(heap_size=60, strategy="next_fit")
        a = A.malloc(10)
        b = A.malloc(10)
        c = A.malloc(10)
        self.assertTrue(A.free_block(b))  # create hole at addr b
        d = A.malloc(8)
        self.assertEqual(d, b)  # next-fit should reuse the freed hole first

    def test_invalid_free_and_double_free(self):
        A = MemoryAllocator(heap_size=64, strategy="first_fit")
        self.assertFalse(A.free_block(9999))  # never allocated
        a = A.malloc(10)
        self.assertTrue(A.free_block(a))
        self.assertFalse(A.free_block(a))  # double free rejected


if __name__ == "__main__":
    unittest.main()
