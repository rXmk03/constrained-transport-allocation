"""
Unit tests for allocator.assign.

Includes a verifier (`is_valid_allocation`) that checks any returned
allocation independently of the solver, by recomputing distances and
verifying capacity bounds. This lets us assert genuine correctness
rather than just non-None-ness.
"""
import math
import unittest
from heapq import heappush, heappop

from allocator import assign


def is_valid_allocation(allocation, L, roads, students, buses, D, T):
    """Return (ok, reason) describing whether allocation is valid."""
    S = len(students)
    B = len(buses)

    if allocation is None:
        return False, "allocation is None"
    if len(allocation) != S:
        return False, f"length {len(allocation)} != S={S}"

    # Build adjacency list and run Dijkstra from each unique pickup.
    adj = [[] for _ in range(L)]
    for u, v, w in roads:
        adj[u].append((v, w))
        adj[v].append((u, w))

    def dist_from(start):
        d = [math.inf] * L
        d[start] = 0
        heap = [(0, start)]
        while heap:
            cur, u = heappop(heap)
            if cur != d[u]:
                continue
            for v, w in adj[u]:
                if cur + w < d[v]:
                    d[v] = cur + w
                    heappush(heap, (cur + w, v))
        return d

    pickup_dists = {}
    for bus in buses:
        if bus[0] not in pickup_dists:
            pickup_dists[bus[0]] = dist_from(bus[0])

    counts = [0] * B
    assigned = 0
    for i, b in enumerate(allocation):
        if b == -1:
            continue
        if b < 0 or b >= B:
            return False, f"student {i} -> invalid bus {b}"
        student_loc = students[i]
        pickup = buses[b][0]
        if pickup_dists[pickup][student_loc] > D:
            return False, (
                f"student {i} at loc {student_loc} too far from "
                f"bus {b}'s pickup {pickup}"
            )
        counts[b] += 1
        assigned += 1

    if assigned != T:
        return False, f"assigned {assigned} but T={T}"

    for b in range(B):
        mn, mx = buses[b][1], buses[b][2]
        if counts[b] < mn or counts[b] > mx:
            return False, (
                f"bus {b} carries {counts[b]}; bounds [{mn}, {mx}]"
            )

    return True, "ok"


# Reference example from the original problem specification.
SPEC_L = 16
SPEC_ROADS = [
    (0, 1, 3), (0, 2, 5), (0, 3, 10), (1, 4, 1), (2, 5, 2), (5, 6, 3),
    (2, 7, 4), (0, 8, 1), (0, 9, 1), (0, 10, 1), (0, 11, 1), (6, 12, 2),
    (6, 13, 4), (6, 14, 3), (7, 15, 1),
]


class TestSpecExample(unittest.TestCase):

    def test_feasible_large(self):
        students = [4, 10, 8, 12, 12, 13, 13, 13, 13, 13, 13, 13, 13,
                    5, 7, 7, 7, 7, 7, 15, 15, 7, 4, 8, 9]
        buses = [(0, 3, 5), (6, 5, 10), (15, 5, 10), (6, 5, 10)]
        result = assign(SPEC_L, SPEC_ROADS, students, buses, 5, 22)
        self.assertIsNotNone(result)
        ok, reason = is_valid_allocation(
            result, SPEC_L, SPEC_ROADS, students, buses, 5, 22
        )
        self.assertTrue(ok, reason)

    def test_infeasible_small(self):
        students = [5, 8, 3, 7, 7, 15, 15, 8, 15, 7, 6, 15]
        buses = [(0, 3, 5), (15, 5, 6)]
        self.assertIsNone(assign(SPEC_L, SPEC_ROADS, students, buses, 5, 7))


class TestEdgeCases(unittest.TestCase):

    def test_no_students_returns_empty(self):
        self.assertEqual(assign(1, [], [], [(0, 1, 1)], 5, 0), [])

    def test_no_buses(self):
        self.assertIsNone(assign(2, [], [0, 1], [], 5, 1))

    def test_target_zero_is_infeasible(self):
        # Spec requires T positive; explicit guard.
        self.assertIsNone(assign(2, [], [0, 1], [(0, 1, 2)], 5, 0))

    def test_more_buses_than_students(self):
        # 1 student, 2 buses each needing >= 1 -> infeasible
        result = assign(2, [(0, 1, 1)], [0],
                        [(0, 1, 1), (1, 1, 1)], 5, 2)
        self.assertIsNone(result)

    def test_unreachable_students(self):
        # Students at locations 2, 3 cannot reach pickup 0 (no edges)
        L = 4
        roads = [(0, 1, 1)]
        result = assign(L, roads, [2, 3], [(0, 1, 2)], 5, 1)
        self.assertIsNone(result)

    def test_disconnected_graph_partial_reach(self):
        # Two components: {0,1} with a bus at 0, and {2,3} with
        # students at 2 and 3. Students cannot reach the bus.
        L = 4
        roads = [(0, 1, 1), (2, 3, 1)]
        result = assign(L, roads, [2, 3], [(0, 1, 2)], 100, 1)
        self.assertIsNone(result)


class TestCapacityBounds(unittest.TestCase):

    def test_target_equals_total_min(self):
        L = 2
        roads = [(0, 1, 1)]
        students = [0, 0, 0, 1, 1, 1]
        buses = [(0, 2, 4), (1, 1, 3)]
        T = 3  # total_min = 2 + 1
        result = assign(L, roads, students, buses, 5, T)
        ok, reason = is_valid_allocation(
            result, L, roads, students, buses, 5, T
        )
        self.assertTrue(ok, reason)

    def test_target_equals_total_max(self):
        L = 2
        roads = [(0, 1, 1)]
        students = [0, 0, 0, 0, 1, 1, 1]
        buses = [(0, 1, 4), (1, 1, 3)]
        T = 7  # total_max = 4 + 3
        result = assign(L, roads, students, buses, 5, T)
        ok, reason = is_valid_allocation(
            result, L, roads, students, buses, 5, T
        )
        self.assertTrue(ok, reason)

    def test_target_above_max(self):
        result = assign(1, [], [0] * 10, [(0, 1, 5)], 5, 6)
        self.assertIsNone(result)

    def test_target_below_min(self):
        result = assign(1, [], [0] * 10, [(0, 5, 8)], 5, 4)
        self.assertIsNone(result)


class TestMultipleBusesAtPickup(unittest.TestCase):

    def test_two_buses_same_pickup(self):
        L = 1
        students = [0, 0, 0, 0, 0]
        buses = [(0, 1, 3), (0, 1, 3)]
        T = 4
        result = assign(L, [], students, buses, 5, T)
        ok, reason = is_valid_allocation(
            result, L, [], students, buses, 5, T
        )
        self.assertTrue(ok, reason)

    def test_three_buses_same_pickup(self):
        L = 1
        students = [0] * 9
        buses = [(0, 2, 4), (0, 2, 4), (0, 2, 4)]
        T = 9
        result = assign(L, [], students, buses, 5, T)
        ok, reason = is_valid_allocation(
            result, L, [], students, buses, 5, T
        )
        self.assertTrue(ok, reason)


class TestWalkDistance(unittest.TestCase):

    def test_strict_distance_cutoff(self):
        # Student at location 1, pickup at 0, edge weight = 5.
        # With D=5 -> reachable; with D=4 -> unreachable.
        L = 2
        roads = [(0, 1, 5)]
        buses = [(0, 1, 1)]
        students = [1]
        self.assertIsNotNone(assign(L, roads, students, buses, 5, 1))
        self.assertIsNone(assign(L, roads, students, buses, 4, 1))


if __name__ == "__main__":
    unittest.main()
