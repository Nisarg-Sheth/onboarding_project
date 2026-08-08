import os
import json
import math

import pg8000

from sensory_score import calculate_sensory_score

DB_HOST = os.getenv("DB_HOST")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

# 0.001 degrees is approx 100 meters - matches backend_local/app.py's THRESHOLD.
THRESHOLD_DEGREES = 0.001

# Per-sensor temporal averaging window, expressed as a row count (most
# recent N records) rather than a time span - see the comment at the query
# below for why. Matches backend_local/app.py's get_sensor_recent_data(limit=20).
RECENT_RECORD_LIMIT = 20

CORS_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
    "Access-Control-Allow-Methods": "OPTIONS,POST",
}


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body),
    }


def _get_db_connection():
    return pg8000.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )


def _point_segment_distance_deg(px, py, ax, ay, bx, by):
    """Distance in degrees from point (px,py) to segment (ax,ay)-(bx,by).

    Pure-Python replacement for shapely's LineString.distance(Point) - close
    enough at city-block scale (same approximation backend_local/app.py's
    comment already calls out: "outputs in degrees ... not the most
    accurate but works to select sensors").
    """
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return math.hypot(px - ax, py - ay)
    t = ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))
    proj_x, proj_y = ax + t * dx, ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _distance_to_route(lng, lat, coordinates):
    return min(
        _point_segment_distance_deg(
            lng, lat,
            coordinates[i][0], coordinates[i][1],
            coordinates[i + 1][0], coordinates[i + 1][1],
        )
        for i in range(len(coordinates) - 1)
    )


def _calculate_bearing(p1, p2):
    # p1, p2 are [lng, lat] - identical formula to backend_local/app.py.
    lon1, lat1 = math.radians(p1[0]), math.radians(p1[1])
    lon2, lat2 = math.radians(p2[0]), math.radians(p2[1])
    dlon = lon2 - lon1
    x = math.sin(dlon) * math.cos(lat2)
    y = math.cos(lat1) * math.sin(lat2) - (math.sin(lat1) * math.cos(lat2) * math.cos(dlon))
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def _compass_direction(bearing):
    if bearing >= 315 or bearing < 45:
        return "North"
    if bearing < 135:
        return "East"
    if bearing < 225:
        return "South"
    return "West"


def _closest_segment(coordinates, lng, lat):
    closest_idx = min(
        range(len(coordinates)),
        key=lambda i: math.hypot(coordinates[i][0] - lng, coordinates[i][1] - lat),
    )
    if closest_idx < len(coordinates) - 1:
        return coordinates[closest_idx], coordinates[closest_idx + 1]
    return coordinates[closest_idx - 1], coordinates[closest_idx]


def _match_sensors(cursor, coordinates):
    cursor.execute(
        "SELECT location_id, sensor_description, latitude, longitude, "
        "direction_1, direction_2 FROM SENSOR_LOCATION"
    )
    columns = [d[0] for d in cursor.description]

    matched_sensors = []
    for row in cursor.fetchall():
        sensor = dict(zip(columns, row))
        lng, lat = sensor["longitude"], sensor["latitude"]
        if lng is None or lat is None:
            continue
        if _distance_to_route(lng, lat, coordinates) > THRESHOLD_DEGREES:
            continue

        p1, p2 = _closest_segment(coordinates, lng, lat)
        bearing = _calculate_bearing(p1, p2)
        route_direction = _compass_direction(bearing)

        dir1 = sensor.get("direction_1") or ""
        dir2 = sensor.get("direction_2") or ""
        if route_direction == dir1:
            count_col = "direction_1"
        elif route_direction == dir2:
            count_col = "direction_2"
        else:
            count_col = None  # falls back to total below

        # Average over the RECENT_RECORD_LIMIT most recent rows for this
        # sensor, regardless of how old they are - not a fixed time window.
        # A time window (e.g. "last 20 minutes") is fragile against
        # ingestion lag: if the pipeline falls behind real time by more than
        # the window, every sensor reads as 0 records and the whole route
        # scores as artificially quiet. Matches the original
        # backend_local/app.py behavior (limit=20, ORDER BY ... DESC).
        cursor.execute(
            """
            SELECT AVG(direction_1), AVG(direction_2), AVG(direction_1 + direction_2), COUNT(*)
            FROM (
                SELECT direction_1, direction_2
                FROM LIVE_PEDESTRIAN_COUNT
                WHERE location_id = %s
                ORDER BY sensing_datetime DESC
                LIMIT %s
            ) AS recent
            """,
            (sensor["location_id"], RECENT_RECORD_LIMIT),
        )
        avg_d1, avg_d2, avg_total, records_analyzed = cursor.fetchone()

        if count_col == "direction_1":
            extrapolated = avg_d1
        elif count_col == "direction_2":
            extrapolated = avg_d2
        else:
            extrapolated = avg_total
        extrapolated = float(extrapolated) if extrapolated is not None else 0.0

        matched_sensors.append({
            "location_id": sensor["location_id"],
            "sensor_description": sensor["sensor_description"],
            "latitude": lat,
            "longitude": lng,
            "route_bearing": bearing,
            "route_direction": route_direction,
            "sensor_directions": f"{dir1}/{dir2}",
            "matched_column": count_col or "total_of_directions",
            "extrapolated_count": extrapolated,
            "records_analyzed": int(records_analyzed or 0),
        })

    return matched_sensors


def _apply_spatial_extrapolation(matched_sensors):
    # If a matched sensor has 0 records in the last 20 minutes, fill it in
    # with the average of active sensors on the same route - identical
    # policy to backend_local/app.py.
    active_counts = [s["extrapolated_count"] for s in matched_sensors if s["records_analyzed"] > 0]
    route_avg = sum(active_counts) / len(active_counts) if active_counts else 0
    for s in matched_sensors:
        if s["records_analyzed"] == 0:
            s["extrapolated_count"] = route_avg
            s["spatial_extrapolated"] = True
        else:
            s["spatial_extrapolated"] = False


def lambda_handler(event, context):
    if event.get("httpMethod") == "OPTIONS":
        return _response(200, {})

    try:
        payload = json.loads(event.get("body") or "{}")
    except (TypeError, json.JSONDecodeError):
        return _response(400, {"error": "Invalid JSON body"})

    coordinates = payload.get("coordinates", [])
    if len(coordinates) < 2:
        return _response(400, {"error": "Invalid route coordinates"})

    conn = _get_db_connection()
    try:
        cursor = conn.cursor()
        matched_sensors = _match_sensors(cursor, coordinates)
        _apply_spatial_extrapolation(matched_sensors)
    finally:
        conn.close()

    sensory_score = calculate_sensory_score(matched_sensors)
    return _response(200, {"sensors": matched_sensors, "sensory_score": sensory_score})
