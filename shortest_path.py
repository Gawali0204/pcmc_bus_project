import heapq

graph = {
    "Nigdi": {"Chinchwad": 5, "Hinjewadi": 7},
    "Chinchwad": {"Nigdi": 5, "Bhosari": 6},
    "Bhosari": {"Chinchwad": 6, "Shivajinagar": 10},
    "Shivajinagar": {"Bhosari": 10, "Swargate": 4, "Hinjewadi": 9},
    "Swargate": {"Shivajinagar": 4},
    "Hinjewadi": {"Nigdi": 7, "Shivajinagar": 9}
}

def dijkstra(graph, start, end):
    queue = [(0, start, [])]
    visited = set()

    while queue:
        (cost, node, path) = heapq.heappop(queue)

        if node in visited:
            continue

        visited.add(node)
        path = path + [node]

        if node == end:
            return cost, path

        for neighbor, weight in graph.get(node, {}).items():
            if neighbor not in visited:
                heapq.heappush(queue, (cost + weight, neighbor, path))

    return float("inf"), []