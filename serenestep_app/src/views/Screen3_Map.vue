<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import mapboxgl from 'mapbox-gl'
import { getMapboxToken, getDirections, getRouteSensors, getLandmarks } from '../services/api'

const router = useRouter()
const route = useRoute()
const mapContainer = ref(null)
let map = null
const error = ref('')
const sensoryScore = ref(null)
const routeSummary = ref(null) // { duration (s), distance (m) } for the selected route

const SENSORY_LABEL_TO_PILL_COLOR = {
  Low: 'green',
  Medium: 'yellow',
  High: 'red'
}

// Same wording as Screen2_Routes.vue's CROWD_STATUS_BY_LABEL, so a route
// never gets called something different between the list and this screen.
const SENSORY_LABEL_TO_STATUS_WORD = {
  Low: 'Quiet',
  Medium: 'Moderate',
  High: 'Busy'
}

const formatDuration = (seconds) => {
  const min = Math.round(seconds / 60)
  return `${min} min`
}

const formatDistance = (meters) => {
  return `${(meters / 1000).toFixed(2)} km`
}

onMounted(async () => {
  const { slng, slat, elng, elat, routeIndex } = route.query
  if (!slng || !slat || !elng || !elat) {
    error.value = "Missing coordinates.";
    return;
  }

  const token = getMapboxToken();
  if (!token) {
    error.value = "Missing Mapbox API Key.";
    return;
  }
  
  mapboxgl.accessToken = token;

  const start = [parseFloat(slng), parseFloat(slat)]
  const end = [parseFloat(elng), parseFloat(elat)]
  const selectedIndex = parseInt(routeIndex || '0')

  try {
    const routes = await getDirections(start, end)
    const selectedRoute = routes[selectedIndex]
    
    if (!selectedRoute) {
      error.value = "Route not found.";
      return;
    }

    routeSummary.value = { duration: selectedRoute.duration, distance: selectedRoute.distance }

    // Initialize Map
    map = new mapboxgl.Map({
      container: mapContainer.value,
      style: 'mapbox://styles/mapbox/dark-v11', // Dark theme map
      center: start,
      zoom: 14
    })

    // Force map to resize after initial render in case container was 0 height
    setTimeout(() => {
      if (map) map.resize();
    }, 100);

    map.on('load', async () => {
      // Fit bounds to route
      const coordinates = selectedRoute.geometry.coordinates;
      const bounds = new mapboxgl.LngLatBounds(coordinates[0], coordinates[0]);
      for (const coord of coordinates) {
        bounds.extend(coord);
      }
      map.fitBounds(bounds, { padding: 50 });

      // Add route line
      map.addSource('route', {
        type: 'geojson',
        data: {
          type: 'Feature',
          properties: {},
          geometry: selectedRoute.geometry
        }
      });
      map.addLayer({
        id: 'route',
        type: 'line',
        source: 'route',
        layout: {
          'line-join': 'round',
          'line-cap': 'round'
        },
        paint: {
          'line-color': '#3b82f6', // primary color
          'line-width': 6,
          'line-opacity': 0.8
        }
      });

      // Add start and end markers
      new mapboxgl.Marker({ color: '#10b981' }).setLngLat(start).addTo(map);
      new mapboxgl.Marker({ color: '#ef4444' }).setLngLat(end).addTo(map);

      // Fetch and plot sensors and landmarks
      await plotSensors(coordinates);
      await plotLandmarks();
    })

  } catch (err) {
    console.error(err)
    error.value = "Failed to load map data."
  }
})

const plotSensors = async (routeCoordinates) => {
  try {
    const { sensors, sensoryScore: score } = await getRouteSensors(routeCoordinates);
    sensoryScore.value = score;

    const features = sensors.map(sensor => {
      const count = sensor.extrapolated_count || 0;
      let color = '#10b981'; // Green (low)
      if (count > 5) color = '#f59e0b'; // Yellow (med)
      if (count > 20) color = '#ef4444'; // Red (high)

      return {
        type: 'Feature',
        geometry: {
          type: 'Point',
          coordinates: [sensor.longitude, sensor.latitude]
        },
        properties: {
          id: sensor.location_id,
          name: sensor.sensor_description,
          count: count.toFixed(1),
          color: color,
          extrapolated: sensor.spatial_extrapolated
        }
      }
    });

    map.addSource('sensors', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: features
      }
    });

    map.addLayer({
      id: 'sensor-points',
      type: 'circle',
      source: 'sensors',
      paint: {
        'circle-radius': 8,
        'circle-color': ['get', 'color'],
        'circle-opacity': 0.8,
        'circle-stroke-width': 2,
        'circle-stroke-color': '#ffffff'
      }
    });

    // Add popup on click
    map.on('click', 'sensor-points', (e) => {
      const coordinates = e.features[0].geometry.coordinates.slice();
      const props = e.features[0].properties;
      const warning = props.extrapolated ? '<br><small>(Spatially Extrapolated)</small>' : '';
      const description = `<strong>${props.name}</strong><br>Past 20m Avg: ${props.count}/min ${warning}`;
      
      new mapboxgl.Popup()
        .setLngLat(coordinates)
        .setHTML(description)
        .addTo(map);
    });

    // Change cursor
    map.on('mouseenter', 'sensor-points', () => {
      map.getCanvas().style.cursor = 'pointer';
    });
    map.on('mouseleave', 'sensor-points', () => {
      map.getCanvas().style.cursor = '';
    });

  } catch(e) {
    console.error("Failed to fetch sensor data", e);
  }
}

const plotLandmarks = async () => {
  try {
    const landmarks = await getLandmarks();
    const features = landmarks
      .filter(l => l.co_ordinates && l.co_ordinates.lon && l.co_ordinates.lat)
      .map(l => ({
        type: 'Feature',
        geometry: {
          type: 'Point',
          coordinates: [l.co_ordinates.lon, l.co_ordinates.lat]
        },
        properties: {
          name: l.feature_name,
          theme: l.theme || ''
        }
      }));

    map.addSource('landmarks', {
      type: 'geojson',
      data: {
        type: 'FeatureCollection',
        features: features
      }
    });

    map.addLayer({
      id: 'landmark-points',
      type: 'circle',
      source: 'landmarks',
      paint: {
        'circle-radius': 6,
        'circle-color': '#1976d2',
        'circle-opacity': 0.7,
        'circle-stroke-width': 1,
        'circle-stroke-color': '#ffffff'
      }
    });

    map.on('click', 'landmark-points', (e) => {
      const coordinates = e.features[0].geometry.coordinates.slice();
      const props = e.features[0].properties;
      const description = `<strong>${props.name}</strong><br><em>${props.theme}</em>`;
      
      new mapboxgl.Popup()
        .setLngLat(coordinates)
        .setHTML(description)
        .addTo(map);
    });

    map.on('mouseenter', 'landmark-points', () => {
      map.getCanvas().style.cursor = 'pointer';
    });
    map.on('mouseleave', 'landmark-points', () => {
      map.getCanvas().style.cursor = '';
    });
  } catch(e) {
    console.error("Failed to fetch landmarks", e);
  }
}

onUnmounted(() => {
  if (map) map.remove()
})
</script>

<template>
  <main class="screen-content map-wrapper">
    <!-- Overlay UI -->
    <header class="ui-overlay">
      
      <section class="header-overlay-content">
        <button class="btn-text-back" @click="router.back()">← Back</button>
        
        <article class="route-info-box">
          <span class="text-caption">CALMER ROUTE</span>
          <h2>Route {{ String.fromCharCode(65 + parseInt(route.query.displayIndex ?? route.query.routeIndex ?? 0)) }} &middot; {{ sensoryScore ? (SENSORY_LABEL_TO_STATUS_WORD[sensoryScore.label] || 'Moderate') : '' }}</h2>
          <p v-if="routeSummary" class="subtitle text-muted">{{ formatDuration(routeSummary.duration) }} &middot; {{ formatDistance(routeSummary.distance) }}</p>
          
          <div v-if="sensoryScore" class="sensory-load-pill">
            <span :class="['pill-color', SENSORY_LABEL_TO_PILL_COLOR[sensoryScore.label] || 'yellow']"></span>
            <strong>{{ Math.round(sensoryScore.score) }}/100</strong> <span class="text-muted">{{ sensoryScore.label }} sensory load</span>
          </div>


        </article>
      </section>
    </header>

    <!-- Map container -->
    <div ref="mapContainer" class="map-container"></div>
    
    <div v-if="error" class="error-msg">
      {{ error }}
    </div>

    <!-- Bottom Action -->
    <nav class="bottom-action">
      <button class="btn btn-secondary full-width">⌖ Find quiet space near me</button>
    </nav>
  </main>
</template>

<style scoped>
.map-wrapper {
  padding: 0;
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 400px; /* Fallback min-height to guarantee map renders, don't remove this */
}

.map-container {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  width: 100%;
  height: 100%;
}

.ui-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  z-index: 10;
  pointer-events: none;
}

.ui-overlay > * {
  pointer-events: auto;
}

.header-overlay-content {
  padding: 1rem 1.5rem;
  background: linear-gradient(to bottom, rgba(255,255,255,1) 0%, rgba(255,255,255,0.9) 70%, rgba(255,255,255,0) 100%);
}

.btn-text-back {
  background: none;
  border: none;
  color: var(--text-color);
  font-weight: 600;
  font-size: 1rem;
  padding: 0;
  margin-bottom: 1rem;
  cursor: pointer;
}

.route-info-box h2 {
  font-size: 1.5rem;
  font-weight: 800;
  margin: 0.25rem 0;
  letter-spacing: -0.02em;
}

.route-info-box .subtitle {
  font-size: 0.9rem;
  margin: 0 0 1rem 0;
}

.sensory-load-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  background: var(--surface-color);
  padding: 0.25rem 0.75rem 0.25rem 0.25rem;
  border-radius: 20px;
  font-size: 0.85rem;
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
  margin-bottom: 1rem;
}

.pill-color {
  width: 32px;
  height: 16px;
  border-radius: 8px;
}
.pill-color.green { background: var(--status-low); }
.pill-color.yellow { background: var(--status-med); }
.pill-color.red { background: var(--status-high); }

.warning-box {
  background: #fffdf5;
  border: 1px solid #f59e0b;
  border-radius: 12px;
  padding: 0.75rem 1rem;
  display: flex;
  align-items: center;
  gap: 1rem;
  box-shadow: 0 4px 12px rgba(245, 158, 11, 0.15);
}

.warning-icon {
  color: #f59e0b;
  font-size: 1.2rem;
  font-weight: bold;
}

.warning-text {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.warning-text strong {
  font-size: 0.9rem;
  color: var(--text-color);
}

.warning-text span {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.arrow {
  color: #f59e0b;
  font-size: 1.2rem;
}

.bottom-action {
  position: absolute;
  bottom: 1.5rem;
  left: 1.5rem;
  right: 1.5rem;
  z-index: 10;
}

.btn-secondary {
  background: #007f73; /* Teal */
  color: white;
  box-shadow: 0 4px 15px rgba(0, 127, 115, 0.3);
}

.full-width {
  width: 100%;
}

.error-msg {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  background: rgba(239, 68, 68, 0.9);
  color: white;
  padding: 1rem 2rem;
  border-radius: 8px;
  z-index: 20;
}
</style>
