from heapq import heappush, heappop
import math

def assign(L, roads, students, buses, D, T):
    """
    Function Description: 

    This function assigns students to buses, where each bus is used 
    according to its min and max capacity. Each student is only willing 
    to travel up to distance D to reach a pickup point, and exactly T 
    students must be assigned in total.

    Approach Description (only if main function):
    1. Build adjacency list for all city locations and roads.
    2. Extract the unique pickup locations and map each bus to its pickup point.
    3. Run Dijkstra's algorithm from each unique pickup to find the shortest 
       distance to every location.
    4. Record which pickups are reachable for each student (within distance D).
    5. Merge buses by pickup: for each pickup p, compute LP[p] = sum of min 
       capacities of buses at p, and UP[p] = sum of max capacities.
    6. Keep the bus_id list under each pickup for the final split.
    7. Build a circulation-with-lower-bounds flow network:
         S(src), all students, all pickups, T(sink), plus super-source SS 
         and super-sink TT.
           Edges:
               S -> student_i             (cap = 1)
               student_i -> pickup_p      (cap = 1) if i can reach p
               pickup_p -> T              (lower = LP[p], upper = UP[p])
               T -> S                     (lower = T, upper = T) forces 
                                          exactly T students
         Convert lower bounds to a standard max flow feasibility check 
         using nodes and edges from SS/TT. Run BFS-augmenting max flow 
         from SS to TT. If all demand is satisfied, a feasible 
         circulation exists.

    8. Read which student_i and pickup_p edge carries flow = 1; this gives 
       the chosen T students and how many went to each pickup. For each 
       pickup, split its assigned students among its actual buses, 
       satisfying each bus's minimum first, then filling up to its maximum.
    9. Return the allocation list of length S (-1 for any student not 
       travelling, or None if not feasible).


    # Note: The flow construction follows the standard "circulation with 
    # lower bounds" approach described in cp-algorithms 
    # (https://cp-algorithms.com/graph/flow_with_demands.html) and 
    # general university lecture notes on feasible circulations.

    Input:
    - L: number of locations
    - roads: list of (u, v, w)
        - u: starting location of the road
        - v: ending location of the road
        - w: length of the road
    - students: a list of numbers denoting the location of each student
    - buses: list of (e, f, g)
        - e: pickup location of the bus
        - f: minimum capacity of the bus
        - g: maximum capacity of the bus
    - D: maximum distance a student is willing to travel to a pickup
    - T: exact number of students that must be assigned

    Output:
    - A list of length S where:
        - allocation[i] is the bus_id assigned to student i (0-indexed)
        - allocation[i] = -1 if student i is not travelling
        - returns None if no valid allocation exists


    Constants used in complexity analysis:
    - P: number of distinct pickup points. By problem constraint P <= 18, 
      so P is treated as a constant in all bounds below.

    Time Complexity: O(S*T + L + R log L)

    Time Complexity Analysis:

    Distance computation:
    - Build adjacency list: O(L + R)
    - Run Dijkstra once per unique pickup: O((L + R) log L) per call
    - Since P <= 18 is a constant, total: P * O((L + R) log L) 
      = O(L + R log L)

    Reachability:
    - For each of P pickups, check distance to each of S students: O(P*S)
    - With P constant: O(S)

    Flow construction:
    - Source to student: S edges -> O(S)
    - Student to pickup: at most P*S edges -> O(S) since P constant
    - Pickup to sink: P edges -> O(1)
    - Total: O(S)

    Feasibility circulation check (max flow on the augmented network):
    - Total positive demand from the super-source SS is bounded by 
      T + sum(LP[p]) <= 2T (since sum(LP[p]) = total_min <= T was 
      already checked feasible). Therefore at most O(T) units of flow 
      need to be pushed.
    - Each BFS augmentation increases flow by at least 1 along a 
      unit-capacity path, so at most O(T) augmentations occur.
    - Each BFS scans the network in O(V + E) = O(S) since both nodes 
      and edges are O(S).
    - Total: O(S * T)

    Overall: O(S*T + L + R log L)

    Aux Space Complexity: O(S + L + R)

    Aux Space Complexity Analysis:
    - Road graph (adjacency list): O(L + R)
    - Dijkstra distance array of length L, reused per pickup: O(L)
    - Reachability matrix P x S with P constant: O(S)
    - Flow network: O(S) nodes and O(S) edges (with reverse edges), 
      so adjacency lists + residual capacities are O(S)
    - Allocation and scratch arrays: O(S)
    """

    # checking if there are students
    S = len(students)
    B = len(buses)
    R = len(roads)

    INF = math.inf
    

    if S == 0:
        return []
    if B == 0:
        return None
    if B > S:
        return None      # not enough students to give every bus its minimum
    if B > T:
        return None      # T students can't fill B buses when each needs >= 1
    if T <= 0:
        return None
              # spec says T is positive but defensive coding

    total_min = 0
    total_max = 0
    for i in range (B):
        total_min += buses[i][1]
        total_max += buses[i][2]
    # Checking feasibility
    if T < total_min or T > total_max:
        return None
    
     # Road Map
    adj = [[] for _ in range(L)]
    for u, v, w in roads:
        adj[u].append((v, w))  # road from u to v
        adj[v].append((u, w))  # add reverse direction if roads are bidirectional


    # Find unique pickups and student reachability
    unique_pickup = []
    bus_pickup_index = [0] *B
    for i in range (B):
        loc = buses[i][0]
        idx = -1
        for j in range(len(unique_pickup)):
            if unique_pickup[j] == loc:
                idx = j
                break

        if idx == -1:
            idx = len(unique_pickup)
            unique_pickup.append(loc)
        bus_pickup_index[i] = idx

    P = len(unique_pickup)

    buses_at_pickup =[[] for _ in range(P)]
    for b in range(B):
        p = bus_pickup_index[b]
        buses_at_pickup[p].append(b)
            
    LP= [0] *P
    UP= [0] *P
    for p in range(P):
        smn = 0
        smx = 0
        b_list = buses_at_pickup[p]

        for k in range(len(b_list)):
            b = b_list[k]
            smn += buses[b][1]
            smx += buses[b][2]

        LP[p] = smn
        UP[p] = smx 
    
    
    reach = [[0]*S for _ in range(P)]

    # Run Dijkstra for distance finding
    def dijkstra(start_loc, dist):
        dist[start_loc] = 0 
        heap = [(0, start_loc)]  # stores distance and location
        while heap:
            d, u =heappop(heap)
            if d != dist[u]:
                continue
            if d > D:
                continue
            for (v, w) in adj[u]:
                nd = d + w
                if nd < dist[v] and nd <= D:
                    dist[v] = nd
                    heappush(heap, (nd, v))
    
    dist = [INF]*L
    for p in range(P):
        for i in range(L):
            dist[i] = INF
        dijkstra(unique_pickup[p], dist)

        for i in range(S):
            if dist[students[i]] <= D:
                reach[p][i] = 1
    

    # Flow Networking
    S_node = 0
    first_student = 1
    first_pickup = first_student + S
    T_node = first_pickup + P
    SS = T_node + 1
    TT = SS + 1
    N = TT + 1

    graph = [[] for _ in range(N)]

    def add_edge(u,v,c):
        graph[u].append([v,c,len(graph[v])])
        graph[v].append([u, 0, len(graph[u]) -1])

    dmd = [0] *N  # demand

    for i in range(S):
        add_edge(S_node, first_student +i, 1)

    stu_pick_edges_u = []
    stu_pick_edges_k =[]

    for i in range(S):
        u =first_student +i
        for p in range(P):
            if reach[p][i] == 1:
                idx_before = len(graph[u])
                add_edge(u, first_pickup + p, 1)
                stu_pick_edges_u.append(u)
                stu_pick_edges_k.append(idx_before)

    for p in range(P):
        u_node = first_pickup + p
        lwb = LP[p]
        upb = UP[p]
        add_edge(u_node, T_node, upb - lwb)
        dmd[u_node] -= lwb
        dmd[T_node] += lwb
        

    dmd[T_node] -= T
    dmd[S_node] += T

    total_pos = 0
    for v in range(N):
        if dmd[v] > 0:
            add_edge(SS, v, dmd[v])
            total_pos += dmd[v]
        elif dmd[v] < 0:
            add_edge(v, TT, -dmd[v])


    def bfs_level(s, t, parent_u, parent_e):
        for i in range(N):
            parent_u[i] = -1
            parent_e[i] = -1
        q = [s]
        head = 0
        parent_u[s] = s
        while head < len(q):
            u = q[head]
            head += 1
            if u == t:
                return True
            gu = graph[u]
            for ei in range(len(gu)):
                v, cap, _ = gu[ei]
                if cap > 0 and parent_u[v] == -1:
                    parent_u[v] = u
                    parent_e[v] = ei
                    q.append(v)
        return parent_u[t] != -1

    def maxflow(s, t):
        flow = 0
        parent_u = [-1]*N
        parent_e = [-1]*N
        while bfs_level(s, t, parent_u, parent_e):
            bott = math.inf
            v = t
            while v != s:
                u = parent_u[v]
                ei = parent_e[v]
                if graph[u][ei][1] < bott:
                    bott = graph[u][ei][1]
                v = u
            v = t
            while v != s:
                u = parent_u[v]
                ei = parent_e[v]
                to, cap, rev = graph[u][ei]
                graph[u][ei][1] -= bott
                graph[v][rev][1] += bott
                v = u
            flow += bott
        return flow
        
    sent = maxflow(SS, TT)
    if sent != total_pos:
        return None 
        
    chosen_students_per_pickup = [[] for _ in range(P)]
    chosen_count_total = 0

    for t_idx in range(len(stu_pick_edges_u)):
        u = stu_pick_edges_u[t_idx]
        ei = stu_pick_edges_k[t_idx]
        to, cap, rev = graph[u][ei]
        if cap == 0:
            si = u - first_student
            p = to - first_pickup
            if 0 <= si < S and 0 <= p < P:
                chosen_students_per_pickup[p].append(si)
                chosen_count_total += 1

    if chosen_count_total != T:
        return None

    allocation = [-1]*S

    for p in range(P):
        s_allocated = chosen_students_per_pickup[p]
        blist = buses_at_pickup[p]
        for j in range(len(blist)):
            b = blist[j]
        idx = 0

        for j in range(len(blist)):
            b = blist[j]
            m = buses[b][1]
            for k in range(m):
                if idx >= len(s_allocated):
                    return None
                allocation[s_allocated[idx]] = b
                idx += 1

        for j in range(len(blist)):
            b = blist[j]
            extra = buses[b][2] - buses[b][1]
            while extra > 0 and idx < len(s_allocated):
                allocation[s_allocated[idx]] = b
                idx += 1
                extra -= 1

        if idx != len(s_allocated):
            return None
        
    return allocation