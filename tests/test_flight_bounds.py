# tests/test_flight_bounds.py
import unittest
import math
import cbor2
from chandrapin.core_hex import GeodesicHexEngine
from chandrapin.weights import AsymmetricTelemetryFrame
from chandrapin.interfaces import DualPresentationEngine
from chandrapin.dtn import DtnSerializer
from chandrapin.datums import CHANDRAPIN_ALPHABET, MOON_EQUATORIAL_RADIUS_METERS, HEX_CELL_SIZE_METERS
import chandrapin


class FlightSoftwareFrameworkChecks(unittest.TestCase):
    def setUp(self):
        self.lat, self.lon = -86.9, 70.0  # Landing Site Ridge coordinates
        self.hex_token = GeodesicHexEngine.ForwardProjection(self.lat, self.lon)

        # Instantiates an emergency PSR canyon vector scenario
        self.telemetry = AsymmetricTelemetryFrame(self.hex_token, permanent_solar_score=0.0)
        self.telemetry.update_heading_cost(ingress_direction=0, friction_multiplier=4.0)  # Slope climb
        self.telemetry.update_heading_cost(ingress_direction=3, friction_multiplier=15.0)  # Cliff hazard

    # ── ORIGINAL CORE TESTS ─────────────────────────────────────────────────────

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
        # Assert packet size: 18-byte CBOR + 1-byte CRC = 19 bytes
        self.assertEqual(len(binary_packet), 19, f"Packet size breach. Size: {len(binary_packet)} bytes.")

    # ── SCIENTIFIC TESTS ────────────────────────────────────────────────────────

    def test_geodetic_bounds_limiting(self):
        """Scientific: Verify engine stability near equatorial boundaries and poles."""
        pole_token = GeodesicHexEngine.ForwardProjection(-90.0, 0.0)
        self.assertTrue(len(pole_token) == 15)

        boundary_token = GeodesicHexEngine.ForwardProjection(-5.0, 120.0)
        self.assertTrue(len(boundary_token) == 15)

    def test_tactical_spatial_resolution(self):
        """Scientific: Assert adjacent Level 12 hex cells produce distinct geocodes."""
        lat1, lon1 = -86.900000, 70.000000
        lat2, lon2 = -86.900060, 70.000000

        token1 = GeodesicHexEngine.ForwardProjection(lat1, lon1)
        token2 = GeodesicHexEngine.ForwardProjection(lat2, lon2)

        self.assertEqual(token1[:7], token2[:7], "Macro-zones misaligned for adjacent coordinates.")
        self.assertNotEqual(token1, token2, "Resolution failing to distinguish sub-meter displacements.")

    def test_phonetic_vulnerability_exclusion(self):
        """Practical: Assert that no invalid/visually confusing symbols are ever generated."""
        sweep_coordinates = [
            (-89.9, 0.0), (-85.0, 45.0), (-78.2, -120.5), (-60.4, 90.0), (-12.0, -10.0)
        ]
        excluded_chars = set("AEIOU01BZ")

        for lat, lon in sweep_coordinates:
            token = GeodesicHexEngine.ForwardProjection(lat, lon).replace("-", "")
            for char in token:
                self.assertNotIn(char, excluded_chars, f"Phonetic breach: Excluded symbol '{char}' found.")
                self.assertIn(char, CHANDRAPIN_ALPHABET, f"Symbol '{char}' not in ChandraPIN alphabet.")

    def test_deserialization_resilience(self):
        """Practical/Embedded: Ensure invalid CBOR packets are caught without crashing."""
        corrupted_payloads = [
            b"",
            b"\x83\x46\x00\x00",
            b"\x99\xff\xff",
        ]
        for bad_data in corrupted_payloads:
            with self.assertRaises((Exception, ValueError, cbor2.CBORDecodeError)):
                cbor2.loads(bad_data)

    def test_reverse_geocoding_precision(self):
        """Scientific: Verify that decoding a geocode yields center coordinates close to the origin."""
        lat_decoded, lon_decoded = GeodesicHexEngine.ReverseProjection(self.hex_token)

        # At Level 12 with hex_size=0.92m, decoded coordinates should be within
        # ~1 meter of original input, which is approx 0.0001 degrees latitude.
        self.assertAlmostEqual(lat_decoded, self.lat, delta=0.0001)
        self.assertAlmostEqual(lon_decoded, self.lon, delta=0.0005)

    def test_hexaxial_adjacency_solver(self):
        """Scientific: Verify that neighbor solver returns exactly 6 adjacent hex keys."""
        neighbors = GeodesicHexEngine.GetNeighbors(self.hex_token)
        self.assertEqual(len(neighbors), 6)

        for n_token in neighbors:
            self.assertEqual(len(n_token), 15)
            self.assertNotEqual(n_token, self.hex_token)

    def test_crc8_corruption_detection(self):
        """Practical: Verify that transmission bit flips are caught by the CRC-8 routine."""
        packet = DtnSerializer.SerializeFrame(
            self.hex_token, self.telemetry, current_heading=0, tracking_mode="RELATIVE", anchor_id="L12"
        )
        payload, ok = DtnSerializer.VerifyAndDeserializeFrame(packet)
        self.assertTrue(ok)
        self.assertEqual(len(payload), 3)

        corrupted_packet = bytearray(packet)
        corrupted_packet[2] ^= 0x01

        corrupted_payload, ok_corrupted = DtnSerializer.VerifyAndDeserializeFrame(bytes(corrupted_packet))
        self.assertFalse(ok_corrupted)
        self.assertEqual(len(corrupted_payload), 0)

    # ── VULNERABILITY FIX VERIFICATION TESTS ─────────────────────────────────────

    def test_crit1_latitude_bounds_rejection(self):
        """CRIT-1: Verify that out-of-range latitudes raise ValueError."""
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(200.0, 70.0)
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(-91.0, 70.0)
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(91.0, 70.0)

        # Confirm positive latitudes now resolve successfully
        token_north = GeodesicHexEngine.ForwardProjection(45.0, 70.0)
        self.assertEqual(len(token_north), 15)

    def test_crit1_longitude_bounds_rejection(self):
        """CRIT-1: Verify that out-of-range longitudes raise ValueError."""
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(-86.9, 181.0)
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(-86.9, -181.0)

    def test_crit2_alphabet_utilization_limit(self):
        """CRIT-2: Verify that geocodes only utilize the first 9 characters of the 16-char alphabet."""
        used_chars = set()
        sweep_coordinates = [
            (-89.9, 0.0), (-85.0, 45.0), (-78.2, -120.5), (-60.4, 90.0),
            (-12.0, -10.0), (-45.0, 0.0), (-30.0, 150.0), (-70.0, -90.0),
            (-50.0, 60.0), (-20.0, -160.0), (-10.0, 30.0), (-80.0, 120.0),
        ]
        for lat, lon in sweep_coordinates:
            token = GeodesicHexEngine.ForwardProjection(lat, lon).replace("-", "")
            used_chars.update(token)

        # The first 9 characters should contain all generated characters
        allowed_subset = set(CHANDRAPIN_ALPHABET[:9])
        for c in used_chars:
            self.assertIn(c, allowed_subset, f"Character '{c}' generated but falls outside the first 9 offset chars.")

    def test_crit3_hex_size_defined_as_constant(self):
        """CRIT-3: Verify hex cell size is a documented constant in datums.py, not a magic number."""
        # HEX_CELL_SIZE_METERS must be importable from datums (not hardcoded in core_hex)
        self.assertIsInstance(HEX_CELL_SIZE_METERS, float)
        self.assertTrue(math.isfinite(HEX_CELL_SIZE_METERS))
        self.assertGreater(HEX_CELL_SIZE_METERS, 0.0)
        # Verify it matches the specification value of 0.92 meters
        self.assertAlmostEqual(HEX_CELL_SIZE_METERS, 0.92, places=2)

    def test_high1_solar_score_bounds(self):
        """HIGH-1: Verify that invalid solar scores are rejected."""
        with self.assertRaises(ValueError):
            AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=-0.1)
        with self.assertRaises(ValueError):
            AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=1.1)
        with self.assertRaises(ValueError):
            AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=float('nan'))
        with self.assertRaises(ValueError):
            AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=float('inf'))

    def test_high1_friction_bounds(self):
        """HIGH-1: Verify that invalid friction multipliers are rejected."""
        frame = AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=0.5)
        with self.assertRaises(ValueError):
            frame.update_heading_cost(0, -1.0)
        with self.assertRaises(ValueError):
            frame.update_heading_cost(0, 16.0)
        with self.assertRaises(ValueError):
            frame.update_heading_cost(0, float('nan'))
        with self.assertRaises(ValueError):
            frame.update_heading_cost(7, 5.0)  # Invalid direction

    def test_high2_solar_getter(self):
        """HIGH-2: Verify public getter works correctly."""
        frame = AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=0.75)
        self.assertEqual(frame.get_solar_reach(), 0.75)

    def test_high3_malformed_token_hud(self):
        """HIGH-3: Verify that malformed tokens raise ValueError in HUD formatter."""
        frame = AsymmetricTelemetryFrame("XXX-XXX-XXX-XXX", permanent_solar_score=0.5)
        with self.assertRaises(ValueError):
            DualPresentationEngine.FormatHumanHud("NOHYPHENS", frame, 0)

    def test_med4_anchor_id_truncation(self):
        """MED-4: Verify that excessively long anchor_ids are truncated."""
        long_anchor = "A" * 1000
        packet = DtnSerializer.SerializeFrame(
            self.hex_token, self.telemetry, current_heading=0,
            tracking_mode="RELATIVE", anchor_id=long_anchor
        )
        # Packet should still be reasonably sized (not megabytes)
        self.assertLess(len(packet), 50, "Anchor ID not truncated — packet too large.")

    def test_low3_version_attribute(self):
        """LOW-3: Verify that __version__ is accessible."""
        self.assertIsNotNone(chandrapin.__version__)
        self.assertRegex(chandrapin.__version__, r"^\d+\.\d+\.\d+$")

    def test_dtn_cbor_schema_validation(self):
        """Verify that VerifyAndDeserializeFrame rejects CBOR packets with invalid structures."""
        # 1. Valid CBOR but invalid list length (e.g. 2 elements instead of 3)
        bad_length_payload = cbor2.dumps([b"\x00" * 6, b"\x0f"])
        bad_len_packet = bad_length_payload + bytes([DtnSerializer.crc8(bad_length_payload)])
        payload, ok = DtnSerializer.VerifyAndDeserializeFrame(bad_len_packet)
        self.assertFalse(ok)

        # 2. Valid CBOR but wrong type in array (e.g. string instead of coordinate bytes)
        bad_type_payload = cbor2.dumps(["NOTBYTES", b"\x0f", "ABS"])
        bad_type_packet = bad_type_payload + bytes([DtnSerializer.crc8(bad_type_payload)])
        payload, ok = DtnSerializer.VerifyAndDeserializeFrame(bad_type_packet)
        self.assertFalse(ok)

    def test_reverse_projection_out_of_bounds(self):
        """Verify that decoding with an invalid reference coordinate raises ValueError."""
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ReverseProjection("222-222-222-222", lat_ref=200.0, lon_ref=0.0)

    def test_get_distance_navigation(self):
        """Verify that GetDistance correctly calculates distance in meters between geocodes."""
        geocode_a = GeodesicHexEngine.ForwardProjection(-86.9, 70.0)  # Landing site
        geocode_b = GeodesicHexEngine.ForwardProjection(-87.15, 72.5) # Traversing slope
        
        distance = GeodesicHexEngine.GetDistance(geocode_a, geocode_b)
        self.assertGreater(distance, 2000.0)  # Distance should be roughly ~2.7 km
        self.assertLess(distance, 4000.0)

    def test_new1_depth_validation(self):
        """NEW-1: Verify that invalid recursion depths raise ValueError."""
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(-86.9, 70.0, depth=0)
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(-86.9, 70.0, depth=-1)
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ForwardProjection(-86.9, 70.0, depth=13)

    def test_new3_heading_validation(self):
        """NEW-3: Verify that invalid heading values raise ValueError in SerializeFrame."""
        with self.assertRaises(ValueError):
            DtnSerializer.SerializeFrame(
                self.hex_token, self.telemetry, current_heading=-1,
                tracking_mode="ABSOLUTE"
            )
        with self.assertRaises(ValueError):
            DtnSerializer.SerializeFrame(
                self.hex_token, self.telemetry, current_heading=6,
                tracking_mode="ABSOLUTE"
            )

    def test_new4_registry_solar_bounds(self):
        """NEW-4: Verify that ChandraCentralRegistry rejects invalid solar scores."""
        from chandrapin.central import ChandraCentralRegistry
        registry = ChandraCentralRegistry()
        with self.assertRaises(ValueError):
            registry.seed_permanent_solar_reach("TEST-PIN", -0.5)
        with self.assertRaises(ValueError):
            registry.seed_permanent_solar_reach("TEST-PIN", 1.5)

    def test_logic2_reserved_char_rejection(self):
        """LOGIC-2: Verify that geocodes containing reserved characters (indices 9-15) are rejected during decoding."""
        # 'T' is at index 15 (reserved)
        with self.assertRaises(ValueError):
            GeodesicHexEngine.ReverseProjection("444-444-444-44T")

    def test_logic3_quantization_rounding(self):
        """LOGIC-3: Verify that telemetry byte compilation rounds values correctly instead of truncating."""
        # 0.99 * 15 = 14.85 -> rounds to 15
        frame = AsymmetricTelemetryFrame(self.hex_token, permanent_solar_score=0.99)
        telemetry_byte = frame.compile_telemetry_byte(current_heading=0)
        self.assertEqual(telemetry_byte & 0x0F, 15)

if __name__ == "__main__":
    unittest.main()
