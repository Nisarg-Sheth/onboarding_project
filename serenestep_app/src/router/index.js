import { createRouter, createWebHistory } from 'vue-router'
import Screen1_Start from '../views/Screen1_Start.vue'
import Screen2_Routes from '../views/Screen2_Routes.vue'
import Screen3_Map from '../views/Screen3_Map.vue'

// This is essentially our navigator between screens. 

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'start',
      component: Screen1_Start
    },
    {
      path: '/routes',
      name: 'routes',
      component: Screen2_Routes,
      // We will pass start and end coordinates via query params
    },
    {
      path: '/map',
      name: 'map',
      component: Screen3_Map,
      // We will pass the selected route ID via query params
    }
  ]
})

export default router
