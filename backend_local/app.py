import os
import requests
import math
from flask import Flask, request, jsonify
from flask_cors import CORS
from shapely.geometry import LineString, Point

app = Flask(__name__)
CORS(app)

SENSOR_LOCATIONS = []

def fetch_sensor_locations():
    global SENSOR_LOCATIONS
    url = "https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/pedestrian-counting-system-sensor-locations/records?limit=100"
    try:
        response = requests.get(url)
        data = response.json()
        if "results" in data:
            SENSOR_LOCATIONS = data["results"]
            print(f"Loaded {len(SENSOR_LOCATIONS)} sensors.")
    except Exception as e:
        print("Failed to load sensors:", e)

# Initial fetch
fetch_sensor_locations()

def calculate_bearing(p1, p2):
    # p1, p2 are [lng, lat]
    lon1, lat1 = math.radians(p1[0]), math.radians(p1[1])
    lon2, lat2 = math.radians(p2[0]), math.radians(p2[1])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - (math.sin(lat1) * math.cos(lat2) * math.cos(dlon))
    initial_bearing = math.atan2(x, y)
    initial_bearing = math.degrees(initial_bearing)
    compass_bearing = (initial_bearing + 360) % 360
    return compass_bearing

def get_compass_direction(bearing):
    if bearing >= 315 or bearing < 45: return "North"
    if bearing >= 45 and bearing < 135: return "East"
    if bearing >= 135 and bearing < 225: return "South"
    if bearing >= 225 and bearing < 315: return "West"
    return "North"

def get_sensor_recent_data(location_id, limit=30):
    url = f"https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/pedestrian-counting-system-past-hour-counts-per-minute/records?where=location_id={location_id}&order_by=sensing_datetime DESC&limit={limit}"
    try:
        response = requests.get(url)
        data = response.json()
        return data.get("results", [])
    except Exception as e:
        print(f"Error fetching data for {location_id}:", e)
        return []

# Just a example of calculate, (0, 50, 100) should be improve
def calculate_sensory_stress(crowd_count):
    if crowd_count is None:
        return 0, "unknown"

    if crowd_count < 50:
        level = "low"
    elif crowd_count < 100:
        level = "medium"
    else:
        level = "high"

    score = min(round(crowd_count, 1), 100)

    return score, level

@app.route('/api/route-sensors', methods=['POST'])
def process_route_sensors():
    payload = request.json
    coordinates = payload.get('coordinates', [])
    if len(coordinates) < 2:
        return jsonify({"error": "Invalid route coordinates"}), 400

    # this outputs in degrees by .distance() is not the most accurate but works to select sensors.
    route_line = LineString(coordinates)
    
    # 0.001 degrees is approx 100 meters
    THRESHOLD = 0.001 

    matched_sensors = []
    
    for sensor in SENSOR_LOCATIONS:
        if sensor.get('longitude') is None or sensor.get('latitude') is None:
            continue
            
        pt = Point(sensor['longitude'], sensor['latitude'])
        dist = route_line.distance(pt)
        
        if dist <= THRESHOLD:
            # Find the segment of the route closest to the sensor to calculate bearing
            # A simple approach: find the closest coordinate in the route
            closest_idx = 0
            min_d = float('inf')
            for i, coord in enumerate(coordinates):
                d = Point(coord).distance(pt)
                if d < min_d:
                    min_d = d
                    closest_idx = i
                    
            # Determine segment vector
            if closest_idx < len(coordinates) - 1:
                p1 = coordinates[closest_idx]
                p2 = coordinates[closest_idx + 1]
            else:
                p1 = coordinates[closest_idx - 1]
                p2 = coordinates[closest_idx]
                
            bearing = calculate_bearing(p1, p2)
            route_direction = get_compass_direction(bearing)
            
            # Fetch past 20 minutes of data for extrapolation
            records = get_sensor_recent_data(sensor['location_id'], 20)
            
            # Aggregate directional data
            dir1 = sensor.get('direction_1', '')
            dir2 = sensor.get('direction_2', '')
            
            # Decide which direction column to read based on matching
            count_col = 'total_of_directions' # default fallback
            if route_direction == dir1:
                count_col = 'direction_1'
            elif route_direction == dir2:
                count_col = 'direction_2'
                
            # Extrapolate: Calculate average over the last 20 minutes
            valid_counts = []
            for r in records:
                val = r.get(count_col)
                if val is not None:
                    valid_counts.append(val)
                    
            if valid_counts:
                extrapolated_avg = sum(valid_counts) / len(valid_counts)
            else:
                extrapolated_avg = 0

            sensory_score, stress_level = calculate_sensory_stress(extrapolated_avg)
            matched_sensors.append({
                "location_id": sensor['location_id'],
                "sensor_description": sensor.get('sensor_description'),
                "latitude": sensor['latitude'],
                "longitude": sensor['longitude'],
                "route_bearing": bearing,
                "route_direction": route_direction,
                "sensor_directions": f"{dir1}/{dir2}",
                "matched_column": count_col,
                "extrapolated_count": extrapolated_avg,
                "records_analyzed": len(valid_counts),
                # add stress score information
                "sensory_score": sensory_score,
                "stress_level": stress_level
            })

    # This is not an ideal logic, but is being used here for convinience.     
    # Spatial Extrapolation: If a sensor on the route is offline (0 records), 
    # interpolate its value using the average of nearby active sensors on the same route.
    active_counts = [s['extrapolated_count'] for s in matched_sensors if s['records_analyzed'] > 0]
    route_avg = sum(active_counts) / len(active_counts) if active_counts else 0
    
    for s in matched_sensors:
        if s['records_analyzed'] == 0:
            s['extrapolated_count'] = route_avg
            s['spatial_extrapolated'] = True
        else:
            s['spatial_extrapolated'] = False

        sensory_score, stress_level = calculate_sensory_stress(
            s['extrapolated_count']
        )

        s['sensory_score'] = sensory_score
        s['stress_level'] = stress_level
        s['is_high_stress'] = stress_level == "high"

    if matched_sensors:
        overall_sensory_score = sum(
            s['sensory_score'] for s in matched_sensors
        ) / len(matched_sensors)
    else:
        overall_sensory_score = 0

    overall_sensory_score = round(overall_sensory_score, 1)

    segments = []

    for i, s in enumerate(matched_sensors):
        segments.append({
            "segment_id": i + 1,
            "sensor_id": s["location_id"],
            "crowd_count": s["extrapolated_count"],
            "sensory_score": s["sensory_score"],
            "stress_level": s["stress_level"]
        })
    
    return jsonify({
        "sensors": matched_sensors,
        "segments": segments,
        "overall_sensory_score": overall_sensory_score
    })

if __name__ == '__main__':
    app.run(port=8000, debug=True)
