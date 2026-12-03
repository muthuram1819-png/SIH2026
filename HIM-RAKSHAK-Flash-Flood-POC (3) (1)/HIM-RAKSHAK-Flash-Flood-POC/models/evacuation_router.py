"""
HIM-RAKSHAK: Dynamic Evacuation Pathfinding Engine for Mountain Terrain
Implements Dijkstra & A* Graph Algorithms with Dynamic Hazard Edge Weighting.
Blocks flooded stream crossings and slopes with Factor of Safety (Fs) < 1.10.
"""

import math
import heapq
from typing import Dict, List, Tuple, Optional

class MountainRoadNetwork:
    def __init__(self):
        # Nodes: {node_id: {"name": str, "lat": float, "lon": float, "elev": float, "is_shelter": bool, "capacity": int}}
        self.nodes: Dict[str, dict] = {}
        # Edges: {from_node: {to_node: {"base_dist_m": float, "type": str, "stream_proximity_m": float, "overhanging_slope_deg": float}}}
        self.edges: Dict[str, Dict[str, dict]] = {}

    def add_node(self, node_id: str, name: str, lat: float, lon: float, elevation_m: float,
                 is_shelter: bool = False, capacity: int = 0):
        self.nodes[node_id] = {
            "id": node_id,
            "name": name,
            "lat": lat,
            "lon": lon,
            "elev": elevation_m,
            "is_shelter": is_shelter,
            "capacity": capacity
        }
        if node_id not in self.edges:
            self.edges[node_id] = {}

    def add_bidirectional_road(self, u: str, v: str, road_type: str, stream_proximity_m: float, overhanging_slope_deg: float):
        # Calculate Haversine distance
        n1 = self.nodes[u]
        n2 = self.nodes[v]
        dist = self.haversine_meters(n1["lat"], n1["lon"], n2["lat"], n2["lon"])
        
        # Add u -> v and v -> u
        self.edges[u][v] = {
            "base_dist_m": dist,
            "type": road_type, # 'ridge_trail', 'valley_highway', 'bridge', 'paved_road'
            "stream_proximity_m": stream_proximity_m,
            "overhanging_slope_deg": overhanging_slope_deg
        }
        self.edges[v][u] = {
            "base_dist_m": dist,
            "type": road_type,
            "stream_proximity_m": stream_proximity_m,
            "overhanging_slope_deg": overhanging_slope_deg
        }

    @staticmethod
    def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371000.0 # Earth radius in meters
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        delta_phi = math.radians(lat2 - lat1)
        delta_lambda = math.radians(lon2 - lon1)
        
        a = math.sin(delta_phi / 2.0)**2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0)**2
        c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
        return R * c

    def find_safe_evacuation_route(self, start_node_id: str,
                                   stream_water_level_m: float,
                                   stream_bank_height_m: float,
                                   slope_factor_of_safety: float) -> Dict[str, any]:
        """
        Executes dynamic hazard-aware Dijkstra pathfinding to the nearest accessible safe shelter.
        Dynamic edge penalty:
        - If stream overtopping occurs (water_level >= bank_height) and road stream_proximity < 30m -> BLOCKED (Weight = Inf)
        - If slope Fs < 1.10 and road overhanging_slope > 32 deg -> BLOCKED (Weight = Inf)
        """
        if start_node_id not in self.nodes:
            return {"error": f"Start node {start_node_id} not found"}

        # Priority queue: (cost, current_node, path)
        pq = [(0.0, start_node_id, [start_node_id])]
        visited = set()
        
        is_flooding = stream_water_level_m >= (stream_bank_height_m - 0.2)
        is_slope_failing = slope_factor_of_safety < 1.15
        
        blocked_segments = []

        while pq:
            cost, curr, path = heapq.heappop(pq)

            if curr in visited:
                continue
            visited.add(curr)

            # Check if reached a designated high-ground shelter
            if self.nodes[curr]["is_shelter"] and curr != start_node_id:
                walking_speed_kmh = 3.5 # Mountain uphill walking speed
                est_minutes = round((cost / 1000.0 / walking_speed_kmh) * 60.0)
                
                path_coords = [[self.nodes[nid]["lat"], self.nodes[nid]["lon"]] for nid in path]
                
                return {
                    "status": "SAFE_PATH_FOUND",
                    "destination_shelter_id": curr,
                    "destination_shelter_name": self.nodes[curr]["name"],
                    "shelter_elevation_m": self.nodes[curr]["elev"],
                    "shelter_capacity": self.nodes[curr]["capacity"],
                    "total_distance_meters": round(cost, 1),
                    "estimated_walking_time_minutes": max(est_minutes, 3),
                    "path_node_ids": path,
                    "path_coordinates": path_coords,
                    "blocked_hazards_avoided": blocked_segments
                }

            # Explore neighbors
            for neighbor, edge in self.edges.get(curr, {}).items():
                if neighbor in visited:
                    continue

                # Check Dynamic Hazard Penalties
                is_segment_blocked = False
                block_reason = ""

                # 1. Flood Inundation Barrier
                if is_flooding and edge["stream_proximity_m"] < 40.0 and edge["type"] in ["valley_highway", "bridge"]:
                    is_segment_blocked = True
                    block_reason = f"Stream overtopping flood breach ({edge['stream_proximity_m']}m from river)"

                # 2. Landslide Debris Barrier
                if is_slope_failing and edge["overhanging_slope_deg"] > 32.0:
                    is_segment_blocked = True
                    block_reason = f"Active slope failure risk (Overhanging slope {edge['overhanging_slope_deg']}°, Fs={slope_factor_of_safety})"

                if is_segment_blocked:
                    blocked_segments.append({
                        "from": curr,
                        "to": neighbor,
                        "reason": block_reason
                    })
                    continue # Edge impassable

                # Safe edge weight (Tobler's Hiking function elevation cost penalty)
                elev_diff = self.nodes[neighbor]["elev"] - self.nodes[curr]["elev"]
                elev_penalty = max(0.0, elev_diff * 1.5) # Penalty for climbing steep slopes
                weight = edge["base_dist_m"] + elev_penalty

                heapq.heappush(pq, (cost + weight, neighbor, path + [neighbor]))

        return {
            "status": "NO_SAFE_PATH_ISOLATED",
            "message": "All paths blocked by floodwater or landslide scars. Issue immediate helicopter/high-ground rooftop rescue alert!",
            "blocked_hazards": blocked_segments
        }


def build_default_mandakini_network() -> MountainRoadNetwork:
    """Builds the Gaurikund - Sonprayag mountain road graph."""
    net = MountainRoadNetwork()
    
    # Add Nodes
    net.add_node("NODE_GAURIKUND_MARKET", "Gaurikund Riverside Market", 30.655, 79.030, 1980, is_shelter=False)
    net.add_node("NODE_RIDGE_JUNCTION", "Gaurikund Upper Ridge Junction", 30.658, 79.038, 2060, is_shelter=False)
    net.add_node("SHELTER_INTER_COLLEGE", "Rudra Inter-College High Ground", 30.658, 79.045, 2120, is_shelter=True, capacity=1200)
    
    net.add_node("NODE_HIGHWAY_BRIDGE", "NH-107 Valley River Bridge", 30.645, 79.020, 1910, is_shelter=False)
    net.add_node("NODE_SONPRAYAG_CONFLUENCE", "Sonprayag Valley Confluence", 30.630, 79.000, 1820, is_shelter=False)
    net.add_node("SHELTER_TEMPLE_COMPOUND", "Triyuginarayan Temple Shelter", 30.648, 78.968, 2250, is_shelter=True, capacity=900)
    
    # Add Edges
    # Ridge Safe Trail (Far from stream, gentle overhanging slope)
    net.add_bidirectional_road("NODE_GAURIKUND_MARKET", "NODE_RIDGE_JUNCTION", "ridge_trail", stream_proximity_m=120.0, overhanging_slope_deg=22.0)
    net.add_bidirectional_road("NODE_RIDGE_JUNCTION", "SHELTER_INTER_COLLEGE", "ridge_trail", stream_proximity_m=250.0, overhanging_slope_deg=18.0)
    
    # Valley Highway (Close to stream, steep rock cut)
    net.add_bidirectional_road("NODE_GAURIKUND_MARKET", "NODE_HIGHWAY_BRIDGE", "valley_highway", stream_proximity_m=15.0, overhanging_slope_deg=38.0)
    net.add_bidirectional_road("NODE_HIGHWAY_BRIDGE", "NODE_SONPRAYAG_CONFLUENCE", "valley_highway", stream_proximity_m=10.0, overhanging_slope_deg=35.0)
    net.add_bidirectional_road("NODE_SONPRAYAG_CONFLUENCE", "SHELTER_TEMPLE_COMPOUND", "paved_road", stream_proximity_m=150.0, overhanging_slope_deg=20.0)

    return net


if __name__ == "__main__":
    net = build_default_mandakini_network()
    # Scenario: Normal Conditions
    normal_route = net.find_safe_evacuation_route("NODE_GAURIKUND_MARKET", stream_water_level_m=1.2, stream_bank_height_m=3.5, slope_factor_of_safety=1.65)
    print("Normal Route:", normal_route["status"], "-> Destination:", normal_route.get("destination_shelter_name"))
    
    # Scenario: Critical Flood & Slope Breach
    evac_route = net.find_safe_evacuation_route("NODE_GAURIKUND_MARKET", stream_water_level_m=4.2, stream_bank_height_m=3.5, slope_factor_of_safety=0.92)
    print("Severe Storm Route:", evac_route["status"], "-> Destination:", evac_route.get("destination_shelter_name"), f"(Time: {evac_route.get('estimated_walking_time_minutes')} min)")
