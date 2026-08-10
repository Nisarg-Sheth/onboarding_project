export const getMapboxToken = () => {
  return import.meta.env.VITE_MAPBOX_API_KEY || window.MAPBOX_API_KEY || '';
};

// Geocoding to get coordinates from an address string
export const geocodeAddress = async (query) => {
  const token = getMapboxToken();
  if (!token) throw new Error("Mapbox API Key not found");

  // Melbourne Bounding Box & Proximity
  // Got this from an AI search, need to verify the accuracy 

  const bbox = '144.8000,-37.9000,145.1000,-37.7000';
  const proximity = '144.9631,-37.8136'; // Melbourne CBD

  const url = `https://api.mapbox.com/geocoding/v5/mapbox.places/${encodeURIComponent(query)}.json?access_token=${token}&bbox=${bbox}&proximity=${proximity}&types=address,poi`;

  const response = await fetch(url);
  const data = await response.json();
  return data.features;
};

// Fetch routing directions between two coordinates (walking)
export const getDirections = async (startLngLat, endLngLat) => {
  const token = getMapboxToken();
  if (!token) throw new Error("Mapbox API Key not found");

  const fetchRoute = async (waypoints) => {
    const coordsStr = waypoints.map(wp => `${wp[0]},${wp[1]}`).join(';');
    const url = `https://api.mapbox.com/directions/v5/mapbox/walking/${coordsStr}?geometries=geojson&overview=full&access_token=${token}`;
    try {
      const response = await fetch(url);
      const data = await response.json();
      return data.routes ? data.routes[0] : null;
    } catch (e) {
      console.error("Failed to fetch route variation", e);
      return null;
    }
  };

  // This is not an ideal way to route, or get multiple routes, but works for the inital POC

  // TODO: Improve this 
  // Route 1: Direct
  const route1Promise = fetchRoute([startLngLat, endLngLat]);

  // Calculate some offset waypoints to force alternative paths
  const midLng = (startLngLat[0] + endLngLat[0]) / 2;
  const midLat = (startLngLat[1] + endLngLat[1]) / 2;

  const offset1 = 0.002;
  const wp1 = [midLng + offset1, midLat - offset1];
  const wp2 = [midLng - offset1, midLat + offset1];

  const offset2 = 0.004;
  const wp3 = [midLng + offset2, midLat - offset2];
  const wp4 = [midLng - offset2, midLat + offset2];

  // Route 2-5: Via different waypoints
  const route2Promise = fetchRoute([startLngLat, wp1, endLngLat]);
  const route3Promise = fetchRoute([startLngLat, wp2, endLngLat]);
  const route4Promise = fetchRoute([startLngLat, wp3, endLngLat]);
  const route5Promise = fetchRoute([startLngLat, wp4, endLngLat]);

  const results = await Promise.all([
    route1Promise,
    route2Promise,
    route3Promise,
    route4Promise,
    route5Promise
  ]);
  // Filter out any nulls
  return results.filter(r => r != null);
};

// Fetch pedestrian sensor locations
export const getSensorLocations = async () => {
  const url = `https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/pedestrian-counting-system-sensor-locations/records?limit=100`;
  const response = await fetch(url);
  const data = await response.json();
  return data.results;
};

// Fetch landmarks
export const getLandmarks = async () => {
  const url = `https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/landmarks-and-places-of-interest-including-schools-theatres-health-services-spor/records?limit=100`;
  const response = await fetch(url);
  const data = await response.json();
  return data.results;
};

// TODO: Change this when the backend is created
// Connect to local Python backend to process sensors along a route.
// Returns both the matched sensors and the route's aggregate sensory score
// (see backend_local/sensory_score.py for the calculation/thresholds).
export const getRouteSensors = async (coordinates) => {
  try {
    const response = await fetch('https://uhpblzw3lc.execute-api.ap-southeast-2.amazonaws.com/api/route-sensors', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ coordinates })
    });
    const data = await response.json();
    return {
      sensors: data.sensors || [],
      sensoryScore: data.sensory_score || { score: 50, label: 'Medium', sensor_count: 0 }
    };
  } catch (e) {
    console.error("Backend connection failed:", e);
    return { sensors: [], sensoryScore: { score: 50, label: 'Medium', sensor_count: 0 } };
  }
};
