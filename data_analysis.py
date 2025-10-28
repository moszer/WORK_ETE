#!/usr/bin/env python3
"""
Climate Simulator Data Analysis Tool
Analyze logged data from the climate control system
"""

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import json
import argparse
from pathlib import Path
from typing import Optional, Dict, Any

class ClimateDataAnalyzer:
    """Analyze climate simulator data"""
    
    def __init__(self, data_file: str):
        """Initialize with data file (CSV or JSON)"""
        self.data_file = Path(data_file)
        self.df: Optional[pd.DataFrame] = None
        self.metadata: Optional[Dict[str, Any]] = None
        self._load_data()
    
    def _load_data(self):
        """Load data from CSV or JSON file"""
        if not self.data_file.exists():
            raise FileNotFoundError(f"Data file not found: {self.data_file}")
        
        if self.data_file.suffix.lower() == '.csv':
            self.df = pd.read_csv(self.data_file)
            self.df['timestamp'] = pd.to_datetime(self.df['timestamp'], unit='s')
        elif self.data_file.suffix.lower() == '.json':
            with open(self.data_file, 'r') as f:
                data = json.load(f)
            
            self.metadata = data.get('metadata', {})
            self.df = pd.DataFrame(data['data'])
            self.df['timestamp'] = pd.to_datetime(self.df['timestamp'], unit='s')
        else:
            raise ValueError("Unsupported file format. Use CSV or JSON.")
        
        print(f"Loaded {len(self.df)} data points from {self.data_file}")
    
    def summary_statistics(self) -> Dict[str, Any]:
        """Generate summary statistics"""
        if self.df is None:
            return {}
        
        # Calculate errors
        self.df['uv_error'] = abs(self.df['uv_actual'] - self.df['uv_target'])
        self.df['temp_error'] = abs(self.df['temp_actual'] - self.df['temp_target'])
        self.df['humidity_error'] = abs(self.df['humidity_actual'] - self.df['humidity_target'])
        
        stats = {
            'total_duration': (self.df['elapsed_time'].max() - self.df['elapsed_time'].min()) / 3600,  # hours
            'data_points': len(self.df),
            'modes_tested': self.df['mode'].unique().tolist(),
            'uv_stats': {
                'mean_error': self.df['uv_error'].mean(),
                'max_error': self.df['uv_error'].max(),
                'std_error': self.df['uv_error'].std(),
                'mean_actual': self.df['uv_actual'].mean(),
                'mean_target': self.df['uv_target'].mean()
            },
            'temp_stats': {
                'mean_error': self.df['temp_error'].mean(),
                'max_error': self.df['temp_error'].max(),
                'std_error': self.df['temp_error'].std(),
                'mean_actual': self.df['temp_actual'].mean(),
                'mean_target': self.df['temp_target'].mean()
            },
            'humidity_stats': {
                'mean_error': self.df['humidity_error'].mean(),
                'max_error': self.df['humidity_error'].max(),
                'std_error': self.df['humidity_error'].std(),
                'mean_actual': self.df['humidity_actual'].mean(),
                'mean_target': self.df['humidity_target'].mean()
            }
        }
        
        return stats
    
    def plot_overview(self, save_path: Optional[str] = None):
        """Create comprehensive overview plots"""
        if self.df is None:
            return
        
        fig, axes = plt.subplots(2, 3, figsize=(18, 12))
        fig.suptitle(f'Climate Simulator Analysis - {self.data_file.name}', fontsize=16)
        
        # Time series plots
        time_hours = self.df['elapsed_time'] / 3600
        
        # UV Irradiance
        axes[0, 0].plot(time_hours, self.df['uv_actual'], 'b-', label='Actual', alpha=0.8)
        axes[0, 0].plot(time_hours, self.df['uv_target'], 'r--', label='Target', alpha=0.8)
        axes[0, 0].set_title('UV Irradiance')
        axes[0, 0].set_ylabel('W/m²/nm')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Temperature
        axes[0, 1].plot(time_hours, self.df['temp_actual'], 'b-', label='Actual', alpha=0.8)
        axes[0, 1].plot(time_hours, self.df['temp_target'], 'r--', label='Target', alpha=0.8)
        axes[0, 1].set_title('Temperature')
        axes[0, 1].set_ylabel('°C')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Humidity
        axes[0, 2].plot(time_hours, self.df['humidity_actual'], 'b-', label='Actual', alpha=0.8)
        axes[0, 2].plot(time_hours, self.df['humidity_target'], 'r--', label='Target', alpha=0.8)
        axes[0, 2].set_title('Humidity')
        axes[0, 2].set_ylabel('% RH')
        axes[0, 2].legend()
        axes[0, 2].grid(True, alpha=0.3)
        
        # Error analysis
        self.df['uv_error'] = abs(self.df['uv_actual'] - self.df['uv_target'])
        self.df['temp_error'] = abs(self.df['temp_actual'] - self.df['temp_target'])
        self.df['humidity_error'] = abs(self.df['humidity_actual'] - self.df['humidity_target'])
        
        # UV Error
        axes[1, 0].plot(time_hours, self.df['uv_error'], 'g-', alpha=0.7)
        axes[1, 0].set_title('UV Error')
        axes[1, 0].set_ylabel('W/m²/nm')
        axes[1, 0].set_xlabel('Time (hours)')
        axes[1, 0].grid(True, alpha=0.3)
        
        # Temperature Error
        axes[1, 1].plot(time_hours, self.df['temp_error'], 'orange', alpha=0.7)
        axes[1, 1].set_title('Temperature Error')
        axes[1, 1].set_ylabel('°C')
        axes[1, 1].set_xlabel('Time (hours)')
        axes[1, 1].grid(True, alpha=0.3)
        
        # Humidity Error
        axes[1, 2].plot(time_hours, self.df['humidity_error'], 'purple', alpha=0.7)
        axes[1, 2].set_title('Humidity Error')
        axes[1, 2].set_ylabel('% RH')
        axes[1, 2].set_xlabel('Time (hours)')
        axes[1, 2].grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Plot saved to: {save_path}")
        else:
            plt.show()
    
    def plot_control_performance(self, save_path: Optional[str] = None):
        """Plot control system performance"""
        if self.df is None:
            return
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Control System Performance Analysis', fontsize=16)
        
        time_hours = self.df['elapsed_time'] / 3600
        
        # Control outputs
        axes[0, 0].plot(time_hours, self.df['uv_output'], 'g-', label='UV', alpha=0.8)
        axes[0, 0].plot(time_hours, self.df['temp_output'], 'r-', label='Heater', alpha=0.8)
        axes[0, 0].plot(time_hours, self.df['humidity_output'], 'b-', label='Humidifier', alpha=0.8)
        axes[0, 0].set_title('Control Outputs')
        axes[0, 0].set_ylabel('Power (%)')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Error distribution
        errors = [
            self.df['uv_error'],
            self.df['temp_error'], 
            self.df['humidity_error']
        ]
        labels = ['UV', 'Temperature', 'Humidity']
        axes[0, 1].boxplot(errors, labels=labels)
        axes[0, 1].set_title('Error Distribution')
        axes[0, 1].set_ylabel('Absolute Error')
        axes[0, 1].grid(True, alpha=0.3)
        
        # Mode timeline
        mode_colors = {'sunny': 'yellow', 'rainy': 'blue', 'alternate': 'green', 'combination': 'purple'}
        for i, mode in enumerate(self.df['mode'].unique()):
            mode_data = self.df[self.df['mode'] == mode]
            axes[1, 0].scatter(mode_data['elapsed_time'] / 3600, [i] * len(mode_data), 
                             c=mode_colors.get(mode, 'gray'), label=mode, alpha=0.6)
        axes[1, 0].set_title('Operation Mode Timeline')
        axes[1, 0].set_xlabel('Time (hours)')
        axes[1, 0].set_ylabel('Mode')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
        
        # Settling time analysis (time to reach within 5% of target)
        settling_times = []
        for mode in self.df['mode'].unique():
            mode_data = self.df[self.df['mode'] == mode].copy()
            if len(mode_data) > 10:  # Need sufficient data
                # Calculate when system reaches within 5% of targets
                uv_settled = abs(mode_data['uv_error']) <= 0.05 * mode_data['uv_target'].iloc[0]
                temp_settled = abs(mode_data['temp_error']) <= 0.05 * mode_data['temp_target'].iloc[0]
                humidity_settled = abs(mode_data['humidity_error']) <= 0.05 * mode_data['humidity_target'].iloc[0]
                
                all_settled = uv_settled & temp_settled & humidity_settled
                if all_settled.any():
                    settle_idx = all_settled.idxmax()
                    settle_time = mode_data.loc[settle_idx, 'elapsed_time'] - mode_data['elapsed_time'].iloc[0]
                    settling_times.append(settle_time)
        
        if settling_times:
            axes[1, 1].hist(settling_times, bins=10, alpha=0.7, edgecolor='black')
            axes[1, 1].set_title('Settling Time Distribution')
            axes[1, 1].set_xlabel('Time to Settle (seconds)')
            axes[1, 1].set_ylabel('Frequency')
            axes[1, 1].grid(True, alpha=0.3)
        else:
            axes[1, 1].text(0.5, 0.5, 'Insufficient data\nfor settling analysis', 
                           ha='center', va='center', transform=axes[1, 1].transAxes)
            axes[1, 1].set_title('Settling Time Analysis')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"Control performance plot saved to: {save_path}")
        else:
            plt.show()
    
    def generate_report(self, output_file: Optional[str] = None) -> str:
        """Generate comprehensive analysis report"""
        stats = self.summary_statistics()
        
        report = f"""
# Climate Simulator Analysis Report

## Data Summary
- **File**: {self.data_file.name}
- **Duration**: {stats['total_duration']:.2f} hours
- **Data Points**: {stats['data_points']:,}
- **Modes Tested**: {', '.join(stats['modes_tested'])}

## Performance Metrics

### UV Irradiance Control
- Mean Error: {stats['uv_stats']['mean_error']:.4f} W/m²/nm
- Max Error: {stats['uv_stats']['max_error']:.4f} W/m²/nm
- Standard Deviation: {stats['uv_stats']['std_error']:.4f} W/m²/nm
- Mean Actual: {stats['uv_stats']['mean_actual']:.4f} W/m²/nm
- Mean Target: {stats['uv_stats']['mean_target']:.4f} W/m²/nm

### Temperature Control
- Mean Error: {stats['temp_stats']['mean_error']:.2f} °C
- Max Error: {stats['temp_stats']['max_error']:.2f} °C
- Standard Deviation: {stats['temp_stats']['std_error']:.2f} °C
- Mean Actual: {stats['temp_stats']['mean_actual']:.1f} °C
- Mean Target: {stats['temp_stats']['mean_target']:.1f} °C

### Humidity Control
- Mean Error: {stats['humidity_stats']['mean_error']:.2f} % RH
- Max Error: {stats['humidity_stats']['max_error']:.2f} % RH
- Standard Deviation: {stats['humidity_stats']['std_error']:.2f} % RH
- Mean Actual: {stats['humidity_stats']['mean_actual']:.1f} % RH
- Mean Target: {stats['humidity_stats']['mean_target']:.1f} % RH

## Recommendations

### Control System Tuning
"""
        
        # Add recommendations based on performance
        if stats['uv_stats']['mean_error'] > 0.1:
            report += "- Consider tuning UV PID parameters for better accuracy\n"
        if stats['temp_stats']['mean_error'] > 5.0:
            report += "- Temperature control may need PID retuning\n"
        if stats['humidity_stats']['mean_error'] > 10.0:
            report += "- Humidity control shows high error - check actuator response\n"
        
        report += f"""
## Analysis Generated
- Timestamp: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}
- Analyzer Version: 1.0
"""
        
        if output_file:
            with open(output_file, 'w') as f:
                f.write(report)
            print(f"Report saved to: {output_file}")
        
        return report

def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description='Analyze climate simulator data')
    parser.add_argument('data_file', help='CSV or JSON data file to analyze')
    parser.add_argument('--plot-overview', help='Save overview plot to file')
    parser.add_argument('--plot-control', help='Save control performance plot to file')
    parser.add_argument('--report', help='Save analysis report to file')
    parser.add_argument('--show-plots', action='store_true', help='Display plots interactively')
    
    args = parser.parse_args()
    
    try:
        analyzer = ClimateDataAnalyzer(args.data_file)
        
        # Generate plots
        if args.plot_overview:
            analyzer.plot_overview(args.plot_overview)
        elif args.show_plots:
            analyzer.plot_overview()
        
        if args.plot_control:
            analyzer.plot_control_performance(args.plot_control)
        elif args.show_plots:
            analyzer.plot_control_performance()
        
        # Generate report
        if args.report:
            analyzer.generate_report(args.report)
        else:
            print(analyzer.generate_report())
            
    except Exception as e:
        print(f"Error: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())
