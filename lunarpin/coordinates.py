import math

# Constant for Mean Lunar Radius
R_MOON = 1737400.0  # meters

def selenographic_to_cartesian(latitude: float, longitude: float, altitude: float = 0.0) -> dict:
    """
    Converts Selenographic (spherical) coordinates to Selenocentric Cartesian (ECEF equivalent).
    Reference: IAU/IAG Moon-2000 Datum (perfect sphere with R = 1,737,400 m).
    
    :param latitude: Latitude in degrees [-90.0, 90.0]
    :param longitude: Longitude in degrees [-180.0, 180.0]
    :param altitude: Altitude in meters above the mean lunar radius
    :return: Dict containing x, y, z coordinates in meters
    """
    lat_rad = math.radians(latitude)
    lon_rad = math.radians(longitude)
    r = R_MOON + altitude
    
    x = r * math.cos(lat_rad) * math.cos(lon_rad)
    y = r * math.cos(lat_rad) * math.sin(lon_rad)
    z = r * math.sin(lat_rad)
    
    return {'x': x, 'y': y, 'z': z}

def cartesian_to_selenographic(x: float, y: float, z: float) -> dict:
    """
    Converts Selenocentric Cartesian coordinates to Selenographic coordinates.
    
    :param x: Cartesian X in meters
    :param y: Cartesian Y in meters
    :param z: Cartesian Z in meters
    :return: Dict containing latitude (degrees), longitude (degrees), and altitude (meters)
    """
    r = math.sqrt(x * x + y * y + z * z)
    altitude = r - R_MOON
    latitude = 0.0
    longitude = 0.0
    
    if r > 0.0001:
        latitude = math.degrees(math.asin(z / r))
        longitude = math.degrees(math.atan2(y, x))
        
    return {
        'latitude': round(latitude, 6),
        'longitude': round(longitude, 6),
        'altitude': round(altitude, 2)
    }

def selenographic_to_topocentric(latitude: float, longitude: float, origin: dict, altitude: float = 0.0) -> dict:
    """
    Projects Selenographic coordinates to Local Topocentric ENU (East-North-Up) tangent plane.
    
    :param latitude: Target latitude in degrees
    :param longitude: Target longitude in degrees
    :param origin: Origin coordinates dict with keys 'latitude', 'longitude', and optional 'altitude'
    :param altitude: Target altitude in meters (default 0.0)
    :return: Dict containing east, north, up displacements in meters
    """
    p = selenographic_to_cartesian(latitude, longitude, altitude)
    p0 = selenographic_to_cartesian(origin['latitude'], origin['longitude'], origin.get('altitude', 0.0))
    
    dx = p['x'] - p0['x']
    dy = p['y'] - p0['y']
    dz = p['z'] - p0['z']
    
    lat_rad = math.radians(origin['latitude'])
    lon_rad = math.radians(origin['longitude'])
    
    # ENU transformation matrix calculation
    east = -math.sin(lon_rad) * dx + math.cos(lon_rad) * dy
    north = -math.sin(lat_rad) * math.cos(lon_rad) * dx - math.sin(lat_rad) * math.sin(lon_rad) * dy + math.cos(lat_rad) * dz
    up = math.cos(lat_rad) * math.cos(lon_rad) * dx + math.cos(lat_rad) * math.sin(lon_rad) * dy + math.sin(lat_rad) * dz
    
    return {
        'east': east,
        'north': north,
        'up': up
    }

def clamp_map_lat(lat: float) -> float:
    """
    Clamps latitude to avoid Web Mercator projection bounds overflow (commonly +-85.0511).
    Used primarily for visualization while keeping exact values for geocoding calculations.
    """
    return max(min(lat, 84.9), -84.9)

def pixel_to_selenographic_equirectangular(px: float, py: float, W: int, H: int, bounds: dict) -> dict:
    """
    Maps pixel (px, py) on an image of size (W, H) using Equirectangular projection.
    
    :param px: Pixel X coordinate (0-indexed)
    :param py: Pixel Y coordinate (0-indexed, 0 at top)
    :param W: Image width in pixels
    :param H: Image height in pixels
    :param bounds: Bounding box dict with keys 'lat_min', 'lat_max', 'lon_min', 'lon_max'
    :return: Dict containing latitude, longitude, and default altitude of 0.0
    """
    lat_min = bounds['lat_min']
    lat_max = bounds['lat_max']
    lon_min = bounds['lon_min']
    lon_max = bounds['lon_max']
    
    # Use pixel center coordinates for better mapping accuracy
    lon = lon_min + ((px + 0.5) / W) * (lon_max - lon_min)
    lat = lat_max - ((py + 0.5) / H) * (lat_max - lat_min)
    
    # Normalize longitude to [-180, 180]
    lon = (lon + 180.0) % 360.0 - 180.0
    
    return {
        'latitude': lat,
        'longitude': lon,
        'altitude': 0.0
    }

def pixel_to_selenographic_polar(px: float, py: float, W: int, H: int, pole: str, lat_limit: float, lon_meridian: float = 0.0) -> dict:
    """
    Maps pixel (px, py) on an image of size (W, H) using Polar Stereographic projection.
    
    :param px: Pixel X coordinate (0-indexed)
    :param py: Pixel Y coordinate (0-indexed, 0 at top)
    :param W: Image width in pixels
    :param H: Image height in pixels
    :param pole: 'North' or 'South'
    :param lat_limit: Latitude value at the circular boundary of the image (e.g. -80.0 for South)
    :param lon_meridian: Longitude of the central meridian (pointing up/down)
    :return: Dict containing latitude, longitude, and default altitude of 0.0
    """
    cx = W / 2.0
    cy = H / 2.0
    
    # Coordinates relative to center, pixel-centered
    dx = (px + 0.5) - cx
    dy = cy - (py + 0.5)  # y is inverted in image coordinates
    
    d = math.sqrt(dx * dx + dy * dy)
    r_limit = min(cx, cy)  # Radius corresponding to the limiting latitude
    
    if pole.lower() == 'south':
        # Colatitude (distance from south pole in radians) at limit
        theta_limit = math.radians(lat_limit - (-90.0))
        C = r_limit / math.tan(theta_limit / 2.0) if theta_limit > 0 else r_limit
        
        # Colatitude for current pixel
        theta = 2.0 * math.atan(d / C) if C > 0 else 0.0
        lat = -90.0 + math.degrees(theta)
        
        # Longitude (0 is up, East/positive is clockwise, matches standard atan2)
        lon = math.degrees(math.atan2(dx, dy)) + lon_meridian
    else:
        # Colatitude (distance from north pole in radians) at limit
        theta_limit = math.radians(90.0 - lat_limit)
        C = r_limit / math.tan(theta_limit / 2.0) if theta_limit > 0 else r_limit
        
        # Colatitude for current pixel
        theta = 2.0 * math.atan(d / C) if C > 0 else 0.0
        lat = 90.0 - math.degrees(theta)
        
        # Longitude (0 is down, East/positive is counter-clockwise or clockwise depending on map setup)
        # Using standard mapping: 0 longitude points down, East is to the right
        lon = math.degrees(math.atan2(dx, -dy)) + lon_meridian
        
    # Normalize longitude to [-180, 180]
    lon = (lon + 180.0) % 360.0 - 180.0
    
    return {
        'latitude': lat,
        'longitude': lon,
        'altitude': 0.0
    }
