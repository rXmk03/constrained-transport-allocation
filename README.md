# Constrained Transport Allocation

A Python implementation of capacitated transport assignment with
walking-distance constraints, solved via feasibility circulation on
a flow network with lower bounds.

The original problem framing is a study trip — students need to be
allocated to a fixed set of buses, where each bus has minimum and
maximum capacities, and each student has a maximum walking distance
to a pickup point. The same algorithm applies to school bus routing,
event shuttle planning, corporate commuter transport, and emergency
evacuation logistics.

## The problem

Given:

- a road network with `L` locations and `R` weighted bidirectional roads,
- a list of `S` **students**, each at some location,
- a list of `B` **buses**, each parked at a designated pickup point with
  a `[min, max]` capacity,
- a maximum walking distance `D`,
- an exact target student count `T`,

find an assignment of exactly `T` students to buses such that:

- every student walks at most `D` to their assigned bus's pickup,
- every bus is used and operates within its capacity bounds,
- each student is assigned to at most one bus.

The function returns `None` when no feasible assignment exists.

## Why it is not trivial

Without the **minimum-capacity** constraint, this would reduce to
bipartite matching. Two things make it harder:

1. Minimum capacities introduce *lower bounds* on edge flow, which
   ordinary max-flow cannot express directly.
2. The "exactly `T` students" requirement makes this a *feasibility*
   problem, not an optimisation one.

The classical fix is to convert lower bounds into **node demands**, add
a super-source and super-sink, and check whether max-flow saturates
all positive demand. If it does, a feasible circulation exists, and
the flow values on the original edges encode the assignment.

## Algorithm

1. Build adjacency list of the road network.
2. Deduplicate bus pickup points (the problem caps these at 18).
3. Run Dijkstra from each pickup, building a student-to-pickup
   reachability matrix using the walking-distance bound for early
   termination.
4. Aggregate per-pickup capacity bounds (`LP[p]` = sum of mins,
   `UP[p]` = sum of maxes over all buses at pickup `p`).
5. Construct the flow network:

   ```
   source -> student_i        (cap 1)
   student_i -> pickup_p      (cap 1, if reachable)
   pickup_p -> sink           (lower = LP[p], upper = UP[p])
   sink -> source             (lower = upper = T, forces exactly T)
   ```

6. Convert lower bounds to node demands, hook in super-source and
   super-sink, run BFS-augmenting max-flow. The original network
   has a feasible circulation iff the super-source saturates.
7. Read flow on the `student_i -> pickup_p` edges, then split each
   pickup's chosen group across its individual buses, satisfying
   minimums first and topping up to maximums.

## Complexity

Variables: `S` = students, `L` = locations, `R` = roads, `T` = target,
`B` = buses, `P` = distinct pickup points (`P <= 18` by problem
constraint, treated as constant).

| Phase                       | Cost                |
| --------------------------- | ------------------- |
| Adjacency list              | `O(L + R)`          |
| Pickup deduplication        | `O(B)`              |
| Dijkstra x P                | `O(L + R log L)`    |
| Reachability matrix         | `O(S)`              |
| Flow network construction   | `O(S)`              |
| Max-flow (BFS augmentation) | `O(S * T)`          |
| Allocation reconstruction   | `O(S)`              |

**Total time:** `O(S * T + L + R log L)`
**Aux space:** `O(S + L + R)`

The max-flow bound comes from the super-source's positive demand
being at most `T + sum(LP[p]) <= 2T`, so at most `O(T)` augmenting
paths are needed, each costing `O(S)`.

## Usage

```python
from allocator import assign

# Locations and roads in a small city
L = 16
roads = [(0, 1, 3), (0, 2, 5), (1, 4, 1), ...]

# Each student's location
students = [4, 10, 8, 12, 13, ...]

# Each bus: (pickup_location, min_capacity, max_capacity)
buses = [(0, 3, 5), (6, 5, 10), (15, 5, 10), (6, 5, 10)]

D = 5    # maximum walking distance
T = 22   # exact number of students to assign

allocation = assign(L, roads, students, buses, D, T)
```

`assign` returns either:

- a list of length `S` where entry `i` is the bus index assigned to
  student `i`, or `-1` if not assigned, or
- `None` if no feasible allocation exists.

Run the worked example:

```bash
python example.py
```

## Tests

```bash
python -m unittest test_allocator.py -v
```

The test suite uses an independent verifier that recomputes shortest
paths and checks every allocation against the original constraints,
so it asserts genuine correctness rather than just non-`None` results.

## Implementation notes

- No `dict` or `set` is used internally; all lookups are
  array-indexed to keep worst-case complexity deterministic.
- Dijkstra prunes any frontier vertex whose tentative distance
  already exceeds `D`, since further exploration cannot reach any
  in-range student.
- The flow graph stores each edge as `[to, residual_cap, rev_idx]`,
  with the reverse edge sitting at `graph[to][rev_idx]`.
- After max-flow finishes, an original `student -> pickup` edge has
  carried flow iff its residual capacity is `0`. This is how we
  recover the assignment.

## References

- *Flows with demands*, CP-Algorithms.
  <https://cp-algorithms.com/graph/flow_with_demands.html>
- Cormen, Leiserson, Rivest, Stein. *Introduction to Algorithms*
  (3rd ed.), Chapter 26 (Maximum Flow).

## License

MIT.
