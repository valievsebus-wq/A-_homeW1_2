import sys
from collections import defaultdict, deque

# ---------------- Parsing ----------------
def read_file(path):
    k = None
    edges = set()
    vertices = set()
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.lower().startswith("colors="):
                try:
                    k = int(line.split("=", 1)[1])
                except ValueError:
                    raise ValueError("Invalid colors= line")
                continue
            parts = line.split(",")
            if len(parts) != 2:
                raise ValueError(f"Invalid edge line: {line}")
            try:
                u = int(parts[0].strip())
                v = int(parts[1].strip())
            except ValueError:
                raise ValueError(f"Non-integer vertex in: {line}")
            if u == v:
                return k, None, None, "failure_self_loop"
            a, b = (u, v) if u < v else (v, u)
            edges.add((a, b))
            vertices.add(u)
            vertices.add(v)
    if k is None:
        raise ValueError("Missing colors= line")
    adj = defaultdict(set)
    for (u, v) in edges:
        adj[u].add(v)
        adj[v].add(u)
    variables = sorted(vertices)
    return k, variables, adj, None


# ---------------- Heuristics ----------------

def choose_var(assignment, domains, adj):
    best = None
    for var in domains:
        if var in assignment:
            continue
        dom_size = len(domains[var])
        deg = len(adj[var])
        key = (dom_size, -deg, var)
        if best is None or key < best[0]:
            best = (key, var)
    return None if best is None else best[1]


def order_vals(var, domains, adj, assignment):
    ordering = []
    for val in sorted(domains[var]):
        eliminated = 0
        for nb in adj[var]:
            if nb in assignment:
                continue
            if val in domains[nb]:
                eliminated += 1
        ordering.append((eliminated, val))
    ordering.sort()
    return [v for _, v in ordering]


def check_arc(xi, xj, domains, trail):
    to_remove = []
    dom_i = domains[xi]
    dom_j = domains[xj]
    for a in dom_i:
        supported = any(b != a for b in dom_j)
        if not supported:
            to_remove.append(a)
    if not to_remove:
        return False
    for a in to_remove:
        dom_i.remove(a)
        trail.append((xi, a))
    return True

# ---------------- AC-3 with trail/undo ----------------
def enforce_ac3(domains, adj, trail, init_queue=None):
    """Enforce arc consistency using AC-3 algorithm."""
    if init_queue is None:
        q = deque()
        for xi in domains:
            for xj in adj[xi]:
                q.append((xi, xj))
    else:
        q = deque(init_queue)
    while q:
        xi, xj = q.popleft()
        if check_arc(xi, xj, domains, trail):
            if not domains[xi]:
                return False
            for xk in adj[xi]:
                if xk != xj:
                    q.append((xk, xi))
    return True


def assign_val(var, val, domains, trail):
    to_remove = [a for a in domains[var] if a != val]
    for a in to_remove:
        domains[var].remove(a)
        trail.append((var, a))


def undo_changes(domains, trail, mark):
    while len(trail) > mark:
        var, val = trail.pop()
        domains[var].add(val)

# ---------------- Backtracking ----------------
def is_valid(var, val, assignment, adj):
    """Check if assigning val to var is valid given current assignment."""
    for nb in adj[var]:
        if nb in assignment and assignment[nb] == val:
            return False
    return True


def solve_bt(assignment, domains, adj, trail):
    if len(assignment) == len(domains):
        return True
    var = choose_var(assignment, domains, adj)
    if var is None:
        return True
    for val in order_vals(var, domains, adj, assignment):
        if not is_valid(var, val, assignment, adj):
            continue
        mark = len(trail)
        assignment[var] = val
        assign_val(var, val, domains, trail)
        init_queue = [(nb, var) for nb in adj[var]]
        if enforce_ac3(domains, adj, trail, init_queue=init_queue):
            if solve_bt(assignment, domains, adj, trail):
                return True
        del assignment[var]
        undo_changes(domains, trail, mark)
    return False

# ---------------- Main ----------------
def main():
    if len(sys.argv) != 2:
        print("failure")
        return
    path = sys.argv[1]
    try:
        k, variables, adj, err = read_file(path)
        if err == "failure_self_loop":
            print("failure")
            return
    except Exception:
        print("failure")
        return
    if not variables:
        print("SOLUTION: {}")
        return
    domains = {v: set(range(1, k + 1)) for v in variables}
    assignment = {}
    trail = []
    if not enforce_ac3(domains, adj, trail):
        print("failure")
        return
    ok = solve_bt(assignment, domains, adj, trail)
    if not ok:
        print("failure")
        return
    sol = {v: assignment[v] for v in sorted(assignment)}
    print(f"SOLUTION: {sol}")


if __name__ == "__main__":
    main()
