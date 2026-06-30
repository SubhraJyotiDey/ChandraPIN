# tests/test_flight_bounds.py
import unittest
from lunarpin.core_hex import GeodesicHexEngine
from lunarpin.weights import AsymmetricTelemetryFrame
from lunarpin.interfaces import DualPresentationEngine
from lunarpin.dtn import DtnSerializer

class FlightSoftwareFrameworkChecks(unittest.TestCase):
    def setUp(self):
        self.lat, self.lon = -89.9, 45.0
        self.hex_token = GeodesicHexEngine.ForwardProjection(self.lat, self.lon)
        
        # Instantiates an emergency PSR canyon vector scenario
        self.telemetry = AsymmetricTelemetryFrame(self.hex_token, permanent_solar_score=0.0)
        self.telemetry.update_heading_cost(ingress_direction=0, friction_multiplier=4.0) # Slope climb
        self.telemetry.update_heading_cost(ingress_direction=3, friction_multiplier=15.0) # Cliff hazard

    def test_engine_determinism(self):
        """Assert that identical coordinates resolve to matching string formats."""
        duplicate_token = GeodesicHexEngine.ForwardProjection(self.lat, self.lon)
        self.assertEqual(self.hex_token, duplicate_token, "Critical Error: Geodetic engine calculation drift.")

    def test_asymmetric_weight_bitmask(self):
        """Verify that direction-dependent weights map into distinct telemetry bit blocks."""
        heading_0_byte = self.telemetry.compile_telemetry_byte(current_heading=0)
        heading_3_byte = self.telemetry.compile_telemetry_byte(current_heading=3)
        
        # Heading 3 must be heavier because of the cliff obstacle injection
        self.assertNotEqual(heading_0_byte, heading_3_byte)
        self.assertEqual(heading_3_byte >> 4, 15, "Friction value bit-shifting mismatch.")

    def test_cbor_payload_footprint(self):
        """Verify that the generated binary packet matches tight space network limits."""
        binary_packet = DtnSerializer.SerializeFrame(
            self.hex_token, self.telemetry, current_heading=0, tracking_mode="RELATIVE", anchor_id="L12"
        )
        # Assert packet size falls perfectly into your target 18-byte profile
        self.assertEqual(len(binary_packet), 18, f"Packet size breach. Size: {len(binary_packet)} bytes.")

if __name__ == "__main__":
    unittest.main()
