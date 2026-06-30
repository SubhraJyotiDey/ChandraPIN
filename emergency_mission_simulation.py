# emergency_mission_simulation.py
from lunarpin.central import LunarCentralRegistry
from lunarpin.core_hex import GeodesicHexEngine
from lunarpin.weights import AsymmetricTelemetryFrame
from lunarpin.dtn import DtnSerializer
from lunarpin.interfaces import DualPresentationEngine

# Step 1: Central command maps a coordinate at the South Pole using satellites
central_base = LunarCentralRegistry()
target_pin = GeodesicHexEngine.ForwardProjection(-89.98, 120.0)
central_base.seed_permanent_solar_reach(target_pin, solar_score=0.0) # Confirmed PSR crater

# Step 2: The rover synchronizes with the permanent central data map
rover_solar_cache = central_base.master_solar_map.get(target_pin, 0.0)
rover_frame = AsymmetricTelemetryFrame(target_pin, permanent_solar_score=rover_solar_cache)

# Step 3: Rover drives forward, encounters a steep incline, and updates its local heading difficulty
rover_frame.update_heading_cost(ingress_direction=0, friction_multiplier=5.0)

# Step 4: System packs everything into a space-grade 18-byte packet to send back to base
dtn_packet = DtnSerializer.SerializeFrame(
    target_pin, rover_frame, current_heading=0, tracking_mode="RELATIVE", anchor_id="L12"
)

# Step 5: Astronaut intercepting the packet reads a simplified safety alert on their HUD
suit_visor_view = DualPresentationEngine.FormatHumanHud(target_pin, rover_frame, heading=0)

print("--- LunarPIN Operational Verification ---")
print(f"Generated High-Res Key:  {target_pin}")
print(f"CBOR Packet Stream Hex:  {dtn_packet.hex()}")
print(f"Stream Packet Data Size: {len(dtn_packet)} Bytes")
print(f"Astronaut Display Frame: {suit_visor_view}")
