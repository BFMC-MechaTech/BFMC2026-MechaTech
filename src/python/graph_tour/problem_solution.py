import xml.etree.ElementTree as ET
import math
import heapq
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import time


def parse_graphml(filepath):
    tree = ET.parse(filepath)
    root = tree.getroot()
    ns = {"g": "http://graphml.graphdrawing.org/xmlns"}

    nodes = {}
    weighted_ids = set()

    for node in root.findall(".//g:graph/g:node", ns):
        node_id = node.get("id")
        x = y = None
        has_weight = False
        for data in node.findall("g:data", ns):
            key = data.get("key")
            if key == "d0":
                x = float(data.text)
            elif key == "d1":
                y = float(data.text)
            elif key == "weight":
                has_weight = True
        if x is not None and y is not None:
            nodes[node_id] = (x, y)
            if has_weight:
                weighted_ids.add(node_id)

    edges = []
    for edge in root.findall(".//g:graph/g:edge", ns):
        src = edge.get("source")
        tgt = edge.get("target")
        edges.append((src, tgt))

    return nodes, weighted_ids, edges


def build_raw_adjacency(nodes, edges):
    out_adj = {nid: [] for nid in nodes}
    in_deg = {nid: 0 for nid in nodes}
    out_deg = {nid: 0 for nid in nodes}
    for src, tgt in edges:
        if src in nodes and tgt in nodes:
            dx = nodes[src][0] - nodes[tgt][0]
            dy = nodes[src][1] - nodes[tgt][1]
            dist = math.sqrt(dx * dx + dy * dy)
            out_adj[src].append((tgt, dist))
            in_deg[tgt] += 1
            out_deg[src] += 1
    return out_adj, in_deg, out_deg


def simplify_graph(nodes, edges, weighted_ids, protected_ids):
    """
    Contract chains of pass-through nodes (in_deg==1, out_deg==1, not protected)
    into single edges. Each simplified edge stores the intermediate node chain
    so the full path can be reconstructed later.
    """
    out_adj, in_deg, out_deg = build_raw_adjacency(nodes, edges)

    contractible = set()
    for nid in nodes:
        if nid in protected_ids:
            continue
        if in_deg[nid] == 1 and out_deg[nid] == 1:
            contractible.add(nid)

    # Build simplified adjacency: for each non-contractible node, follow
    # outgoing chains through contractible nodes until hitting the next
    # non-contractible node.
    # Edge format: (target, total_distance, [intermediate_node_ids])
    important_nodes = set(nodes.keys()) - contractible
    simplified_adj = {nid: [] for nid in important_nodes}

    for src in important_nodes:
        for next_node, edge_dist in out_adj[src]:
            chain = []
            total_dist = edge_dist
            current = next_node

            while current in contractible:
                chain.append(current)
                neighbors = out_adj[current]
                if len(neighbors) != 1:
                    break
                nxt, d = neighbors[0]
                total_dist += d
                current = nxt

            if current in important_nodes:
                simplified_adj[src].append((current, total_dist, chain))

    simplified_nodes = {nid: nodes[nid] for nid in important_nodes}

    return simplified_nodes, simplified_adj


def dijkstra_simplified(adj, source):
    """Dijkstra on the simplified graph. Returns distances, previous-node map,
    and the edge used to reach each node (for chain expansion)."""
    dist = {source: 0.0}
    prev = {source: None}
    prev_edge = {source: None}
    pq = [(0.0, source)]

    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, float("inf")):
            continue
        for v, w, chain in adj[u]:
            nd = d + w
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                prev[v] = u
                prev_edge[v] = chain
                heapq.heappush(pq, (nd, v))

    return dist, prev, prev_edge


def reconstruct_simplified_path(prev, prev_edge, target):
    """Reconstruct a path on the simplified graph and expand all contracted chains."""
    if target not in prev:
        return []

    # First get the sequence of important nodes in reverse
    rev_nodes = []
    rev_chains = []
    cur = target
    while cur is not None:
        rev_nodes.append(cur)
        chain = prev_edge.get(cur)
        rev_chains.append(chain if chain else [])
        cur = prev.get(cur)

    rev_nodes.reverse()
    rev_chains.reverse()

    # Build the full expanded path
    full_path = [rev_nodes[0]]
    for i in range(1, len(rev_nodes)):
        chain = rev_chains[i]
        for intermediate in chain:
            full_path.append(intermediate)
        full_path.append(rev_nodes[i])

    return full_path


def solve_k_tsp(n_total, pair_dist, k, forced_start_idx=0):
    """
    Select the best k targets (from indices 1..n_total-1) and find the shortest
    open path starting at forced_start_idx through exactly k of them.

    Uses density-aware greedy: at each step pick the candidate that is close
    to the current position AND sits in a dense neighbourhood of other unvisited
    targets, so the tour front-loads clustered areas.
    """
    INF = float("inf")
    n_targets = n_total - 1

    if k <= 0:
        return [forced_start_idx], 0.0
    if k >= n_targets:
        k = n_targets

    def path_cost(tour):
        c = 0.0
        for i in range(len(tour) - 1):
            c += pair_dist[tour[i]][tour[i + 1]]
        return c

    def density_score(current, candidate, available, progress):
        """Lower score = better. Blends travel distance with neighbourhood density.
        `progress` goes from 0 (start) to 1 (last pick) so density fades out."""
        dist_c = pair_dist[current][candidate]
        if dist_c >= INF:
            return INF

        # Neighbourhood density: sum of inverse distances from candidate to
        # other unvisited targets (how many points can we quickly reach next)
        density = 0.0
        for other in available:
            if other == candidate:
                continue
            d = pair_dist[candidate][other]
            if d < INF:
                density += 1.0 / (1.0 + d)

        # Early in the tour density_weight is high (favour clusters),
        # late in the tour it fades to pure nearest-neighbour
        density_weight = 2.0 * (1.0 - progress)
        return dist_c / (1.0 + density_weight * density)

    def density_greedy(first_target):
        available = set(range(1, n_total))
        available.discard(first_target)
        tour = [forced_start_idx, first_target]
        current = first_target
        for step in range(k - 1):
            progress = (step + 1) / k
            best_next = -1
            best_score = INF
            for j in available:
                sc = density_score(current, j, available, progress)
                if sc < best_score:
                    best_score = sc
                    best_next = j
            if best_next == -1 or best_score >= INF:
                return None
            tour.append(best_next)
            available.remove(best_next)
            current = best_next
        return tour

    best_tour = None
    best_cost = INF

    print(f"  -> Building candidates via density-aware greedy ({n_targets} starts)...")
    for first in range(1, n_total):
        if pair_dist[forced_start_idx][first] >= INF:
            continue
        tour = density_greedy(first)
        if tour and len(tour) == k + 1:
            cost = path_cost(tour)
            if cost < best_cost:
                best_cost = cost
                best_tour = tour[:]

    if best_tour is None:
        return None, INF

    print(f"  -> Best greedy cost: {best_cost:.4f}. Refining with swap-opt...")

    included = set(best_tour[1:])
    excluded = set(range(1, n_total)) - included

    # Swap-opt: try replacing an included target with an excluded one at
    # the same position. This keeps the density-first ordering intact while
    # allowing better target choices.
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best_tour)):
            for exc in list(excluded):
                trial = best_tour[:]
                old = trial[i]
                trial[i] = exc
                tc = path_cost(trial)
                if tc < best_cost - 1e-10:
                    best_tour = trial
                    best_cost = tc
                    included.remove(old)
                    included.add(exc)
                    excluded.remove(exc)
                    excluded.add(old)
                    improved = True
                    break
            if improved:
                break

    print(f"  -> Optimized cost: {best_cost:.4f}")
    return best_tour, best_cost


def plot_full_path(all_nodes, full_path, target_ids_set):
    fig, ax = plt.subplots(figsize=(18, 11))

    all_x = [all_nodes[nid][0] for nid in all_nodes]
    all_y = [all_nodes[nid][1] for nid in all_nodes]
    ax.plot(all_x, all_y, "o", color="#e0e0e0", markersize=1.5, zorder=1, label="All nodes")

    xs = [all_nodes[nid][0] for nid in full_path]
    ys = [all_nodes[nid][1] for nid in full_path]
    ax.plot(xs, ys, "-", color="steelblue", linewidth=1.2, zorder=2, label="Path")

    for nid in full_path:
        if nid in target_ids_set:
            ax.plot(all_nodes[nid][0], all_nodes[nid][1], "D", color="red", markersize=7, zorder=4)
            ax.annotate(nid, (all_nodes[nid][0], all_nodes[nid][1]),
                        fontsize=7, ha="center", va="bottom", color="darkred",
                        fontweight="bold", xytext=(0, 5), textcoords="offset points")

    ax.plot(all_nodes[full_path[0]][0], all_nodes[full_path[0]][1], "s",
            color="green", markersize=10, zorder=5, label="Start")
    ax.plot(all_nodes[full_path[-1]][0], all_nodes[full_path[-1]][1], "^",
            color="purple", markersize=10, zorder=5, label="End")

    ax.plot([], [], "D", color="red", markersize=7, label="Target nodes (weighted)")
    ax.set_title("TSP Solution - Shortest Directed Path Through Weighted Nodes", fontsize=14)
    ax.set_xlabel("X")
    ax.set_ylabel("Y")
    ax.legend(loc="upper right")
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("tsp_full_path.png", dpi=150)
    plt.show()


def plot_animated_path(all_nodes, full_path, target_ids_set):
    fig, ax = plt.subplots(figsize=(18, 11))

    all_x = [all_nodes[nid][0] for nid in all_nodes]
    all_y = [all_nodes[nid][1] for nid in all_nodes]
    margin = 0.5
    ax.set_xlim(min(all_x) - margin, max(all_x) + margin)
    ax.set_ylim(min(all_y) - margin, max(all_y) + margin)
    ax.set_aspect("equal")
    ax.grid(True, alpha=0.3)
    ax.set_title("TSP Solution - Animated Path Construction", fontsize=14)
    ax.set_xlabel("X")
    ax.set_ylabel("Y")

    ax.plot(all_x, all_y, "o", color="#e0e0e0", markersize=1.5, zorder=1)

    path_x = [all_nodes[nid][0] for nid in full_path]
    path_y = [all_nodes[nid][1] for nid in full_path]

    line, = ax.plot([], [], "-", color="steelblue", linewidth=1.2, zorder=2)
    points, = ax.plot([], [], "o", color="steelblue", markersize=2, zorder=3)
    target_scatter, = ax.plot([], [], "D", color="red", markersize=7, zorder=4, label="Target nodes")
    start_marker, = ax.plot([], [], "s", color="green", markersize=10, zorder=5, label="Start")
    counter_text = ax.text(0.02, 0.98, "", transform=ax.transAxes,
                           fontsize=10, va="top", ha="left",
                           bbox=dict(boxstyle="round", facecolor="wheat", alpha=0.8))

    target_indices = {i for i, nid in enumerate(full_path) if nid in target_ids_set}
    total_targets = len(target_ids_set)

    step = max(1, len(full_path) // 500)
    frame_indices = list(range(0, len(full_path), step))
    if frame_indices[-1] != len(full_path) - 1:
        frame_indices.append(len(full_path) - 1)

    def init():
        line.set_data([], [])
        points.set_data([], [])
        target_scatter.set_data([], [])
        start_marker.set_data([], [])
        counter_text.set_text("")
        return line, points, target_scatter, start_marker, counter_text

    def update(frame_num):
        idx = frame_indices[frame_num]
        line.set_data(path_x[: idx + 1], path_y[: idx + 1])
        points.set_data(path_x[: idx + 1], path_y[: idx + 1])
        start_marker.set_data([path_x[0]], [path_y[0]])

        tx = [path_x[i] for i in range(idx + 1) if i in target_indices]
        ty = [path_y[i] for i in range(idx + 1) if i in target_indices]
        target_scatter.set_data(tx, ty)

        visited = len(tx)
        counter_text.set_text(f"Nodes in path: {idx + 1}/{len(full_path)}\n"
                              f"Targets visited: {visited}/{total_targets}")
        return line, points, target_scatter, start_marker, counter_text

    ax.legend(loc="upper right")
    interval = max(10, 75000 // len(frame_indices))
    anim = animation.FuncAnimation(fig, update, init_func=init,
                                   frames=len(frame_indices), interval=interval,
                                   blit=True, repeat=False)
    plt.tight_layout()
    plt.show()


def main():
    graphml_path = "main_track.graphml"
    all_nodes, weighted_ids, edges = parse_graphml(graphml_path)

    # ── PARAMETERS ──────────────────────────────────────────────────
    START_NODE_ID = "151"
    NUM_TARGETS = 32         # how many target points to visit (None = all)
    # ────────────────────────────────────────────────────────────────

    print(f"Original graph: {len(all_nodes)} nodes, {len(edges)} edges")
    print(f"Weighted (target) nodes ({len(weighted_ids)}): {sorted(weighted_ids, key=int)}")
    print(f"Start node: {START_NODE_ID}")
    print(f"Requested targets to visit: {NUM_TARGETS if NUM_TARGETS is not None else 'ALL'}")

    if START_NODE_ID not in all_nodes:
        print(f"ERROR: Start node {START_NODE_ID} does not exist in the graph.")
        return

    protected = weighted_ids | {START_NODE_ID}

    print("\nSimplifying graph (contracting pass-through chains)...")
    sim_nodes, sim_adj = simplify_graph(all_nodes, edges, weighted_ids, protected)
    sim_edge_count = sum(len(v) for v in sim_adj.values())
    print(f"Simplified graph: {len(sim_nodes)} nodes, {sim_edge_count} edges")

    target_ids = sorted(weighted_ids, key=int)

    print(f"\nComputing shortest directed paths from {START_NODE_ID} and between targets...")
    all_dists = {}
    all_prevs = {}
    all_prev_edges = {}

    all_relevant = [START_NODE_ID] + [tid for tid in target_ids if tid != START_NODE_ID]
    for nid in all_relevant:
        d, p, pe = dijkstra_simplified(sim_adj, nid)
        all_dists[nid] = d
        all_prevs[nid] = p
        all_prev_edges[nid] = pe

    start_dists = all_dists[START_NODE_ID]
    reachable_targets = [tid for tid in target_ids if tid != START_NODE_ID
                         and start_dists.get(tid, float("inf")) < float("inf")]
    dropped = [tid for tid in target_ids if tid != START_NODE_ID
               and start_dists.get(tid, float("inf")) == float("inf")]
    if dropped:
        print(f"\n  WARNING: {len(dropped)} targets unreachable from {START_NODE_ID}, excluded: {dropped}")

    tsp_nodes = [START_NODE_ID] + reachable_targets
    n_tsp = len(tsp_nodes)
    n_available = n_tsp - 1

    k = min(NUM_TARGETS, n_available) if NUM_TARGETS is not None else n_available
    print(f"\n  Available reachable targets: {n_available}")
    print(f"  Will visit: {k} targets")

    pair_dist = [[float("inf")] * n_tsp for _ in range(n_tsp)]
    for i in range(n_tsp):
        for j in range(n_tsp):
            if i != j:
                d = all_dists[tsp_nodes[i]].get(tsp_nodes[j], float("inf"))
                pair_dist[i][j] = d

    for i in range(n_tsp):
        pair_dist[i][0] = float("inf")

    print(f"\nSolving k-TSP: start={START_NODE_ID}, k={k}/{n_available} targets...")
    tour_indices, tour_cost = solve_k_tsp(n_tsp, pair_dist, k, forced_start_idx=0)

    if tour_indices is None or tour_cost == float("inf"):
        print(f"ERROR: Cannot find a valid path visiting {k} targets from {START_NODE_ID}.")
        return

    tour_ids = [tsp_nodes[i] for i in tour_indices]
    selected_targets = set(tour_ids[1:])

    print(f"\nSelected targets ({len(selected_targets)}/{n_available}): {sorted(selected_targets, key=int)}")
    print(f"Tour order: {' -> '.join(tour_ids)}")
    print(f"Total directed path distance: {tour_cost:.4f}")

    print("\nReconstructing full path (expanding contracted chains)...")
    full_path = []
    for step_i in range(len(tour_ids) - 1):
        src = tour_ids[step_i]
        dst = tour_ids[step_i + 1]
        segment = reconstruct_simplified_path(
            all_prevs[src], all_prev_edges[src], dst
        )
        if not segment:
            print(f"  WARNING: No directed path from {src} to {dst}")
            continue
        if full_path and full_path[-1] == segment[0]:
            segment = segment[1:]
        full_path.extend(segment)

    print(f"Full path length: {len(full_path)} nodes (all original IDs)")
    print(f"\nFull path (node IDs):")
    print(" -> ".join(full_path))

    plot_full_path(all_nodes, full_path, selected_targets)
    plot_animated_path(all_nodes, full_path, selected_targets)


if __name__ == "__main__":
    main()
