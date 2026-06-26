import unittest
import math
import tempfile
import os
from PIL import Image
from lunarpin.coordinates import (
    selenographic_to_cartesian,
    cartesian_to_selenographic,
    selenographic_to_topocentric,
    pixel_to_selenographic_equirectangular,
    pixel_to_selenographic_polar
)
from lunarpin.encoding import (
    encode_coordinates,
    decode_pin,
    validate_pin,
    clean_pin
)
from lunarpin.dtn import encode_dtn, decode_dtn
from lunarpin.analyzer import process_heatmap

class TestLunarPIN(unittest.TestCase):
    
    def test_cartesian_transformations(self):
        # 1. Test equator at Prime Meridian: 0N, 0E, altitude 0
        p0 = selenographic_to_cartesian(0.0, 0.0, 0.0)
        self.assertAlmostEqual(p0['x'], 1737400.0)
        self.assertAlmostEqual(p0['y'], 0.0)
        self.assertAlmostEqual(p0['z'], 0.0)
        
        # Test back-conversion
        coord0 = cartesian_to_selenographic(p0['x'], p0['y'], p0['z'])
        self.assertAlmostEqual(coord0['latitude'], 0.0)
        self.assertAlmostEqual(coord0['longitude'], 0.0)
        self.assertAlmostEqual(coord0['altitude'], 0.0)
        
        # 2. Test North Pole: 90N, 0E, altitude 500m
        p_np = selenographic_to_cartesian(90.0, 0.0, 500.0)
        self.assertAlmostEqual(p_np['x'], 0.0)
        self.assertAlmostEqual(p_np['y'], 0.0)
        self.assertAlmostEqual(p_np['z'], 1737900.0)
        
        coord_np = cartesian_to_selenographic(p_np['x'], p_np['y'], p_np['z'])
        self.assertAlmostEqual(coord_np['latitude'], 90.0)
        self.assertAlmostEqual(coord_np['longitude'], 0.0)
        self.assertAlmostEqual(coord_np['altitude'], 500.0)

    def test_topocentric_enu(self):
        # Test offset to the East: from (0N, 0E) to (0N, 0.0001E)
        # For a sphere of radius R = 1737400, 0.0001 deg is (0.0001 * pi / 180) * 1737400 ≈ 3.0323 meters
        origin = {'latitude': 0.0, 'longitude': 0.0, 'altitude': 0.0}
        enu = selenographic_to_topocentric(0.0, 0.0001, origin, 0.0)
        
        self.assertAlmostEqual(enu['east'], 3.03229, places=3)
        self.assertAlmostEqual(enu['north'], 0.0, places=3)
        self.assertAlmostEqual(enu['up'], -0.0000026, places=4)  # small deflection due to curvature

    def test_pin_encoding_decoding(self):
        # Test encode coordinate and decode back to check stability
        lat, lon = -81.2539, 120.4578
        
        pin = encode_coordinates(lat, lon)
        self.assertTrue(validate_pin(pin))
        
        decoded = decode_pin(pin)
        self.assertAlmostEqual(decoded['latitude'], lat, delta=0.0001)
        self.assertAlmostEqual(decoded['longitude'], lon, delta=0.0002)
        self.assertNotIn('altitude', decoded)

    def test_dtn_serialization(self):
        # Test case: LPJ-K8T-P4C3 -> CBOR payload h'45BD9A6FD281'
        pin = "LPJ-K8T-P4C3"
        cbor_bytes = encode_dtn(pin)
        
        # Header byte should be 0x45 (byte string of length 5)
        self.assertEqual(cbor_bytes[0], 0x45)
        
        # Remaining 5 bytes hex string is 'bd9a6fd281'
        expected_hex = "45bd9a6fd281"
        self.assertEqual(cbor_bytes.hex(), expected_hex)
        
        # Test decoding
        decoded_pin = decode_dtn(cbor_bytes)
        self.assertEqual(decoded_pin, "LPJ-K8T-P4C3")

    def test_heatmap_analyzer(self):
        # Generate a small temporary test image (20 x 20 pixels)
        # Background: black
        # One green patch representing ice (pixels (5, 5) to (7, 7))
        # One blue patch representing surface scattering (pixels (12, 12) to (14, 14))
        
        img = Image.new("RGB", (20, 20), (0, 0, 0))
        pixels = img.load()
        
        # Ice (Green: R=0, G=255, B=0)
        for y in range(5, 8):
            for x in range(5, 8):
                pixels[x, y] = (0, 255, 0)
                
        # Surface (Blue: R=0, G=0, B=255)
        for y in range(12, 15):
            for x in range(12, 15):
                pixels[x, y] = (0, 0, 255)
                
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_img_path = os.path.join(tmpdir, "test_heatmap.png")
            img.save(temp_img_path)
            
            # Process using equirectangular projection
            bounds = {'lat_min': -90.0, 'lat_max': 90.0, 'lon_min': -180.0, 'lon_max': 180.0}
            results = process_heatmap(
                temp_img_path,
                projection='equirectangular',
                bounds=bounds,
                segmentation_method='hsv',
                downsample_stride=1,
                min_cluster_size=1
            )
            
            # Check cluster sizes and counts
            self.assertEqual(len(results['ice']['pinpoints']), 1)
            self.assertEqual(len(results['surface']['pinpoints']), 1)
            
            # Check centroid coordinates
            # Green patch was x: [5, 7], y: [5, 7] -> centroid: (6, 6)
            # Blue patch was x: [12, 14], y: [12, 14] -> centroid: (13, 13)
            self.assertEqual(results['ice']['pinpoints'][0]['centroid_x'], 6.0)
            self.assertEqual(results['ice']['pinpoints'][0]['centroid_y'], 6.0)
            self.assertEqual(results['surface']['pinpoints'][0]['centroid_x'], 13.0)
            self.assertEqual(results['surface']['pinpoints'][0]['centroid_y'], 13.0)

if __name__ == "__main__":
    unittest.main()
