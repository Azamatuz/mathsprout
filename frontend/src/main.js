import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router.js'
// Nunito, self-hosted: Vite copies the font files into our own build, so no
// request ever goes to Google Fonts (kids' IP addresses stay with us).
import '@fontsource-variable/nunito/wght.css'
import './styles/base.css'
import './styles/accounts.css'
import './styles/launch.css'
import './styles/print.css'

createApp(App).use(createPinia()).use(router).mount('#app')
