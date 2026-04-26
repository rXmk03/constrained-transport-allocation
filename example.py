"""
Example usage of allocator.assign.

Scenario: 25 students need to be transported from various locations
across a small city to an off-site event. Four buses are parked at
three pickup locations, each with a [min, max] capacity. We want to
transport exactly 22 students, with no one walking further than 5
units to a bus.
"""
from allocator import assign


def main():
    # 16 locations forming a small city map.
    L = 16
    roads = [
        (0, 1, 3), (0, 2, 5), (0, 3, 10),
        (1, 4, 1), (2, 5, 2), (5, 6, 3),
        (2, 7, 4), (0, 8, 1), (0, 9, 1),
        (0, 10, 1), (0, 11, 1), (6, 12, 2),
        (6, 13, 4), (6, 14, 3), (7, 15, 1),
    ]

    # 25 student locations.
    students = [
        4, 10, 8, 12, 12, 13, 13, 13, 13, 13, 13, 13, 13,
        5, 7, 7, 7, 7, 7, 15, 15, 7, 4, 8, 9,
    ]

    # 4 buses: (pickup_location, min_capacity, max_capacity).
    buses = [
        (0, 3, 5),    # bus 0 at loc 0
        (6, 5, 10),   # bus 1 at loc 6
        (15, 5, 10),  # bus 2 at loc 15
        (6, 5, 10),   # bus 3 also at loc 6
    ]

    D = 5    # max walking distance
    T = 22   # exact number of students to assign

    allocation = assign(L, roads, students, buses, D, T)

    if allocation is None:
        print("No feasible allocation exists.")
        return

    assigned = sum(1 for x in allocation if x != -1)
    print(f"Assigned {assigned} of {len(students)} students.\n")

    rosters = [[] for _ in buses]
    not_traveling = []
    for student_idx, bus_idx in enumerate(allocation):
        if bus_idx == -1:
            not_traveling.append(student_idx)
        else:
            rosters[bus_idx].append(student_idx)

    for b_idx, (pickup, mn, mx) in enumerate(buses):
        roster = rosters[b_idx]
        print(
            f"Bus {b_idx} @ loc {pickup} "
            f"[capacity {mn}-{mx}]: "
            f"{len(roster)} students -> {roster}"
        )

    if not_traveling:
        print(f"\nNot traveling: {not_traveling}")


if __name__ == "__main__":
    main()
