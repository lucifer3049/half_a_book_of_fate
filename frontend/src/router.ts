/**
 * 路由（tasks T127；FR-055、FR-069；R-16）：HTML5 history 模式；`/bazi` 為八字命盤頁，
 * `/` 轉址到 `/bazi`。路由不帶任何參數，出生資料不會出現在路徑、查詢字串或片段。
 */
import {
  createRouter,
  createWebHistory,
  type RouteRecordRaw,
  type RouterHistory,
} from 'vue-router';
import BaziPage from './pages/BaziPage.vue';

export const routes: readonly RouteRecordRaw[] = [
  { path: '/', redirect: '/bazi' },
  { path: '/bazi', name: 'bazi', component: BaziPage },
];

export function createAppRouter(
  history: RouterHistory = createWebHistory(import.meta.env.BASE_URL),
) {
  return createRouter({ history, routes: [...routes] });
}
