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

# Match radius, expressed directly in meters (see _closest_point_on_route).
THRESHOLD_METERS = 100.0

# Mean meters per degree of latitude (WGS84 approximation, ~constant
# globally). Meters per degree of *longitude* is NOT constant - it shrinks
# by cos(latitude) as you move away from the equator - see
# _project_to_local_meters.
METERS_PER_DEGREE_LAT = 111_320.0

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


def _project_to_local_meters(lng, lat, ref_lat):
    """Project (lng, lat) to local (x, y) meters, equirectangular approx.

    A degree of longitude covers less real-world distance than a degree of
    latitude the further you get from the equator - at Melbourne's
    latitude (~-37.8 deg) it's about 12% less (cos(37.8 deg) =~ 0.79). Scaling
    longitude by cos(ref_lat) corrects for that, so x/y are both in "real"
    meters and an ordinary Euclidean distance between two projected points
    is accurate at city-block scale. `ref_lat` should be a latitude close
    to both points being compared (their scale factor barely changes over
    a few hundred meters, so any nearby latitude works).
    """
    x = lng * METERS_PER_DEGREE_LAT * math.cos(math.radians(ref_lat))
    y = lat * METERS_PER_DEGREE_LAT
    return x, y


def _closest_point_on_route(lng, lat, coordinates):
    """Find the closest point on the whole route polyline to (lng, lat).

    Replaces two previously-separate, occasionally-disagreeing lookups: a
    point-to-segment distance search (used for the match-radius check) and
    an independent nearest-*vertex* search (used only to pick a segment for
    the bearing calculation). Vertices can be sparse - e.g. one long
    straight stretch with no waypoints in between - so "nearest vertex"
    could pick a different, wrong segment than the segment the sensor is
    actually closest to, giving a bearing/direction that doesn't match
    which segment the match-radius check used. This does one search and
    returns the single winning segment for both purposes.

    Returns (distance_meters, (segment_p1, segment_p2)).
    """
    sx, sy = _project_to_local_meters(lng, lat, lat)
    best_distance = float("inf")
    best_segment = None
    for i in range(len(coordinates) - 1):
        p1, p2 = coordinates[i], coordinates[i + 1]
        ax, ay = _project_to_local_meters(p1[0], p1[1], lat)
        bx, by = _project_to_local_meters(p2[0], p2[1], lat)
        dx, dy = bx - ax, by - ay
        if dx == 0 and dy == 0:
            dist = math.hypot(sx - ax, sy - ay)
        else:
            t = ((sx - ax) * dx + (sy - ay) * dy) / (dx * dx + dy * dy)
            t = max(0.0, min(1.0, t))
            dist = math.hypot(sx - (ax + t * dx), sy - (ay + t * dy))
        if dist < best_distance:
            best_distance = dist
            best_segment = (p1, p2)
    return best_distance, best_segment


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
        distance_meters, (p1, p2) = _closest_point_on_route(lng, lat, coordinates)
        if distance_meters > THRESHOLD_METERS:
            continue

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
            # Consumed by calculate_sensory_score() to weight closer sensors
            # more heavily than ones near the edge of the match radius.
            "distance_meters": round(distance_meters, 1),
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
