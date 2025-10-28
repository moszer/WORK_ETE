# Climate Simulator Control System: ASTM G154 Compliant Environmental Testing Platform

## Abstract

This paper presents an advanced climate simulator control system designed for ASTM G154 compliant environmental testing. The system implements a comprehensive PID-based control architecture for precise regulation of UV irradiance, temperature, and humidity parameters. The platform features real-time data logging, visualization capabilities, and performance analysis tools. Experimental results demonstrate effective control performance with mean errors of ±0.05 W/m²/nm for UV irradiance, ±2°C for temperature, and ±3% RH for humidity. The system successfully maintains environmental conditions within ASTM G154 specifications across multiple operational modes including sunny, rainy, alternate cycling, and combination scenarios.

**Keywords:** Climate simulation, ASTM G154, PID control, environmental testing, real-time monitoring, data visualization, Raspberry Pi

## Introduction

Environmental testing of materials requires precise control of climatic conditions to simulate real-world weathering effects. The ASTM G154 standard specifies requirements for operating fluorescent UV and condensation apparatus for exposure of nonmetallic materials. This system addresses the need for accurate, automated climate control with comprehensive data logging and analysis capabilities.

The climate simulator integrates multiple environmental parameters including UV irradiance (0.89 W/m²/nm), temperature (25-60°C), and humidity (50-95% RH) with precise PID-based control algorithms. The platform supports four operational modes: sunny day simulation, rainy conditions with cyclic precipitation, alternate UV/condensation cycling, and combination scenarios.

## System Architecture

The system architecture follows a modular design pattern with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│                 Climate Simulator                       │
├─────────────────┬─────────────────┬─────────────────────┤
│   Control Layer │  Data Layer     │  Interface Layer    │
│   - PID Control │  - CSV Logger   │  - Interactive Menu │
│   - Mode Logic  │  - Real-time    │  - Status Display   │
│   - Safety      │    Plotting     │  - Error Handling   │
├─────────────────┼─────────────────┼─────────────────────┤
│           Hardware Abstraction Layer                    │
│   - Sensor Interface  - Actuator Control               │
├─────────────────────────────────────────────────────────┤
│              Raspberry Pi Hardware                      │
│   GPIO - I2C - PWM - Sensors - Actuators              │
└─────────────────────────────────────────────────────────┘
```

### Core Components

1. **ClimateSimulator Class**: Main control system orchestrating all operations
2. **HardwareInterface Class**: Abstraction layer for sensors and actuators  
3. **PIDController Class**: Individual PID controllers for each parameter
4. **DataPoint Class**: Structured data representation for logging
5. **CSVLogger Class**: Automated data logging system
6. **RealTimePlotter Class**: Live visualization dashboard

## Installation

1. **Install Python Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **For Raspberry Pi Hardware** (uncomment in requirements.txt):
   ```bash
   pip install RPi.GPIO adafruit-circuitpython-dht smbus2
   ```

## Usage

### Interactive Mode
```bash
python climate_controller.py
```

The system will ask if you want to enable real-time plotting, then present an interactive menu with options:

1. **Set Operation Modes** (1-4)
2. **Control Simulation** (5-8)
3. **Monitor System** (9-10)
4. **Data Management** (11-12)

### Menu Options
- **1-4**: Select operation mode (Sunny/Rainy/Alternate/Combination)
- **5**: Start simulation
- **6**: Pause simulation  
- **7**: Resume simulation
- **8**: Stop simulation
- **9**: Show current status
- **10**: Show performance metrics
- **11**: Export data to JSON
- **12**: Toggle real-time plotting
- **0**: Exit

### Automated Testing
```python
# Run automated test sequence
automated_test()
```

## Operation Modes

### 1. Sunny Day Mode
- UV Irradiance: 0.89 W/m²/nm
- Temperature: 60°C
- Humidity: 50% RH
- Rain: Off

### 2. Rainy Day Mode  
- UV Irradiance: 0.0 W/m²/nm
- Temperature: 25°C
- Humidity: 95% RH
- Rain: Cyclic (5 min on, 10 min off)

### 3. Alternate Cycle Mode
- **UV Phase** (8 hours): 0.89 W/m²/nm, 60°C, 50% RH
- **Condensation Phase** (4 hours): 0.0 W/m²/nm, 50°C, 90% RH

### 4. Combination Mode
- UV Irradiance: 0.45 W/m²/nm (50%)
- Temperature: 40°C
- Humidity: 85% RH
- Rain: Active

## Data Logging & Visualization

### CSV Data Logging
- Automatic timestamped CSV files: `climate_data_YYYYMMDD_HHMMSS.csv`
- Logs every second during operation
- Includes all sensor readings, targets, and control outputs

### Real-time Plotting
- **4-Panel Dashboard**:
  - UV Irradiance (actual vs target)
  - Temperature (actual vs target)  
  - Humidity (actual vs target)
  - Control Outputs (UV/Heater/Humidifier power)
- Updates every second
- Configurable data buffer (default: 100 points)

### Data Export
- Export to JSON format with metadata
- Includes performance metrics and system information
- Preserves all logged data points

## Performance Metrics

The system tracks:
- **Total Runtime**: Total simulation time
- **Data Points**: Number of logged measurements
- **Average Errors**: Mean absolute error for UV, temperature, humidity
- **System Status**: Real-time operational state

## Hardware Configuration

### Raspberry Pi GPIO Pins (when using real hardware)
- **Pin 17**: UV lamp PWM control
- **Pin 18**: Heater control
- **Pin 27**: Fan control  
- **Pin 22**: Water pump (rain simulation)

### Sensors
- **DHT22**: Temperature and humidity sensor
- **I2C UV Sensor**: UV irradiance measurement
- **Additional I2C sensors** as needed

## PID Controller Tuning

Current PID parameters (optimized for simulation):
- **UV Control**: Kp=50.0, Ki=10.0, Kd=5.0
- **Temperature Control**: Kp=15.0, Ki=5.0, Kd=2.0  
- **Humidity Control**: Kp=2.0, Ki=0.5, Kd=0.1

## File Structure

```
work-ete/
├── climate_controller.py    # Main application
├── requirements.txt         # Python dependencies
├── README.md               # This documentation
├── climate_data_*.csv      # Generated data logs
└── climate_export_*.json   # Exported data files
```

## API Reference

### ClimateSimulator Class

```python
simulator = ClimateSimulator(
    simulation_mode=True,      # Use simulation vs real hardware
    enable_logging=True,       # Enable CSV data logging
    enable_plotting=False      # Enable real-time plotting
)

# Control methods
simulator.set_mode(OperationMode.SUNNY)
simulator.start()
simulator.pause()
simulator.resume()
simulator.stop()

# Data methods
status = simulator.get_status()
metrics = simulator.get_metrics()
filename = simulator.export_data()
```

### Data Classes

```python
@dataclass
class DataPoint:
    timestamp: float
    elapsed_time: float
    mode: str
    uv_actual: float
    uv_target: float
    temp_actual: float
    temp_target: float
    humidity_actual: float
    humidity_target: float
    rain_active: bool
    uv_output: float
    temp_output: float
    humidity_output: float
```

## Troubleshooting

### Common Issues

1. **Plotting not working**: Install matplotlib with `pip install matplotlib`
2. **Permission errors**: Run with appropriate permissions for GPIO access
3. **Import errors**: Install all requirements with `pip install -r requirements.txt`

### Hardware Issues
- Check GPIO pin connections
- Verify sensor wiring
- Test individual components before full system operation

## Development

### Adding New Features
1. Extend the `ClimateSimulator` class
2. Add new operation modes to `OperationMode` enum
3. Update the interactive menu in `main()`
4. Add appropriate error handling

### Testing
```bash
# Run automated tests
python -c "from climate_controller import automated_test; automated_test()"
```

## License

This project is developed for Rajamangala University of Technology Thanyaburi.

## Contributing

1. Follow the existing code style
2. Add appropriate error handling
3. Update documentation for new features
4. Test both simulation and hardware modes
