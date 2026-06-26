import os
import csv
from PIL import Image
import numpy as np
from .coordinates import pixel_to_selenographic_equirectangular, pixel_to_selenographic_polar
from .encoding import encode_coordinates

# Optional imports handled gracefully
try:
    import fitz  # PyMuPDF for PDF rendering
    HAS_PYMUPDF = True
except ImportError:
    HAS_PYMUPDF = False

def load_image(file_path: str, page_num: int = 0, dpi: int = 150) -> Image.Image:
    """
    Loads an image from a PNG file or renders a page from a PDF file.
    
    :param file_path: Path to PNG or PDF file
    :param page_num: Page index to render if PDF (default 0)
    :param dpi: Resolution for PDF rendering (default 150)
    :return: PIL Image object
    """
    _, ext = os.path.splitext(file_path.lower())
    
    if ext == '.pdf':
        if not HAS_PYMUPDF:
            raise ImportError(
                "PyMuPDF is required to process PDF files. "
                "Please install it using: pip install pymupdf"
            )
        
        doc = fitz.open(file_path)
        if page_num >= len(doc):
            raise ValueError(f"PDF page index {page_num} out of range (total pages: {len(doc)}).")
        
        page = doc.load_page(page_num)
        pix = page.get_pixmap(dpi=dpi)
        # Convert fitz pixmap to PIL Image
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        return img
    else:
        # Load standard image (PNG, JPG, etc.)
        return Image.open(file_path).convert("RGB")

def rgb_to_hsv_pixel(r: int, g: int, b: int) -> tuple:
    """
    Converts individual RGB values to HSV.
    r, g, b in [0, 255].
    Returns (H in [0, 360], S in [0, 1], V in [0, 1])
    """
    r_n, g_n, b_n = r / 255.0, g / 255.0, b / 255.0
    mx = max(r_n, g_n, b_n)
    mn = min(r_n, g_n, b_n)
    df = mx - mn
    
    if mx == mn:
        h = 0.0
    elif mx == r_n:
        h = (60.0 * ((g_n - b_n) / df) + 360.0) % 360.0
    elif mx == g_n:
        h = (60.0 * ((b_n - r_n) / df) + 120.0) % 360.0
    else:  # mx == b_n
        h = (60.0 * ((r_n - g_n) / df) + 240.0) % 360.0
        
    s = 0.0 if mx == 0.0 else df / mx
    v = mx
    
    return h, s, v

def segment_pixels(img: Image.Image, method: str = 'hsv', **kwargs) -> tuple:
    """
    Segments the image into two classes of pixel coordinate lists.
    
    Methods:
      'hsv'       : Green (ice) and Blue (surface) based on HSV hue ranges.
      'rgb'       : Green and Blue based on RGB channel dominance.
      'intensity' : For single-channel colormaps (magma/inferno). Segments into
                    bright (yellow/white = high backscatter anomalies) and
                    mid-tone (purple/magenta = standard regolith).
    
    :param img: PIL Image object
    :param method: 'hsv', 'rgb', or 'intensity'
    :param kwargs: Threshold customization parameters
    :return: Tuple of (primary_pixels, secondary_pixels) as lists of (x, y) tuples
             For 'hsv'/'rgb': (green_pixels, blue_pixels)
             For 'intensity': (bright_pixels, midtone_pixels)
    """
    W, H = img.size
    img_data = np.array(img)
    
    primary_pixels = []
    secondary_pixels = []
    
    if method == 'intensity':
        # Intensity-based segmentation for magma/inferno/viridis colormaps.
        # Bright yellow/white pixels indicate high backscatter anomalies (potential ice).
        # Purple/magenta pixels indicate standard regolith returns.
        
        # Luminance threshold for "bright" (yellow/white) classification
        bright_lum_min = kwargs.get('bright_lum_min', 180)
        # Luminance range for "midtone" (purple/magenta) classification
        midtone_lum_min = kwargs.get('midtone_lum_min', 40)
        midtone_lum_max = kwargs.get('midtone_lum_max', 140)
        # Minimum saturation for midtone (to distinguish purple from grey)
        midtone_sat_min = kwargs.get('midtone_sat_min', 0.10)
        
        for y in range(H):
            for x in range(W):
                r, g, b = int(img_data[y, x, 0]), int(img_data[y, x, 1]), int(img_data[y, x, 2])
                
                # Skip pure black background (no data)
                if r < 10 and g < 10 and b < 10:
                    continue
                
                # Luminance (perceptual weighted)
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                
                # Bright yellow/white detection:
                # In magma colormap, bright = high R, high G, variable B
                # Yellow: R>200, G>180, B variable; White: all channels high
                if lum >= bright_lum_min and r >= 160 and g >= 140:
                    primary_pixels.append((x, y))
                # Midtone purple/magenta detection:
                # Purple/magenta has significant R and B, lower G
                elif midtone_lum_min <= lum <= midtone_lum_max:
                    h, s, v = rgb_to_hsv_pixel(r, g, b)
                    if s >= midtone_sat_min:
                        secondary_pixels.append((x, y))
                        
    elif method == 'hsv':
        # Green Hue range (default [75, 165])
        g_hue_min = kwargs.get('green_hue_min', 75.0)
        g_hue_max = kwargs.get('green_hue_max', 165.0)
        # Blue Hue range (default [180, 260])
        b_hue_min = kwargs.get('blue_hue_min', 180.0)
        b_hue_max = kwargs.get('blue_hue_max', 260.0)
        
        # General Saturation and Value thresholds
        sat_min = kwargs.get('sat_min', 0.15)
        val_min = kwargs.get('val_min', 0.15)
        
        for y in range(H):
            for x in range(W):
                r, g, b = img_data[y, x]
                # Avoid checking background (very dark pixels)
                if r < 15 and g < 15 and b < 15:
                    continue
                    
                h, s, v = rgb_to_hsv_pixel(r, g, b)
                
                if s >= sat_min and v >= val_min:
                    if g_hue_min <= h <= g_hue_max:
                        primary_pixels.append((x, y))
                    elif b_hue_min <= h <= b_hue_max:
                        secondary_pixels.append((x, y))
    else:
        # Simple RGB threshold-based segregation
        g_diff = kwargs.get('green_diff_threshold', 30)
        b_diff = kwargs.get('blue_diff_threshold', 30)
        min_channel = kwargs.get('min_channel_val', 40)
        
        for y in range(H):
            for x in range(W):
                r, g, b = map(int, img_data[y, x])
                
                # Check for Green dominance
                if g >= min_channel and g > (r + g_diff) and g > (b + g_diff):
                    primary_pixels.append((x, y))
                # Check for Blue dominance
                elif b >= min_channel and b > (r + b_diff) and b > (g + b_diff):
                    secondary_pixels.append((x, y))
                    
    return primary_pixels, secondary_pixels

def find_clusters_bfs(pixels: list, W: int, H: int, max_dist: int = 2) -> list:
    """
    Performs simple BFS/Connected Component labeling on a set of pixel coordinates
    to group them into clusters.
    
    :param pixels: List of (x, y) tuples
    :param W: Image width
    :param H: Image height
    :param max_dist: Maximum Chebyshev distance for connection (default 2 pixels)
    :return: List of clusters, where each cluster is a list of (x, y) coordinates
    """
    pixel_set = set(pixels)
    visited = set()
    clusters = []
    
    for px in pixels:
        if px in visited:
            continue
            
        # Start a new cluster BFS
        cluster = []
        queue = [px]
        visited.add(px)
        
        while queue:
            curr = queue.pop(0)
            cluster.append(curr)
            
            cx, cy = curr
            # Check neighbors within max_dist
            for dx in range(-max_dist, max_dist + 1):
                for dy in range(-max_dist, max_dist + 1):
                    neighbor = (cx + dx, cy + dy)
                    if neighbor in pixel_set and neighbor not in visited:
                        visited.add(neighbor)
                        queue.append(neighbor)
                        
        clusters.append(cluster)
        
    return clusters

def process_heatmap(
    file_path: str,
    projection: str = 'equirectangular',
    bounds: dict = None,
    pole: str = 'South',
    lat_limit: float = -80.0,
    lon_meridian: float = 0.0,
    segmentation_method: str = 'hsv',
    downsample_stride: int = 5,
    min_cluster_size: int = 5,
    hsv_params: dict = None,
    rgb_params: dict = None
) -> dict:
    """
    Processes the heatmap (PNG/PDF) and generates lists of coordinates and pins for ice and surface.
    
    :return: Dict containing lists of pinpointed (clustered) locations and downsampled point arrays.
    """
    # 1. Load the image
    img = load_image(file_path)
    W, H = img.size
    
    # 2. Segment colors
    seg_params = hsv_params if segmentation_method == 'hsv' else rgb_params
    if seg_params is None:
        seg_params = {}
        
    primary_pixels, secondary_pixels = segment_pixels(img, method=segmentation_method, **seg_params)
    
    # Helper to map pixel to selenographic coordinates
    def map_pixel(x, y):
        if projection.lower() == 'equirectangular':
            if not bounds:
                # Default bounds for global Moon if none provided
                default_bounds = {'lat_min': -90.0, 'lat_max': 90.0, 'lon_min': -180.0, 'lon_max': 180.0}
                return pixel_to_selenographic_equirectangular(x, y, W, H, default_bounds)
            return pixel_to_selenographic_equirectangular(x, y, W, H, bounds)
        elif projection.lower() == 'polar':
            return pixel_to_selenographic_polar(x, y, W, H, pole, lat_limit, lon_meridian)
        else:
            raise ValueError(f"Unknown projection: {projection}")
    
    # Category labels depend on the segmentation method used
    if segmentation_method == 'intensity':
        primary_label = 'hotspots'    # Bright yellow = high backscatter anomalies (potential ice)
        secondary_label = 'regolith'  # Purple/magenta = standard regolith return
    else:
        primary_label = 'ice'         # Green = volume scattering (ice)
        secondary_label = 'surface'   # Blue = surface/odd scattering
    
    results = {
        primary_label: {'pinpoints': [], 'raw_downsampled': []},
        secondary_label: {'pinpoints': [], 'raw_downsampled': []}
    }
    
    for category, pixels in [(primary_label, primary_pixels), (secondary_label, secondary_pixels)]:
        if not pixels:
            continue
            
        # 3. Cluster coordinates to find "pinpoints" (centroids)
        clusters = find_clusters_bfs(pixels, W, H)
        
        # Filter and summarize clusters
        for idx, cluster in enumerate(clusters):
            if len(cluster) < min_cluster_size:
                continue
                
            # Centroid calculations
            xs = [p[0] for p in cluster]
            ys = [p[1] for p in cluster]
            cx_px = sum(xs) / len(cluster)
            cy_px = sum(ys) / len(cluster)
            
            # Map pixel center to selenographic coordinates
            coords = map_pixel(cx_px, cy_px)
            
            # Generate LunarPIN (without altitude suffix, as visual 2D mapping)
            pin = encode_coordinates(coords['latitude'], coords['longitude'])
            
            results[category]['pinpoints'].append({
                'cluster_id': idx,
                'centroid_x': round(cx_px, 1),
                'centroid_y': round(cy_px, 1),
                'latitude': round(coords['latitude'], 6),
                'longitude': round(coords['longitude'], 6),
                'pin': pin,
                'size_pixels': len(cluster)
            })
            
        # 4. Generate downsampled raw pixels if user needs individual points
        for i, (x, y) in enumerate(pixels):
            if i % downsample_stride == 0:
                coords = map_pixel(x, y)
                pin = encode_coordinates(coords['latitude'], coords['longitude'])
                results[category]['raw_downsampled'].append({
                    'px_x': x,
                    'px_y': y,
                    'latitude': round(coords['latitude'], 6),
                    'longitude': round(coords['longitude'], 6),
                    'pin': pin
                })
                
    return results

def export_to_csv(data: list, output_path: str, fields: list) -> None:
    """
    Helper to write list of dicts to CSV.
    """
    if not data:
        # Create empty file with headers to be consistent
        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(fields)
        return
        
    with open(output_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for row in data:
            writer.writerow(row)
