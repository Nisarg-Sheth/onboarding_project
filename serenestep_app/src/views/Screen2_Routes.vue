<script setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { getDirections, getRouteSensors } from '../services/api'

const router = useRouter()
const route = useRoute()

const routes = ref([])
const loading = ref(true)
const error = ref('')
// originalIndex of whichever route has the shortest duration. Shown as a
// "Fastest" tag - unless that same route is already the quietest (index 0,
// tagged "Recommended"), in which case we don't double-tag it.
const fastestOriginalIndex = ref(null)

onMounted(async () => {
  const { slng, slat, elng, elat } = route.query
  if (!slng || !slat || !elng || !elat) {
    error.value = "Missing coordinates. Please return to start.";
    loading.value = false;
    return;
  }

  try {
    const start = [parseFloat(slng), parseFloat(slat)]
    const end = [parseFloat(elng), parseFloat(elat)]
    
    // Fetch 5 routes from Mapbox
    const fetchedRoutes = await getDirections(start, end)
    
    // Fetch crowd data and the backend-computed sensory score for each route.
    // originalIndex is preserved so navigation still points at the right
    // route in Screen3_Map.vue, which re-fetches the same 5 routes from
    // Mapbox independently (in getDirections' original, unsorted order).
    const crowdPromises = fetchedRoutes.map(async (r, originalIndex) => {
      const { sensors, sensoryScore } = await getRouteSensors(r.geometry.coordinates);
      return { ...r, sensoryScore, sensorCount: sensors.length, originalIndex };
    });

    const scoredRoutes = await Promise.all(crowdPromises);

    // Rank by sensory load (quietest first); when two routes tie on score,
    // prefer the shorter one (duration is in seconds, from Mapbox).
    // Compare ROUNDED scores (same rounding as the displayed "NN/100"), not
    // the raw backend value - otherwise two routes that visually show the
    // same score (e.g. both "69/100" from underlying 68.6 vs 69.4) would
    // never be treated as tied, and the duration tie-break would silently
    // never trigger even though the screen shows identical scores.
    scoredRoutes.sort((a, b) => {
      const scoreDiff = Math.round(a.sensoryScore.score) - Math.round(b.sensoryScore.score);
      if (scoreDiff !== 0) return scoreDiff;
      return a.duration - b.duration;
    });

    routes.value = scoredRoutes;

    // Fastest by raw duration, independent of the sensory-load sort above.
    // scoredRoutes is already sorted by score, so a duration tie is broken
    // in favor of whichever of the tied routes has the better sensory score.
    fastestOriginalIndex.value = scoredRoutes.reduce(
      (fastest, r) => (r.duration < fastest.duration ? r : fastest)
    ).originalIndex;
  } catch (err) {
    console.error(err)
    error.value = "Failed to fetch routes. Please check API key and connection."
  } finally {
    loading.value = false
  }
})

const selectRoute = (selectedRouteIndex, displayIndex) => {
  router.push({
    name: 'map',
    query: {
      ...route.query,
      routeIndex: selectedRouteIndex, // position in Mapbox's original fetch order - used to re-select the correct route's data
      displayIndex // position in this (sorted) list - used only for the "Route A/B/C" label, so it matches what was shown here
    }
  })
}

const formatDuration = (seconds) => {
  const min = Math.round(seconds / 60)
  return `${min} min`
}

const formatDistance = (meters) => {
  return `${(meters / 1000).toFixed(2)} km`
}

// Maps the backend's Low/Medium/High sensory label (see
// backend_local/sensory_score.py) to this screen's display copy/color.
// Keeping classification itself sourced from the backend means this screen
// and the map detail screen never disagree on a route's sensory band.
const CROWD_STATUS_BY_LABEL = {
  Low: { text: 'Low', label: 'Quiet', class: 'pill-green', color: 'var(--status-low)' },
  Medium: { text: 'Medium', label: 'Moderate', class: 'pill-yellow', color: 'var(--status-med)' },
  High: { text: 'High', label: 'Busy', class: 'pill-red', color: 'var(--status-high)' },
}

const getCrowdStatus = (sensoryLabel) => {
  return CROWD_STATUS_BY_LABEL[sensoryLabel] || CROWD_STATUS_BY_LABEL.Medium;
}
</script>

<template>
  <main class="screen-content">

    <section class="main-content">
      <button class="btn-text-back" @click="router.push('/')">← Back</button>

      <header class="header-text">
        <span class="text-caption">ROUTE OPTIONS</span>
        <h2>{{ routes.length }} routes found</h2>
        <p class="subtitle">Ranked by sensory load, not speed.</p>
      </header>

      <div v-if="loading" class="loader-container">
        <div class="spinner"></div>
        <p>Analyzing optimal paths...</p>
      </div>

      <div v-else-if="error" class="error-msg">
        {{ error }}
      </div>

      <div v-else class="routes-list">
        <article
          v-for="(r, index) in routes"
          :key="r.originalIndex"
          class="route-card"
          @click="selectRoute(r.originalIndex, index)"
        >
          <header class="route-header">
            <h3>Route {{ String.fromCharCode(65 + index) }} &middot; {{ getCrowdStatus(r.sensoryScore.label).label }}</h3>
            <div class="route-header-right">
              <span :class="['status-pill', getCrowdStatus(r.sensoryScore.label).class]"></span>
              <span class="arrow">›</span>
            </div>
          </header>

          <div class="progress-bar-container">
            <div class="progress-bar-fill" :style="{ width: r.sensoryScore.score + '%', backgroundColor: getCrowdStatus(r.sensoryScore.label).color }"></div>
          </div>

          <div class="sensory-load-text" :style="{ color: getCrowdStatus(r.sensoryScore.label).color }">
            <strong>Sensory load {{ Math.round(r.sensoryScore.score) }}/100</strong>
            <span v-if="index === 0" class="recommended-text">Recommended</span>
            <span v-else-if="r.originalIndex === fastestOriginalIndex" class="fastest-text">Fastest</span>
          </div>

          <footer class="route-details">
            <p><strong>{{ formatDuration(r.duration) }}</strong> &middot; {{ formatDistance(r.distance) }}</p>
            <p class="text-muted small-text">Via {{ r.legs[0].summary || 'Melbourne CBD' }}</p>
          </footer>
        </article>
      </div>
    </section>
  </main>
</template>

<style scoped>

.main-content {
  padding-top: 1rem;
  flex: 1;
}

.btn-text-back {
  background: none;
  border: none;
  color: var(--text-color);
  font-weight: 600;
  font-size: 1rem;
  padding: 0;
  margin-bottom: 2rem;
  cursor: pointer;
}

.header-text {
  margin-bottom: 2rem;
}

h2 {
  font-size: 1.8rem;
  font-weight: 800;
  margin: 0.25rem 0;
  letter-spacing: -0.02em;
}

.subtitle {
  color: var(--text-muted);
  font-size: 0.95rem;
  margin: 0;
}

.routes-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.route-card {
  background: var(--surface-color);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  padding: 1.25rem;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.route-card:hover {
  border-color: var(--primary-color);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
}

.route-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.route-header h3 {
  margin: 0;
  font-size: 1.1rem;
  color: var(--text-color);
  font-weight: 700;
}

.route-header-right {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.status-pill {
  width: 32px;
  height: 16px;
  border-radius: 8px;
}

.pill-green { background: var(--status-low); }
.pill-yellow { background: var(--status-med); }
.pill-red { background: var(--status-high); }

.arrow {
  color: var(--text-muted);
  font-size: 1.2rem;
  font-weight: 300;
}

.progress-bar-container {
  width: 100%;
  height: 6px;
  background: #e2e8f0;
  border-radius: 3px;
  position: relative;
  overflow: hidden;
}

.progress-bar-fill {
  position: absolute;
  left: 0;
  top: 0;
  height: 100%;
  border-radius: 3px;
}

.sensory-load-text {
  font-size: 0.85rem;
  display: flex;
  justify-content: space-between;
}

.recommended-text {
  color: var(--primary-color);
  font-weight: 700;
}

.fastest-text {
  color: var(--text-muted);
  font-weight: 700;
}

.route-details p {
  margin: 0;
  font-size: 0.95rem;
  color: var(--text-color);
}

.small-text {
  font-size: 0.85rem !important;
  margin-top: 0.25rem !important;
}

.loader-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 30vh;
}
.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--border-color);
  border-top-color: var(--primary-color);
  border-radius: 50%;
  animation: spin 1s linear infinite;
  margin-bottom: 1rem;
}
@keyframes spin { to { transform: rotate(360deg); } }
.error-msg {
  color: var(--danger-color);
  background: rgba(239, 68, 68, 0.1);
  padding: 1rem;
  border-radius: 8px;
  border: 1px solid var(--danger-color);
  text-align: center;
}
</style>
