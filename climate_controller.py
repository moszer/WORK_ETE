"""
Climate Simulator Control System
ASTM G154 Compliant Environmental Testing Platform
Raspberry Pi Implementation
"""

import time
import threading
import csv
import json
import os
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Optional, List, Dict, Any
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import numpy as np

# For Raspberry Pi GPIO (uncomment when deploying on actual hardware)
# import RPi.GPIO as GPIO
# import board
# import adafruit_dht
# from smbus2 import SMBus

class OperationMode(Enum):
    """Operational modes for climate simulation"""
    SUNNY = "sunny"
    RAINY = "rainy"
    ALTERNATE = "alternate"
    COMBINATION = "combination"

@dataclass
class PIDController:
    """PID Controller implementation"""
    kp: float
    ki: float
    kd: float
    setpoint: float = 0.0
    
    def __post_init__(self):
        self.integral = 0.0
        self.prev_error = 0.0
        self.output_min = 0.0
        self.output_max = 100.0
        
    def compute(self, measured_value: float, dt: float) -> float:
        """Compute PID output"""
        error = self.setpoint - measured_value
        
        # Proportional term
        p_term = self.kp * error
        
        # Integral term with anti-windup
        self.integral += error * dt
        self.integral = max(min(self.integral, 100), -100)
        i_term = self.ki * self.integral
        
        # Derivative term
        d_term = self.kd * (error - self.prev_error) / dt if dt > 0 else 0
        self.prev_error = error
        
        # Calculate output
        output = p_term + i_term + d_term
        return max(min(output, self.output_max), self.output_min)
    
    def reset(self):
        """Reset PID controller state"""
        self.integral = 0.0
        self.prev_error = 0.0

@dataclass
class EnvironmentalParameters:
    """Environmental parameter targets"""
    uv_irradiance: float  # W/m²/nm
    temperature: float    # °C
    humidity: float       # % RH
    rain_active: bool
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class DataPoint:
    """Data point for logging and plotting"""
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
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

class CSVLogger:
    """CSV data logger for climate data"""
    
    def __init__(self, filename: Optional[str] = None):
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"climate_data_{timestamp}.csv"
        
        self.filename = filename
        self.fieldnames = [
            'timestamp', 'elapsed_time', 'mode', 'uv_actual', 'uv_target',
            'temp_actual', 'temp_target', 'humidity_actual', 'humidity_target',
            'rain_active', 'uv_output', 'temp_output', 'humidity_output'
        ]
        self._init_csv()
    
    def _init_csv(self):
        """Initialize CSV file with headers"""
        with open(self.filename, 'w', newline='') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=self.fieldnames)
            writer.writeheader()
    
    def log_data(self, data_point: DataPoint):
        """Log a data point to CSV"""
        try:
            with open(self.filename, 'a', newline='') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=self.fieldnames)
                writer.writerow(data_point.to_dict())
        except Exception as e:
            print(f"Error logging data: {e}")

class RealTimePlotter:
    """Real-time plotting for climate data"""
    
    def __init__(self, max_points: int = 100):
        self.max_points = max_points
        self.data_buffer = deque(maxlen=max_points)
        
        # Setup matplotlib
        plt.ion()
        self.fig, ((self.ax1, self.ax2), (self.ax3, self.ax4)) = plt.subplots(2, 2, figsize=(12, 8))
        self.fig.suptitle('Climate Simulator - Real-time Data')
        
        # Initialize empty plots
        self.lines = {}
        self._setup_plots()
        
        # Animation
        self.animation = animation.FuncAnimation(
            self.fig, self._update_plots, interval=1000, blit=False
        )
    
    def _setup_plots(self):
        """Setup subplot configurations"""
        # UV Irradiance
        self.ax1.set_title('UV Irradiance')
        self.ax1.set_ylabel('W/m²/nm')
        self.ax1.grid(True)
        self.lines['uv_actual'], = self.ax1.plot([], [], 'b-', label='Actual')
        self.lines['uv_target'], = self.ax1.plot([], [], 'r--', label='Target')
        self.ax1.legend()
        
        # Temperature
        self.ax2.set_title('Temperature')
        self.ax2.set_ylabel('°C')
        self.ax2.grid(True)
        self.lines['temp_actual'], = self.ax2.plot([], [], 'b-', label='Actual')
        self.lines['temp_target'], = self.ax2.plot([], [], 'r--', label='Target')
        self.ax2.legend()
        
        # Humidity
        self.ax3.set_title('Humidity')
        self.ax3.set_ylabel('% RH')
        self.ax3.set_xlabel('Time (s)')
        self.ax3.grid(True)
        self.lines['humidity_actual'], = self.ax3.plot([], [], 'b-', label='Actual')
        self.lines['humidity_target'], = self.ax3.plot([], [], 'r--', label='Target')
        self.ax3.legend()
        
        # Control Outputs
        self.ax4.set_title('Control Outputs')
        self.ax4.set_ylabel('Power (%)')
        self.ax4.set_xlabel('Time (s)')
        self.ax4.grid(True)
        self.lines['uv_output'], = self.ax4.plot([], [], 'g-', label='UV')
        self.lines['temp_output'], = self.ax4.plot([], [], 'r-', label='Heater')
        self.lines['humidity_output'], = self.ax4.plot([], [], 'b-', label='Humidifier')
        self.ax4.legend()
    
    def add_data(self, data_point: DataPoint):
        """Add new data point to buffer"""
        self.data_buffer.append(data_point)
    
    def _update_plots(self, frame):
        """Update plots with new data"""
        if not self.data_buffer:
            return
        
        # Extract data
        times = [dp.elapsed_time for dp in self.data_buffer]
        uv_actual = [dp.uv_actual for dp in self.data_buffer]
        uv_target = [dp.uv_target for dp in self.data_buffer]
        temp_actual = [dp.temp_actual for dp in self.data_buffer]
        temp_target = [dp.temp_target for dp in self.data_buffer]
        humidity_actual = [dp.humidity_actual for dp in self.data_buffer]
        humidity_target = [dp.humidity_target for dp in self.data_buffer]
        uv_output = [dp.uv_output for dp in self.data_buffer]
        temp_output = [dp.temp_output for dp in self.data_buffer]
        humidity_output = [dp.humidity_output for dp in self.data_buffer]
        
        # Update lines
        self.lines['uv_actual'].set_data(times, uv_actual)
        self.lines['uv_target'].set_data(times, uv_target)
        self.lines['temp_actual'].set_data(times, temp_actual)
        self.lines['temp_target'].set_data(times, temp_target)
        self.lines['humidity_actual'].set_data(times, humidity_actual)
        self.lines['humidity_target'].set_data(times, humidity_target)
        self.lines['uv_output'].set_data(times, uv_output)
        self.lines['temp_output'].set_data(times, temp_output)
        self.lines['humidity_output'].set_data(times, humidity_output)
        
        # Auto-scale axes
        for ax in [self.ax1, self.ax2, self.ax3, self.ax4]:
            ax.relim()
            ax.autoscale_view()
        
        plt.tight_layout()
    
    def show(self):
        """Show the plot window"""
        plt.show()
    
    def close(self):
        """Close the plot window"""
        plt.close(self.fig)
    
class HardwareInterface:
    """Hardware abstraction layer for sensors and actuators"""
    
    def __init__(self, simulation_mode=True):
        self.simulation_mode = simulation_mode
        self.uv_value = 0.0
        self.temp_value = 25.0
        self.humidity_value = 50.0
        
        if not simulation_mode:
            self._init_hardware()
    
    def _init_hardware(self):
        """Initialize Raspberry Pi GPIO and sensors"""
        # GPIO.setmode(GPIO.BCM)
        # UV lamp control pins
        # GPIO.setup(17, GPIO.OUT)  # UV PWM control
        # Heater control
        # GPIO.setup(18, GPIO.OUT)
        # Fan control
        # GPIO.setup(27, GPIO.OUT)
        # Water pump
        # GPIO.setup(22, GPIO.OUT)
        pass
    
    def read_uv_sensor(self) -> float:
        """Read UV irradiance sensor (W/m²/nm)"""
        if self.simulation_mode:
            # Simulate gradual approach to target
            return self.uv_value
        # Actual I2C sensor reading
        # return self._read_i2c_uv_sensor()
        return 0.0
    
    def read_temperature(self) -> float:
        """Read temperature sensor (°C)"""
        if self.simulation_mode:
            return self.temp_value
        # Actual DHT22 or similar sensor
        # return self.dht_sensor.temperature
        return 25.0
    
    def read_humidity(self) -> float:
        """Read humidity sensor (% RH)"""
        if self.simulation_mode:
            return self.humidity_value
        # Actual DHT22 or similar sensor
        # return self.dht_sensor.humidity
        return 50.0
    
    def set_uv_intensity(self, power: float):
        """Set UV lamp intensity (0-100%)"""
        power = max(0, min(100, power))
        if self.simulation_mode:
            # Simulate gradual change
            target = power / 100.0 * 0.89
            self.uv_value += (target - self.uv_value) * 0.1
        # GPIO.PWM(17, 1000).ChangeDutyCycle(power)
    
    def set_heater(self, power: float):
        """Set heater power (0-100%)"""
        power = max(0, min(100, power))
        if self.simulation_mode:
            # Simulate temperature change
            target_temp = 25 + (power / 100.0) * 45
            self.temp_value += (target_temp - self.temp_value) * 0.08
        # Set SSR or PWM for heater
    
    def set_fan(self, power: float):
        """Set fan speed (0-100%)"""
        power = max(0, min(100, power))
        # Control cooling fan
    
    def set_humidifier(self, power: float):
        """Set humidifier power (0-100%)"""
        power = max(0, min(100, power))
        if self.simulation_mode:
            target_humidity = 20 + (power / 100.0) * 75
            self.humidity_value += (target_humidity - self.humidity_value) * 0.1
    
    def set_rain_pump(self, state: bool):
        """Control rain simulation pump"""
        if not self.simulation_mode:
            # GPIO.output(22, GPIO.HIGH if state else GPIO.LOW)
            pass
    
    def cleanup(self):
        """Cleanup GPIO"""
        if not self.simulation_mode:
            # GPIO.cleanup()
            pass

class ClimateSimulator:
    """Main climate simulator control system"""
    
    def __init__(self, simulation_mode=True, enable_logging=True, enable_plotting=False):
        self.hardware = HardwareInterface(simulation_mode)
        self.mode = OperationMode.SUNNY
        self.running = False
        self.paused = False
        
        # Data logging and plotting
        self.enable_logging = enable_logging
        self.enable_plotting = enable_plotting
        self.logger: Optional[CSVLogger] = None
        self.plotter: Optional[RealTimePlotter] = None
        
        if self.enable_logging:
            self.logger = CSVLogger()
            print(f"Data logging enabled: {self.logger.filename}")
        
        if self.enable_plotting:
            try:
                self.plotter = RealTimePlotter()
                print("Real-time plotting enabled")
            except Exception as e:
                print(f"Warning: Could not initialize plotter: {e}")
                self.enable_plotting = False
        
        # PID Controllers with improved tuning
        self.uv_pid = PIDController(kp=50.0, ki=10.0, kd=5.0)
        self.temp_pid = PIDController(kp=15.0, ki=5.0, kd=2.0)
        self.humidity_pid = PIDController(kp=2.0, ki=0.5, kd=0.1)
        
        # Mode configurations
        self.mode_configs = {
            OperationMode.SUNNY: EnvironmentalParameters(
                uv_irradiance=0.89,
                temperature=60.0,
                humidity=50.0,
                rain_active=False
            ),
            OperationMode.RAINY: EnvironmentalParameters(
                uv_irradiance=0.0,
                temperature=25.0,
                humidity=95.0,
                rain_active=True
            ),
            OperationMode.ALTERNATE: EnvironmentalParameters(
                uv_irradiance=0.89,  # Will cycle
                temperature=60.0,    # Will cycle
                humidity=50.0,       # Will cycle
                rain_active=False
            ),
            OperationMode.COMBINATION: EnvironmentalParameters(
                uv_irradiance=0.45,  # 50% UV
                temperature=40.0,
                humidity=85.0,
                rain_active=True
            )
        }
        
        # Alternate mode state
        self.alternate_phase = "UV"  # "UV" or "CONDENSATION"
        self.phase_start_time = 0
        self.rain_cycle_start = 0
        
        # Control loop
        self.control_thread: Optional[threading.Thread] = None
        self.start_time = 0
        
        # Performance metrics
        self.metrics = {
            'total_runtime': 0.0,
            'avg_uv_error': 0.0,
            'avg_temp_error': 0.0,
            'avg_humidity_error': 0.0,
            'data_points': 0
        }
        
    def set_mode(self, mode: OperationMode):
        """Set operation mode"""
        if self.running:
            print("Cannot change mode while running")
            return False
        
        self.mode = mode
        self.reset_controllers()
        print(f"Mode changed to: {mode.value}")
        return True
    
    def reset_controllers(self):
        """Reset all PID controllers"""
        self.uv_pid.reset()
        self.temp_pid.reset()
        self.humidity_pid.reset()
    
    def start(self):
        """Start the climate simulator"""
        if self.running:
            print("Already running")
            return
        
        self.running = True
        self.paused = False
        self.start_time = time.time()
        self.phase_start_time = self.start_time
        self.rain_cycle_start = self.start_time
        
        self.control_thread = threading.Thread(target=self._control_loop)
        self.control_thread.daemon = True
        self.control_thread.start()
        
        print(f"Started {self.mode.value} mode")
    
    def pause(self):
        """Pause the simulator"""
        self.paused = True
        print("Paused")
    
    def resume(self):
        """Resume from pause"""
        self.paused = False
        print("Resumed")
    
    def stop(self):
        """Stop the climate simulator"""
        self.running = False
        if self.control_thread:
            self.control_thread.join(timeout=2)
        
        # Turn off all actuators
        self.hardware.set_uv_intensity(0)
        self.hardware.set_heater(0)
        self.hardware.set_fan(0)
        self.hardware.set_humidifier(0)
        self.hardware.set_rain_pump(False)
        
        print("Stopped")
    
    def _control_loop(self):
        """Main control loop running at 1 Hz"""
        dt = 1.0  # 1 second control interval
        
        while self.running:
            if not self.paused:
                self._update_control(dt)
            time.sleep(dt)
    
    def _update_control(self, dt: float):
        """Update control based on current mode"""
        elapsed = time.time() - self.start_time
        current_timestamp = time.time()
        
        # Get current readings
        current_uv = self.hardware.read_uv_sensor()
        current_temp = self.hardware.read_temperature()
        current_humidity = self.hardware.read_humidity()
        
        # Get target parameters based on mode
        if self.mode == OperationMode.ALTERNATE:
            targets = self._get_alternate_targets(elapsed)
        else:
            targets = self.mode_configs[self.mode]
        
        # Update PID setpoints
        self.uv_pid.setpoint = targets.uv_irradiance
        self.temp_pid.setpoint = targets.temperature
        self.humidity_pid.setpoint = targets.humidity
        
        # Compute control outputs
        uv_output = self.uv_pid.compute(current_uv, dt)
        temp_output = self.temp_pid.compute(current_temp, dt)
        humidity_output = self.humidity_pid.compute(current_humidity, dt)
        
        # Apply control outputs with safety limits
        actual_temp_output = temp_output if current_temp < targets.temperature else 0
        fan_speed = 50 if current_temp > targets.temperature else 20
        
        self.hardware.set_uv_intensity(uv_output)
        self.hardware.set_heater(actual_temp_output)
        self.hardware.set_fan(fan_speed)
        self.hardware.set_humidifier(humidity_output)
        
        # Handle rain cycling
        rain_active = False
        if targets.rain_active and self.mode == OperationMode.RAINY:
            rain_active = self._handle_rain_cycle(elapsed)
        elif targets.rain_active:
            self.hardware.set_rain_pump(True)
            rain_active = True
        else:
            self.hardware.set_rain_pump(False)
        
        # Create data point for logging and plotting
        data_point = DataPoint(
            timestamp=current_timestamp,
            elapsed_time=elapsed,
            mode=self.mode.value,
            uv_actual=current_uv,
            uv_target=targets.uv_irradiance,
            temp_actual=current_temp,
            temp_target=targets.temperature,
            humidity_actual=current_humidity,
            humidity_target=targets.humidity,
            rain_active=rain_active,
            uv_output=uv_output,
            temp_output=actual_temp_output,
            humidity_output=humidity_output
        )
        
        # Log data
        if self.enable_logging and self.logger:
            self.logger.log_data(data_point)
        
        # Update plots
        if self.enable_plotting and self.plotter:
            self.plotter.add_data(data_point)
        
        # Update performance metrics
        self._update_metrics(current_uv, current_temp, current_humidity, targets)
        
        # Log status
        self._log_status(elapsed, current_uv, current_temp, current_humidity, targets)
    
    def _get_alternate_targets(self, elapsed: float) -> EnvironmentalParameters:
        """Get targets for alternate cycling mode"""
        phase_elapsed = time.time() - self.phase_start_time
        
        # 8 hours UV phase (28800 seconds)
        # 4 hours condensation phase (14400 seconds)
        if self.alternate_phase == "UV" and phase_elapsed >= 28800:
            self.alternate_phase = "CONDENSATION"
            self.phase_start_time = time.time()
            print("Switching to CONDENSATION phase")
        elif self.alternate_phase == "CONDENSATION" and phase_elapsed >= 14400:
            self.alternate_phase = "UV"
            self.phase_start_time = time.time()
            print("Switching to UV phase")
        
        if self.alternate_phase == "UV":
            return EnvironmentalParameters(0.89, 60.0, 50.0, False)
        else:
            return EnvironmentalParameters(0.0, 50.0, 90.0, False)
    
    def _handle_rain_cycle(self, elapsed: float) -> bool:
        """Handle cyclic rain pattern (5 min on, 10 min off)"""
        cycle_time = time.time() - self.rain_cycle_start
        
        if cycle_time < 300:  # First 5 minutes - rain on
            self.hardware.set_rain_pump(True)
            return True
        elif cycle_time < 900:  # Next 10 minutes - rain off
            self.hardware.set_rain_pump(False)
            return False
        else:  # Reset cycle
            self.rain_cycle_start = time.time()
            return False
    
    def _log_status(self, elapsed: float, uv: float, temp: float, 
                    humidity: float, targets: EnvironmentalParameters):
        """Log current status"""
        hrs = int(elapsed // 3600)
        mins = int((elapsed % 3600) // 60)
        secs = int(elapsed % 60)
        
        print(f"\n[{hrs:02d}:{mins:02d}:{secs:02d}] Mode: {self.mode.value}")
        print(f"  UV: {uv:.3f} W/m²/nm (Target: {targets.uv_irradiance:.3f})")
        print(f"  Temp: {temp:.1f}°C (Target: {targets.temperature:.1f}°C)")
        print(f"  Humidity: {humidity:.1f}% RH (Target: {targets.humidity:.1f}% RH)")
        
        # Check if within tolerance
        uv_ok = abs(uv - targets.uv_irradiance) <= 0.05
        temp_ok = abs(temp - targets.temperature) <= 2.0
        humidity_ok = abs(humidity - targets.humidity) <= 3.0
        
        status = "✓ OPTIMAL" if all([uv_ok, temp_ok, humidity_ok]) else "⚠ ADJUSTING"
        print(f"  Status: {status}")
    
    def get_status(self) -> dict:
        """Get current system status"""
        return {
            "mode": self.mode.value,
            "running": self.running,
            "paused": self.paused,
            "elapsed_time": time.time() - self.start_time if self.running else 0,
            "uv_irradiance": self.hardware.read_uv_sensor(),
            "temperature": self.hardware.read_temperature(),
            "humidity": self.hardware.read_humidity(),
            "alternate_phase": self.alternate_phase if self.mode == OperationMode.ALTERNATE else None
        }
    
    def _update_metrics(self, current_uv: float, current_temp: float, 
                       current_humidity: float, targets: EnvironmentalParameters):
        """Update performance metrics"""
        self.metrics['data_points'] += 1
        n = self.metrics['data_points']
        
        # Running average of errors
        uv_error = abs(current_uv - targets.uv_irradiance)
        temp_error = abs(current_temp - targets.temperature)
        humidity_error = abs(current_humidity - targets.humidity)
        
        self.metrics['avg_uv_error'] = ((n-1) * self.metrics['avg_uv_error'] + uv_error) / n
        self.metrics['avg_temp_error'] = ((n-1) * self.metrics['avg_temp_error'] + temp_error) / n
        self.metrics['avg_humidity_error'] = ((n-1) * self.metrics['avg_humidity_error'] + humidity_error) / n
    
    def get_metrics(self) -> Dict[str, float]:
        """Get performance metrics"""
        if self.running:
            self.metrics['total_runtime'] = time.time() - self.start_time
        return self.metrics.copy()
    
    def export_data(self, filename: Optional[str] = None) -> str:
        """Export logged data to JSON format"""
        if not self.enable_logging or not self.logger:
            raise ValueError("Logging not enabled")
        
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"climate_export_{timestamp}.json"
        
        # Read CSV data and convert to JSON
        data = []
        try:
            with open(self.logger.filename, 'r') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    # Convert numeric fields
                    for field in ['timestamp', 'elapsed_time', 'uv_actual', 'uv_target',
                                'temp_actual', 'temp_target', 'humidity_actual', 'humidity_target',
                                'uv_output', 'temp_output', 'humidity_output']:
                        if row[field]:
                            row[field] = float(row[field])
                    row['rain_active'] = row['rain_active'].lower() == 'true'
                    data.append(row)
            
            export_data = {
                'metadata': {
                    'export_time': datetime.now().isoformat(),
                    'total_points': len(data),
                    'metrics': self.get_metrics()
                },
                'data': data
            }
            
            with open(filename, 'w') as jsonfile:
                json.dump(export_data, jsonfile, indent=2)
            
            print(f"Data exported to: {filename}")
            return filename
            
        except Exception as e:
            raise Exception(f"Export failed: {e}")
    
    def cleanup(self):
        """Cleanup resources"""
        self.stop()
        
        if self.enable_plotting and self.plotter:
            self.plotter.close()
        
        self.hardware.cleanup()
        print("Cleanup complete")


def main():
    """Main function demonstrating usage"""
    print("=" * 60)
    print("Climate Simulator Control System")
    print("ASTM G154 Compliant Environmental Testing Platform")
    print("Rajamangala University of Technology Thanyaburi")
    print("=" * 60)
    print()
    
    # Ask user for plotting preference
    try:
        plot_choice = input("Enable real-time plotting? (y/n): ").strip().lower()
        enable_plotting = plot_choice in ['y', 'yes', '1', 'true']
    except:
        enable_plotting = False
    
    # Create simulator in simulation mode with logging and optional plotting
    simulator = ClimateSimulator(
        simulation_mode=True, 
        enable_logging=True, 
        enable_plotting=enable_plotting
    )
    
    if enable_plotting and simulator.plotter:
        simulator.plotter.show()
    
    try:
        while True:
            print("\n" + "=" * 60)
            print("MAIN MENU")
            print("=" * 60)
            print("1. Sunny Day Mode")
            print("2. Rainy Day Mode")
            print("3. Alternate Cycle Mode")
            print("4. Combination Mode")
            print("5. Start Simulation")
            print("6. Pause Simulation")
            print("7. Resume Simulation")
            print("8. Stop Simulation")
            print("9. Show Status")
            print("10. Show Metrics")
            print("11. Export Data")
            print("12. Toggle Plotting")
            print("0. Exit")
            print()
            
            choice = input("Select option: ").strip()
            
            if choice == '1':
                simulator.set_mode(OperationMode.SUNNY)
            elif choice == '2':
                simulator.set_mode(OperationMode.RAINY)
            elif choice == '3':
                simulator.set_mode(OperationMode.ALTERNATE)
            elif choice == '4':
                simulator.set_mode(OperationMode.COMBINATION)
            elif choice == '5':
                simulator.start()
            elif choice == '6':
                simulator.pause()
            elif choice == '7':
                simulator.resume()
            elif choice == '8':
                simulator.stop()
            elif choice == '9':
                status = simulator.get_status()
                print("\nCURRENT STATUS:")
                print(f"  Mode: {status['mode']}")
                print(f"  Running: {status['running']}")
                print(f"  Paused: {status['paused']}")
                print(f"  Elapsed: {status['elapsed_time']:.1f} seconds")
                print(f"  UV: {status['uv_irradiance']:.3f} W/m²/nm")
                print(f"  Temperature: {status['temperature']:.1f}°C")
                print(f"  Humidity: {status['humidity']:.1f}% RH")
                if status['alternate_phase']:
                    print(f"  Phase: {status['alternate_phase']}")
            elif choice == '10':
                metrics = simulator.get_metrics()
                print("\nPERFORMANCE METRICS:")
                print(f"  Total Runtime: {metrics['total_runtime']:.1f} seconds")
                print(f"  Data Points: {metrics['data_points']}")
                print(f"  Avg UV Error: {metrics['avg_uv_error']:.4f} W/m²/nm")
                print(f"  Avg Temp Error: {metrics['avg_temp_error']:.2f}°C")
                print(f"  Avg Humidity Error: {metrics['avg_humidity_error']:.2f}% RH")
            elif choice == '11':
                try:
                    filename = simulator.export_data()
                    print(f"\nData exported successfully to: {filename}")
                except Exception as e:
                    print(f"\nExport failed: {e}")
            elif choice == '12':
                if not simulator.enable_plotting:
                    try:
                        simulator.plotter = RealTimePlotter()
                        simulator.enable_plotting = True
                        simulator.plotter.show()
                        print("\nReal-time plotting enabled")
                    except Exception as e:
                        print(f"\nCould not enable plotting: {e}")
                else:
                    simulator.plotter.close()
                    simulator.enable_plotting = False
                    simulator.plotter = None
                    print("\nReal-time plotting disabled")
            elif choice == '0':
                print("\nShutting down...")
                break
            else:
                print("\nInvalid option!")
            
            time.sleep(0.5)
    
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
    finally:
        simulator.cleanup()
        print("System shutdown complete")


# Example automated test script
def automated_test():
    """Run automated test sequence"""
    print("Starting automated test sequence...")
    
    simulator = ClimateSimulator(
        simulation_mode=True, 
        enable_logging=True, 
        enable_plotting=False
    )
    
    try:
        # Test Sunny Mode for 30 seconds
        print("\n--- Testing Sunny Day Mode ---")
        simulator.set_mode(OperationMode.SUNNY)
        simulator.start()
        time.sleep(30)
        
        # Test Rainy Mode for 30 seconds
        print("\n--- Testing Rainy Day Mode ---")
        simulator.stop()
        time.sleep(2)
        simulator.set_mode(OperationMode.RAINY)
        simulator.start()
        time.sleep(30)
        
        # Test Combination Mode for 30 seconds
        print("\n--- Testing Combination Mode ---")
        simulator.stop()
        time.sleep(2)
        simulator.set_mode(OperationMode.COMBINATION)
        simulator.start()
        time.sleep(30)
        
        print("\n--- Test sequence complete ---")
        
    finally:
        simulator.cleanup()


if __name__ == "__main__":
    # Run interactive menu
    main()
    
    # Or run automated test
    # automated_test()