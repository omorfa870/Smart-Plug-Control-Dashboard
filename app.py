from flask import Flask, render_template, jsonify, request, redirect, url_for
from datetime import datetime, timedelta
import json
import os
import atexit
import subprocess
from tuya_control import TuyaDevice
from config import DATA_FILES

app = Flask(__name__)
device = TuyaDevice()

# Room configuration for FUB building (30 rooms)
ROOMS_CONFIG = [
    # Floor 1
    {"room_id": "FUB-101", "room_number": "101", "floor": 1, "device_id": "device_001"},
    {"room_id": "FUB-102", "room_number": "102", "floor": 1, "device_id": "device_002"},
    {"room_id": "FUB-103", "room_number": "103", "floor": 1, "device_id": "device_003"},
    {"room_id": "FUB-104", "room_number": "104", "floor": 1, "device_id": "device_004"},
    {"room_id": "FUB-105", "room_number": "105", "floor": 1, "device_id": "device_005"},
    {"room_id": "FUB-106", "room_number": "106", "floor": 1, "device_id": "device_006"},
    {"room_id": "FUB-107", "room_number": "107", "floor": 1, "device_id": "device_007"},
    {"room_id": "FUB-108", "room_number": "108", "floor": 1, "device_id": "device_008"},
    # Floor 2
    {"room_id": "FUB-201", "room_number": "201", "floor": 2, "device_id": "device_009"},
    {"room_id": "FUB-202", "room_number": "202", "floor": 2, "device_id": "device_010"},
    {"room_id": "FUB-203", "room_number": "203", "floor": 2, "device_id": "device_011"},
    {"room_id": "FUB-204", "room_number": "204", "floor": 2, "device_id": "device_012"},
    {"room_id": "FUB-205", "room_number": "205", "floor": 2, "device_id": "device_013"},
    {"room_id": "FUB-206", "room_number": "206", "floor": 2, "device_id": "device_014"},
    {"room_id": "FUB-207", "room_number": "207", "floor": 2, "device_id": "device_015"},
    {"room_id": "FUB-208", "room_number": "208", "floor": 2, "device_id": "device_016"},
    # Floor 3
    {"room_id": "FUB-301", "room_number": "301", "floor": 3, "device_id": "device_017"},
    {"room_id": "FUB-302", "room_number": "302", "floor": 3, "device_id": "device_018"},
    {"room_id": "FUB-303", "room_number": "303", "floor": 3, "device_id": "device_019"},
    {"room_id": "FUB-304", "room_number": "304", "floor": 3, "device_id": "device_020"},
    {"room_id": "FUB-305", "room_number": "305", "floor": 3, "device_id": "device_021"},
    {"room_id": "FUB-306", "room_number": "306", "floor": 3, "device_id": "device_022"},
    {"room_id": "FUB-307", "room_number": "307", "floor": 3, "device_id": "device_023"},
    {"room_id": "FUB-308", "room_number": "308", "floor": 3, "device_id": "device_024"},
    # Floor 4
    {"room_id": "FUB-401", "room_number": "401", "floor": 4, "device_id": "device_025"},
    {"room_id": "FUB-402", "room_number": "402", "floor": 4, "device_id": "device_026"},
    {"room_id": "FUB-403", "room_number": "403", "floor": 4, "device_id": "device_027"},
    {"room_id": "FUB-404", "room_number": "404", "floor": 4, "device_id": "device_028"},
    {"room_id": "FUB-405", "room_number": "405", "floor": 4, "device_id": "device_029"},
    {"room_id": "FUB-406", "room_number": "406", "floor": 4, "device_id": "device_030"},
    {"room_id": "FUB-407", "room_number": "407", "floor": 4, "device_id": "device_031"},
    {"room_id": "FUB-408", "room_number": "408", "floor": 4, "device_id": "device_032"},
]

# Initialize data files if they don't exist
if not os.path.exists('data'):
    os.makedirs('data')

# Create energy_logs directory for room data
if not os.path.exists('data/energy_logs'):
    os.makedirs('data/energy_logs')

# Initialize all room data files
for room in ROOMS_CONFIG:
    room_file = f"data/energy_logs/{room['room_id']}.json"
    if not os.path.exists(room_file):
        with open(room_file, 'w') as f:
            json.dump([], f, indent=2)

for file_path in DATA_FILES.values():
    if not os.path.exists(file_path):
        if 'energy_logs' in file_path:
            with open(file_path, 'w') as f:
                json.dump([], f)
        else:
            with open(file_path, 'w') as f:
                json.dump({'status': 'unknown'}, f)

def get_room_status(room_id):
    """Get current status of a room - ALL ROOMS OFFLINE BY DEFAULT"""
    # In a real system, you would check actual device connection here
    # For now, all devices are offline since no devices are connected
    return {
        "status": "offline", 
        "current_power": 0,
        "current_voltage": 0,
        "current_current": 0
    }

def get_room_energy_logs(room_id, date=None):
    """Get energy logs for a specific room from its individual JSON file"""
    # For main device, use the original function
    if room_id == "main":
        return get_energy_logs(date)
    
    # For rooms, use their individual JSON files
    energy_file = f"data/energy_logs/{room_id}.json"
    
    try:
        with open(energy_file, 'r') as f:
            energy_data = json.load(f)
        
        if date:
            # Filter by exact date match
            filtered_logs = []
            for log in energy_data:
                if 'timestamp' in log:
                    # Extract date part from timestamp
                    log_date = log['timestamp'].split()[0] if ' ' in log['timestamp'] else log['timestamp']
                    if log_date == date:
                        filtered_logs.append(log)
            return filtered_logs
        return energy_data
    except Exception as e:
        print(f"Error reading {energy_file}: {e}")
        return []

def get_room_available_dates(room_id):
    """Get unique dates with logged data for a room from its individual JSON file"""
    if room_id == "main":
        return get_available_dates()
    
    energy_file = f"data/energy_logs/{room_id}.json"
    
    if not os.path.exists(energy_file):
        return []
    
    try:
        with open(energy_file, 'r') as f:
            logs = json.load(f)
        
        dates = set()
        for log in logs:
            if 'timestamp' in log:
                # Extract just the date part (YYYY-MM-DD)
                timestamp = log['timestamp']
                if ' ' in timestamp:
                    date_part = timestamp.split()[0]
                else:
                    date_part = timestamp
                dates.add(date_part)
        
        return sorted(dates, reverse=True)[:30]  # Last 30 days
    except Exception as e:
        print(f"Error getting available dates for {room_id}: {e}")
        return []

def log_room_energy_data(room_id, power, voltage, current):
    """Log energy data for a specific room to its individual JSON file"""
    energy_file = f"data/energy_logs/{room_id}.json"
    
    try:
        # Read existing data
        if os.path.exists(energy_file):
            with open(energy_file, 'r') as f:
                logs = json.load(f)
        else:
            logs = []
        
        # Add new log entry
        logs.append({
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'power': round(power, 2),
            'voltage': round(voltage, 1),
            'current': round(current, 3)
        })
        
        # Keep only last 1000 entries to prevent file from growing too large
        if len(logs) > 1000:
            logs = logs[-1000:]
        
        # Write back to file
        with open(energy_file, 'w') as f:
            json.dump(logs, f, indent=2)
            
    except Exception as e:
        print(f"Error logging energy data for {room_id}: {e}")

# Replace log_energy_data() with:
def log_energy_data():
    """Log data exactly every 5 minutes - FOR MAIN DEVICE ONLY"""
    try:
        data = device.get_status()
        if not data.get('connected'):
            return

        with open(DATA_FILES['energy_logs'], 'r+') as f:
            logs = json.load(f)
            last_log = logs[-1] if logs else None
            
            # Log if first entry or 5 minutes have passed
            should_log = True  # Default for first entry
            if last_log:
                last_time = datetime.strptime(last_log['timestamp'], '%Y-%m-%d %H:%M:%S')
                should_log = (datetime.now() - last_time).total_seconds() >= 300  # 5 minutes

            if should_log:
                logs.append({
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'power': round(data['power'], 2),
                    'voltage': round(data['voltage'], 1),
                    'current': round(data['current'], 3)
                })
                # Keep only last 1000 entries to prevent file from growing too large
                if len(logs) > 1000:
                    logs = logs[-1000:]
                f.seek(0)
                json.dump(logs, f, indent=2)
                f.truncate()
    except Exception as e:
        print(f"Error logging energy data: {e}")

def get_energy_logs(date=None):
    """Get energy logs, optionally filtered by date - MAIN DEVICE"""
    try:
        with open(DATA_FILES['energy_logs'], 'r') as f:
            logs = json.load(f)
        
        if date:
            # Filter by exact date match
            filtered_logs = []
            for log in logs:
                if 'timestamp' in log:
                    log_date = log['timestamp'].split()[0] if ' ' in log['timestamp'] else log['timestamp']
                    if log_date == date:
                        filtered_logs.append(log)
            return filtered_logs
        return logs
    except Exception as e:
        print(f"Error reading energy logs: {e}")
        return []

def get_available_dates():
    """Get unique dates with logged data - MAIN DEVICE"""
    try:
        with open(DATA_FILES['energy_logs'], 'r') as f:
            logs = json.load(f)
        
        dates = set()
        for log in logs:
            if 'timestamp' in log:
                timestamp = log['timestamp']
                if ' ' in timestamp:
                    date_part = timestamp.split()[0]
                else:
                    date_part = timestamp
                dates.add(date_part)
        
        return sorted(dates, reverse=True)[:30]  # Last 30 days
    except Exception as e:
        print(f"Error getting available dates: {e}")
        return []

def calculate_total_consumption(logs):
    """Calculate total energy consumption in kWh from logs"""
    if not logs or len(logs) < 2:
        return 0.0
    
    total_wh = 0.0
    
    # Sort logs by timestamp to ensure chronological order
    sorted_logs = sorted(logs, key=lambda x: x['timestamp'])
    
    for i in range(1, len(sorted_logs)):
        prev_log = sorted_logs[i-1]
        current_log = sorted_logs[i]
        
        try:
            # Parse timestamps
            prev_time = datetime.strptime(prev_log['timestamp'], '%Y-%m-%d %H:%M:%S')
            current_time = datetime.strptime(current_log['timestamp'], '%Y-%m-%d %H:%M:%S')
            
            # Calculate time difference in hours
            time_diff_hours = (current_time - prev_time).total_seconds() / 3600.0
            
            # Calculate average power between the two points
            avg_power = (prev_log['power'] + current_log['power']) / 2.0
            
            # Add to total energy (in Wh)
            total_wh += avg_power * time_diff_hours
        except (KeyError, ValueError):
            continue
    
    # Convert to kWh
    return total_wh / 1000.0

def calculate_total_cost(consumption_kwh):
    """Calculate total cost in Taka based on consumption"""
    # 1 kWh = 10 Taka
    rate_per_kwh = 10.0
    return consumption_kwh * rate_per_kwh

@app.context_processor
def utility_processor():
    """Make functions available to all templates"""
    def get_room_available_dates_context(room_id):
        return get_room_available_dates(room_id)
    return dict(get_room_available_dates=get_room_available_dates_context)

@app.route('/')
def dashboard():
    """Default dashboard - redirect to building dashboard"""
    return redirect(url_for('building_dashboard'))

@app.route('/building')
def building_dashboard():
    """Main building dashboard showing all rooms"""
    rooms_data = []
    online_count = 0
    standby_count = 0
    offline_count = 0
    
    for room_config in ROOMS_CONFIG:
        status_data = get_room_status(room_config["room_id"])
        
        room_info = {
            **room_config,
            **status_data
        }
        rooms_data.append(room_info)
        
        # Count statuses
        if status_data["status"] == "online":
            online_count += 1
        elif status_data["status"] == "standby":
            standby_count += 1
        else:
            offline_count += 1
    
    return render_template(
        'building_dashboard.html',
        rooms=rooms_data,
        total_rooms=len(ROOMS_CONFIG),
        online_rooms=online_count,
        standby_rooms=standby_count,
        offline_rooms=offline_count,
        active_page='building'
    )

@app.route('/room/<room_id>')
def room_dashboard(room_id):
    """Individual room dashboard"""
    # Find room config
    room_config = next((room for room in ROOMS_CONFIG if room["room_id"] == room_id), None)
    if not room_config:
        return "Room not found", 404
    
    status_data = get_room_status(room_id)
    
    return render_template(
        'dashboard.html',
        room_id=room_id,
        room_number=room_config["room_number"],
        floor=room_config["floor"],
        # Pass the actual status data for initial display
        current_power=status_data["current_power"],
        current_voltage=status_data["current_voltage"], 
        current_current=status_data["current_current"],
        room_status=status_data["status"],
        active_page='dashboard'
    )

@app.route('/manual')
def manual():
    return render_template('manual.html', active_page='manual')

@app.route('/history')
def history():
    """History for main device"""
    date = request.args.get('date')
    dates = get_available_dates()
    
    if date:
        logs = get_energy_logs(date)
        times = [log['timestamp'].split()[1][:5] for log in logs]
        powers = [log['power'] for log in logs]
        volts = [log['voltage'] for log in logs]
        currents = [log['current'] for log in logs]
        total_consumption = calculate_total_consumption(logs)
        total_cost = calculate_total_cost(total_consumption) if total_consumption is not None else 0.0
    else:
        logs = []
        times = powers = volts = currents = []
        total_consumption = None
        total_cost = None
    
    return render_template('history.html', 
                         dates=dates, 
                         selected_date=date,
                         times=times,
                         powers=powers,
                         volts=volts,
                         currents=currents,
                         total_consumption=total_consumption,
                         total_cost=total_cost,
                         active_page='history')

@app.route('/room/<room_id>/history')
def room_history(room_id):
    """History for specific room"""
    room_config = next((room for room in ROOMS_CONFIG if room["room_id"] == room_id), None)
    if not room_config:
        return "Room not found", 404
    
    date = request.args.get('date')
    dates = get_room_available_dates(room_id)
    
    if date:
        logs = get_room_energy_logs(room_id, date)
        if logs:
            times = [log['timestamp'].split()[1][:5] for log in logs]
            powers = [log['power'] for log in logs]
            volts = [log['voltage'] for log in logs]
            currents = [log['current'] for log in logs]
            total_consumption = calculate_total_consumption(logs)
            total_cost = calculate_total_cost(total_consumption) if total_consumption is not None else 0.0
        else:
            times = powers = volts = currents = []
            total_consumption = 0.0
            total_cost = 0.0
    else:
        logs = []
        times = powers = volts = currents = []
        total_consumption = None
        total_cost = None
    
    return render_template('history.html', 
                         room_id=room_id,
                         room_number=room_config["room_number"],
                         dates=dates, 
                         selected_date=date,
                         times=times,
                         powers=powers,
                         volts=volts,
                         currents=currents,
                         total_consumption=total_consumption,
                         total_cost=total_cost,
                         active_page='history')

@app.route('/api/status')
def get_status():
    """API for main device status"""
    try:
        data = device.get_status()
        log_energy_data()  # Log data each time we check status
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e), 'connected': False}), 500

@app.route('/api/room/<room_id>/status')
def get_room_status_api(room_id):
    """API for room device status"""
    try:
        status_data = get_room_status(room_id)
        return jsonify(status_data)
    except Exception as e:
        return jsonify({'error': str(e), 'connected': False}), 500

@app.route('/api/turn_on', methods=['POST'])
def turn_on():
    try:
        result = device.turn_on()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.route('/api/turn_off', methods=['POST'])
def turn_off():
    try:
        result = device.turn_off()
        return jsonify(result)
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

# API endpoint to simulate adding data to room (for testing)
@app.route('/api/room/<room_id>/add_sample_data', methods=['POST'])
def add_sample_data(room_id):
    """Add sample data to a room for testing"""
    try:
        # Sample data for testing
        sample_data = {
            'power': 100.5,
            'voltage': 230.0,
            'current': 0.437
        }
        
        log_room_energy_data(room_id, 
                           sample_data['power'], 
                           sample_data['voltage'], 
                           sample_data['current'])
        
        return jsonify({'success': True, 'message': f'Sample data added to {room_id}'})
    except Exception as e:
        return jsonify({'error': str(e), 'success': False}), 500

@app.teardown_appcontext
def shutdown(exception=None):
    try:
        device.stop_keep_alive()
    except:
        pass

# Register cleanup
atexit.register(shutdown)

# Health check endpoint for Render
@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)