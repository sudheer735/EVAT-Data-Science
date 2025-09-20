from __future__ import annotations
import math
from typing import Tuple

# Haversine distance in kilometers
def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi  = math.radians(lat2 - lat1)
    dlamb = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlamb/2)**2
    return 2 * R * math.asin(math.sqrt(a))

def total_via_point_km(o: Tuple[float,float], p: Tuple[float,float], d: Tuple[float,float]) -> float:
    return haversine_km(o[0], o[1], p[0], p[1]) + haversine_km(p[0], p[1], d[0], d[1])
