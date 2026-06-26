import os
import argparse
import sys
from lunarpin.analyzer import process_heatmap, export_to_csv

def main():
    parser = argparse.ArgumentParser(
        description="LunarPIN Remote Sensing Heatmap Analysis Tool (m-chi Decomposition)."
    )
    
    # Input options
    parser.add_argument("heatmap", help="Path to the heatmap image (PNG, JPG) or PDF file")
    
    # Projection settings
    parser.add_argument(
        "--projection",
        choices=["equirectangular", "polar"],
        default="equirectangular",
        help="Map projection of the heatmap (default: equirectangular)"
    )
    
    # Bounding box for Equirectangular
    parser.add_argument(
        "--bounds",
        type=float,
        nargs=4,
        metavar=("LAT_MIN", "LAT_MAX", "LON_MIN", "LON_MAX"),
        help="Bounding coordinates for Equirectangular projection (e.g. --bounds -90 90 -180 180)"
    )
    
    # Bounding parameters for Polar Stereographic
    parser.add_argument(
        "--pole",
        choices=["North", "South"],
        default="South",
        help="Target pole for Polar Stereographic projection (default: South)"
    )
    parser.add_argument(
        "--lat-limit",
        type=float,
        default=-80.0,
        help="Boundary latitude representing the outer circular limit of the map (default: -80.0)"
    )
    parser.add_argument(
        "--lon-meridian",
        type=float,
        default=0.0,
        help="Central meridian longitude pointing straight up on the map (default: 0.0)"
    )
    
    # Detection settings
    parser.add_argument(
        "--method",
        choices=["hsv", "rgb", "intensity"],
        default="hsv",
        help="Color segregation method: 'hsv' (m-chi RGB green/blue), 'rgb' (channel dominance), 'intensity' (magma/inferno colormap bright/dark) (default: hsv)"
    )
    parser.add_argument(
        "--stride",
        type=int,
        default=5,
        help="Pixel downsampling step size for raw export (default: 5)"
    )
    parser.add_argument(
        "--min-size",
        type=int,
        default=5,
        help="Minimum cluster size in pixels to qualify as a pinpointed feature (default: 5)"
    )
    
    # Output settings
    parser.add_argument(
        "--out-dir",
        default=".",
        help="Directory to save the output CSV files (default: current directory)"
    )
    
    args = parser.parse_args()
    
    # Input checks
    if not os.path.exists(args.heatmap):
        print(f"Error: Heatmap file not found at '{args.heatmap}'", file=sys.stderr)
        sys.exit(1)
        
    bounds_dict = None
    if args.projection == 'equirectangular':
        if args.bounds:
            bounds_dict = {
                'lat_min': args.bounds[0],
                'lat_max': args.bounds[1],
                'lon_min': args.bounds[2],
                'lon_max': args.bounds[3]
            }
        else:
            print("Warning: No bounds specified for Equirectangular projection. Using global bounds: [-90, 90] Latitude, [-180, 180] Longitude.")
            bounds_dict = {
                'lat_min': -90.0,
                'lat_max': 90.0,
                'lon_min': -180.0,
                'lon_max': 180.0
            }
            
    print(f"Processing heatmap: {args.heatmap}...")
    print(f"Using projection: {args.projection.upper()}")
    print(f"Segmentation method: {args.method.upper()}")
    if args.projection == 'equirectangular':
        print(f"Bounds: Lat [{bounds_dict['lat_min']}, {bounds_dict['lat_max']}], Lon [{bounds_dict['lon_min']}, {bounds_dict['lon_max']}]")
    else:
        print(f"Polar Stereographic: {args.pole} Pole, Edge Latitude Limit: {args.lat_limit}, Central Meridian: {args.lon_meridian}")
        
    try:
        results = process_heatmap(
            file_path=args.heatmap,
            projection=args.projection,
            bounds=bounds_dict,
            pole=args.pole,
            lat_limit=args.lat_limit,
            lon_meridian=args.lon_meridian,
            segmentation_method=args.method,
            downsample_stride=args.stride,
            min_cluster_size=args.min_size
        )
    except Exception as e:
        print(f"Error processing heatmap: {e}", file=sys.stderr)
        sys.exit(1)
        
    # Ensure output directory exists
    os.makedirs(args.out_dir, exist_ok=True)
    
    # CSV file fields
    pinpoint_fields = ['cluster_id', 'centroid_x', 'centroid_y', 'pin', 'size_pixels']
    raw_fields = ['px_x', 'px_y', 'pin']
    
    # Dynamically export CSVs for each category found in results
    print("\nProcessing complete! Output files generated successfully:")
    for category, data in results.items():
        pinpoint_path = os.path.join(args.out_dir, f"lunar_{category}_locations.csv")
        raw_path = os.path.join(args.out_dir, f"lunar_{category}_locations_raw.csv")
        
        export_to_csv(data['pinpoints'], pinpoint_path, pinpoint_fields)
        export_to_csv(data['raw_downsampled'], raw_path, raw_fields)
        
        pinpoint_cnt = len(data['pinpoints'])
        raw_cnt = len(data['raw_downsampled'])
        
        print(f"  [{category.upper()}]")
        print(f"    Pinpoint Locations (CSV): {pinpoint_path} ({pinpoint_cnt} clusters)")
        print(f"    Raw Pixels (CSV):         {raw_path} ({raw_cnt} coordinates)")

if __name__ == "__main__":
    main()
