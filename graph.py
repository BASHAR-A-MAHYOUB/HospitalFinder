# graph.py
import math
from heapq import heappush, heappop

# Haversine Distance (km)
def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return R * (2 * math.atan2(math.sqrt(a), math.sqrt(1-a)))

class Graph:
    def __init__(self):
        self.adj = {}

    def add_node(self, node):
        if node not in self.adj:
            self.adj[node] = []

    def add_edge(self, u, v, w):
        self.add_node(u)
        self.add_node(v)
        self.adj[u].append((v, w))
        self.adj[v].append((u, w))  # undirected graph

    def dijkstra(self, start, goal):
        pq = [(0, start, [])]
        visited = set()

        while pq:
            dist, node, path = heappop(pq)

            if node in visited:
                continue
            visited.add(node)

            new_path = path + [node]

            if node == goal:
                return new_path, dist

            for neighbor, weight in self.adj.get(node, []):
                if neighbor not in visited:
                    heappush(pq, (dist + weight, neighbor, new_path))

        return None, float("inf")
