#!/usr/bin/env python3
"""
Telemetry Functions Module
Handles system telemetry data collection (CPU, memory, disk, sensors)
"""

import time
import csv
import threading
from datetime import datetime
import psutil
import shutil
import numpy as np


class InternalTelemCollector:
    """Class to handle system telemetry data collection and logging"""
    
    def __init__(self, stop_event, lock):
        """
        Initialize telemetry collector
        
        Args:
            stop_event: Threading event to signal when to stop collection
            lock: to protect shared beacon data
        """
        self.stop_event = stop_event
        self.data_lock = lock

        #use lock when accessing thses
        self.used_memory = np.uint32(10)
        self.free_memory = np.uint32(10)
        self.used_disk = np.uint32(10)
        self.free_disk = np.uint32(10)
        self.cpu_temp = np.int16(10)
        
    def get_cpu_temperature(self):
        """Get CPU temperature with error handling"""
        try:
            with open('/sys/class/thermal/thermal_zone0/temp', 'r') as f:
                temp = int(f.read().strip()) / 1000.0
                with self.data_lock:
                    self.cpu_temp = np.int16(temp*10)
                return temp
        except Exception as e:
            print(f"Error reading CPU temperature: {e}")
            return None
    
    def get_memory_info(self):
        """Get memory information with error handling"""
        try:
            mem_info = psutil.virtual_memory()
            used_ram = mem_info.used / 1024  # Convert to KB
            avail_ram = mem_info.available / 1024  # Convert to KB
            with self.data_lock:
                self.used_memory = np.uint32(used_ram)
                self.free_memory = np.uint32(avail_ram)
            return used_ram, avail_ram
        except Exception as e:
            print(f"Error reading memory info: {e}")
            return None, None
    
    def get_disk_info(self):
        """Get disk usage information with error handling"""
        try:
            total, used_disk, free_disk = shutil.disk_usage("/")
            used_disk_gb = used_disk / (1024**3)  # Convert to GB
            free_disk_gb = free_disk / (1024**3)  # Convert to GB
            with self.data_lock:
                self.used_disk = np.uint32(used_disk/1024)
                self.free_disk = np.uint32(free_disk/1024)
            return used_disk_gb, free_disk_gb
        except Exception as e:
            print(f"Error reading disk info: {e}")
            return None, None
    
    def write_telemetry_to_csv(self, data_row):
         """Write telemetry data to CSV with error handling"""
         try:
             with open(self.csv_file, 'a', newline='') as f:
                 writer = csv.writer(f)
                 writer.writerow(data_row)
             return True
         except Exception as e:
             print(f"Error writing telemetry data to CSV: {e}")
             return False
    
    def collect_single_reading(self):
        """Collect a single set of telemetry readings"""
        # Get current timestamp (both Unix and human-readable)
        unix_timestamp = int(time.time())
        readable_timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # Get all sensor data
        cpu_temp = self.get_cpu_temperature()
        used_ram, avail_ram = self.get_memory_info()
        used_disk_gb, free_disk_gb = self.get_disk_info()
        # sensor_temp = self.get_sensor_temperature()
        
        # Create telemetry data dictionary
        telemetry_data = {
            'unix_timestamp': unix_timestamp,
            'readable_timestamp': readable_timestamp,
            'cpu_temp': cpu_temp,
            'used_ram': used_ram,
            'avail_ram': avail_ram,
            'used_disk_gb': used_disk_gb,
            'free_disk_gb': free_disk_gb,
        }
        
        return telemetry_data
    
    def print_telemetry(self, data):
        """Print telemetry data to console in a readable format"""
        print(f"Time: {data['readable_timestamp']} (Unix: {data['unix_timestamp']})")
        print(f"CPU Temp: {data['cpu_temp']:.2f}°C" if data['cpu_temp'] is not None else "CPU Temp: N/A")
        print(f"Used RAM: {data['used_ram']:.0f} KB" if data['used_ram'] is not None else "Used RAM: N/A")
        print(f"Avail RAM: {data['avail_ram']:.0f} KB" if data['avail_ram'] is not None else "Avail RAM: N/A")
        print(f"Used Disk: {data['used_disk_gb']:.2f} GB" if data['used_disk_gb'] is not None else "Used Disk: N/A")
        print(f"Free Disk: {data['free_disk_gb']:.2f} GB" if data['free_disk_gb'] is not None else "Free Disk: N/A")
        print("-" * 30)
    
    def collect_data(self, period):
        """Main telemetry data collection loop"""
        consecutive_errors = 0
        max_consecutive_errors = 50  # Increased since we're sampling faster
        
        print("Telemetry data collection started at 10Hz...")
        
        while not self.stop_event.is_set():
            try:
                # Collect telemetry reading
                telemetry_data = self.collect_single_reading()
                
                # Print to console
                self.print_telemetry(telemetry_data)
              
                consecutive_errors = 0        
            except Exception as e:
                print(f"Error in telemetry collection: {e}")
                consecutive_errors += 1
                if consecutive_errors >= max_consecutive_errors:
                    print(f"Too many consecutive errors ({consecutive_errors}). Stopping intenral telemetry collection.")
                    break
            
            # Wait before next reading (10 Hz sampling rate)
            time.sleep(period)  # 0.1 seconds = 10Hz
            
        print("Telemetry data collection stopped.")
    
    def cleanup(self):
        """Cleanup telemetry collector resources"""
        print("Telemetry collector cleanup completed.")
