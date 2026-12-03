# HIM-RAKSHAK: Multi-Source Flash Flood & Slope Stability Early Warning System for Hilly Regions

An end-to-end, hyper-local early warning platform tailored for disaster-vulnerable hill states (Uttarakhand, Himachal Pradesh, Sikkim, Kerala Western Ghats, etc.).

## Key Capabilities
1. **Multi-Source Data Fusion**: Integrates IMD Doppler Weather Radar, INSAT-3D/3DR satellite precipitation, GPM IMERG, real-time IoT river/slope gauges, and 30m Cartosat/Copernicus Digital Elevation Models (DEM).
2. **Physics-Informed AI + Geotechnical Modeling**:
   - **Hydrological Engine**: SCS-CN Runoff & Unit Hydrograph stream routing for peak discharge ($Q_{peak}$) and inundation depth.
   - **Slope Stability Engine**: Infinite Slope Limit Equilibrium with transient pore-water pressure ($F_s < 1.0$).
3. **Hyper-Local Risk Assessment**: 100m micro-grid mapped directly to Village/Ward administrative boundaries.
4. **Actionable Lead Time**: Computes dynamic 30-min to 6-hr evacuation windows based on upstream wave celerity.
5. **OASIS CAP v1.2 & NDMA SACHET Integration**: Geo-fenced cell broadcast, multilingual SMS/IVRS, and autonomous LoRa hill sirens.
6. **Dynamic Evacuation Pathfinder**: Avoids flooded roads and active debris paths to route citizens to high-ground shelters.

## Architecture Directory
- `models/hydrological_model.py`: SCS-CN Catchment Runoff & Stream Hydrograph engine.
- `models/slope_stability.py`: Geotechnical Factor of Safety ($F_s$) calculation.
- `models/risk_fusion_engine.py`: Multi-source data fusion & ward priority scoring.
- `iot/sensor_firmware_sim.py`: Low-power LoRaWAN edge sensor packing & telemetry simulation.
- `src/cap_alert_generator.py`: ITU-T X.1303 / NDMA SACHET CAP v1.2 XML/JSON alert generator.
- `dashboard/`: Full-stack interactive GIS dashboard & real-time simulation sandbox.

## How to Run the Prototype Dashboard
To launch the interactive dashboard:
```powershell
py -m http.server 8080 -d dashboard
```
Then open `http://localhost:8080` in your web browser.
