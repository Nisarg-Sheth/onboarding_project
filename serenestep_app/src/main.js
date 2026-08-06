import { createApp } from 'vue'
import './style.css'
import App from './App.vue'
import router from './router'
import 'mapbox-gl/dist/mapbox-gl.css' // Import Mapbox CSS globally

const app = createApp(App)

app.use(router)

app.mount('#app')
