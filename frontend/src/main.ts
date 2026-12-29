import { createPinia } from 'pinia';
import { createApp } from 'vue';
import App from './App.vue';
import { createAppRouter } from './router';
import { useExplainStore } from './stores/explain';
import './styles/tokens.css';
import './styles/ink.css';

const pinia = createPinia();
createApp(App).use(pinia).use(createAppRouter()).mount('#app');
void useExplainStore(pinia).loadStatus();
