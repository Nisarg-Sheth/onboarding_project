<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { geocodeAddress } from '../services/api'

const router = useRouter()
const startQuery = ref('')
const endQuery = ref('')
const startSuggestions = ref([])
const endSuggestions = ref([])
const startPoint = ref(null)
const endPoint = ref(null)

const isSearchingStart = ref(false)
const isSearchingEnd = ref(false)

let startTimeout = null;
const onStartInput = () => {
  clearTimeout(startTimeout);
  startPoint.value = null; // Reset selection
  if (!startQuery.value) {
    startSuggestions.value = [];
    return;
  }
  startTimeout = setTimeout(async () => {
    isSearchingStart.value = true;
    try {
      startSuggestions.value = await geocodeAddress(startQuery.value);
    } catch (e) {
      console.error(e);
      if (e.message.includes("Mapbox API Key not found")) {
        alert("Please set VITE_MAPBOX_API_KEY in .env file");
      }
    } finally {
      isSearchingStart.value = false;
    }
  }, 500)
}

let endTimeout = null;
const onEndInput = () => {
  clearTimeout(endTimeout);
  endPoint.value = null; // Reset selection
  if (!endQuery.value) {
    endSuggestions.value = [];
    return;
  }
  endTimeout = setTimeout(async () => {
    isSearchingEnd.value = true;
    try {
      endSuggestions.value = await geocodeAddress(endQuery.value);
    } catch (e) {
      console.error(e);
      if (e.message.includes("Mapbox API Key not found")) {
        alert("Please set VITE_MAPBOX_API_KEY in .env file");
      }
    } finally {
      isSearchingEnd.value = false;
    }
  }, 500)
}

const selectStart = (feature) => {
  startPoint.value = feature.center; // [lng, lat]
  startQuery.value = feature.place_name;
  startSuggestions.value = [];
}

const selectEnd = (feature) => {
  endPoint.value = feature.center;
  endQuery.value = feature.place_name;
  endSuggestions.value = [];
}

const findRoutes = () => {
  if (startPoint.value && endPoint.value) {
    router.push({
      name: 'routes',
      query: {
        slng: startPoint.value[0],
        slat: startPoint.value[1],
        elng: endPoint.value[0],
        elat: endPoint.value[1],
      }
    })
  } else {
    alert("Please select valid start and destination from suggestions.");
  }
}
</script>

<template>
  <main class="screen-content">

    <section class="main-content">
      <header class="header-text">
        <span class="text-caption">MELBOURNE CBD</span>
        <h2>Plan a calmer trip</h2>
        <p class="subtitle">Choose a route that feels manageable today.</p>
      </header>

      <div class="input-group relative">
        <label class="text-caption">FROM</label>
        <div class="input-with-icon">
          <span class="dot dot-blue"></span>
          <input 
            v-model="startQuery" 
            @input="onStartInput"
            class="input-field grey-input" 
            type="text" 
            placeholder="e.g. Swanston Street" 
          />
        </div>
        <ul v-if="startSuggestions.length" class="suggestions">
          <li 
            v-for="s in startSuggestions" 
            :key="s.id" 
            class="suggestion-item"
            @click="selectStart(s)"
          >
            {{ s.place_name }}
          </li>
        </ul>
        <span v-if="isSearchingStart" class="loading-text">Searching...</span>
      </div>

      <div class="input-group relative">
        <label class="text-caption">TO</label>
        <div class="input-with-icon">
          <span class="dot dot-black"></span>
          <input 
            v-model="endQuery" 
            @input="onEndInput"
            class="input-field grey-input" 
            type="text" 
            placeholder="e.g. Collins St, Melbourne CBD" 
          />
        </div>
        <ul v-if="endSuggestions.length" class="suggestions">
          <li 
            v-for="s in endSuggestions" 
            :key="s.id" 
            class="suggestion-item"
            @click="selectEnd(s)"
          >
            {{ s.place_name }}
          </li>
        </ul>
        <span v-if="isSearchingEnd" class="loading-text">Searching...</span>
      </div>

      <button 
        @click="findRoutes" 
        class="btn btn-primary full-width action-btn"
        :disabled="!startPoint || !endPoint"
      >
        Find a list of calmer routes →
      </button>
    </section>
  </main>
</template>
<style scoped>

.main-content {
  padding-top: 2rem;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2rem; /* Increased general spacing */
}

.header-text {
  margin-bottom: 0.5rem; /* Reduced because gap is now handling spacing */
}

h2 {
  font-size: 2rem;
  font-weight: 800;
  margin: 0.5rem 0;
  letter-spacing: -0.03em;
}

.subtitle {
  color: var(--text-muted);
  font-size: 1rem;
  margin: 0;
}

.screen-content {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 0.75rem; /* Spacing between label and input */
}

.grey-input {
  background-color: var(--bg-color);
  border: none;
  border-radius: 12px;
  padding: 1.25rem 1rem 1.25rem 3rem; /* Increased padding and space for icon */
  font-weight: 500;
  font-size: 1.1rem; /* Larger font size */
  width: 100%; /* Full width */
}

.input-with-icon {
  position: relative;
  width: 100%;
}

.dot {
  position: absolute;
  left: 1.25rem;
  top: 50%;
  transform: translateY(-50%);
  width: 10px; /* Larger icon */
  height: 10px;
  border-radius: 50%;
}
.dot-blue { background: var(--primary-color); }
.dot-black { background: var(--text-color); }

.relative {
  position: relative;
}

.suggestions {
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: var(--surface-color);
  border: 2px solid var(--border-color);
  border-radius: 8px;
  margin-top: 4px;
  padding: 4px;
  list-style: none;
  max-height: 400px;
  overflow-y: auto;
  z-index: 20;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.4);
}

.suggestion-item {
  padding: 0.75rem 1rem;
  cursor: pointer;
  font-size: 0.9rem;
  border-bottom: 1px solid var(--border-color);
}

.suggestion-item:last-child {
  border-bottom: none;
}

.suggestion-item:hover {
  background: var(--surface-hover);
  color: var(--primary-color);
}

.loading-text {
  font-size: 0.8rem;
  color: var(--primary-color);
  margin-top: 4px;
}

.action-btn {
  margin-top: auto;
}
</style>
