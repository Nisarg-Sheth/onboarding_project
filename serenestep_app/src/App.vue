<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()

const stepNumber = computed(() => {
  if (route.name === 'routes') return 2;
  if (route.name === 'map') return 3;
  return 1; // default to 1 for start or unknown
})
</script>

<template>
  <header class="top-bar">
    <div class="brand">
      <span class="brand-icon">⚡</span>
      <strong>SereneStep</strong>
    </div>
    <div class="step-badge" v-if="stepNumber">{{ stepNumber }}/3</div>
  </header>
  <main class="app-main">
    <router-view v-slot="{ Component }">
      <transition name="fade" mode="out-in">
        <component :is="Component" />
      </transition>
    </router-view>
  </main>
</template>

<style scoped>
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1rem 1.5rem;
  background: var(--surface-color);
  box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  z-index: 20;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 1.1rem;
}

.brand-icon {
  background: var(--primary-color);
  color: white;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.8rem;
}

.step-badge {
  background: #e6f3f8;
  color: var(--primary-color);
  padding: 0.25rem 0.75rem;
  border-radius: 12px;
  font-size: 0.85rem;
  font-weight: 700;
}

.app-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: visible;
}

/* Page Transition  these make the application look cool!!!!!*/
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}

.fade-enter-from {
  opacity: 0;
  transform: translateY(10px);
}

.fade-leave-to {
  opacity: 0;
  transform: translateY(-10px);
}
</style>
