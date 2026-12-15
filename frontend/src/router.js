import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from './stores/auth.js'

// meta.guest:   only for visitors (logged-in users go to their home page)
// meta.auth:    needs a logged-in account
// meta.parent:  needs the parent area unlocked (PIN, if one is set)
// meta.role:    'parent' or 'teacher' only (the other role goes to its own home)
const routes = [
  { path: '/', name: 'landing', component: () => import('./views/LandingView.vue'), meta: { guest: true } },
  { path: '/signup', name: 'signup', component: () => import('./views/SignupView.vue'), meta: { guest: true } },
  { path: '/login', name: 'login', component: () => import('./views/LoginView.vue'), meta: { guest: true } },
  { path: '/forgot', name: 'forgot', component: () => import('./views/ForgotView.vue') },
  { path: '/reset/:uid/:token', name: 'reset', component: () => import('./views/ResetView.vue') },
  { path: '/pricing', name: 'pricing', component: () => import('./views/PricingView.vue') },
  { path: '/teachers', name: 'teachers', component: () => import('./views/TeachersView.vue') },
  { path: '/privacy', name: 'privacy', component: () => import('./views/PrivacyView.vue') },
  { path: '/terms', name: 'terms', component: () => import('./views/TermsView.vue') },

  { path: '/who', name: 'who', component: () => import('./views/WhoView.vue'), meta: { auth: true, role: 'parent' } },
  { path: '/pin', name: 'pin', component: () => import('./views/PinView.vue'), meta: { auth: true, role: 'parent' } },
  {
    path: '/parent',
    name: 'parent',
    component: () => import('./views/ParentView.vue'),
    meta: { auth: true, parent: true, role: 'parent' },
  },
  {
    path: '/parent/children/:id',
    name: 'stats',
    component: () => import('./views/StatsView.vue'),
    meta: { auth: true, parent: true, role: 'parent' },
  },
  {
    path: '/teacher',
    name: 'teacher',
    component: () => import('./views/TeacherView.vue'),
    meta: { auth: true, role: 'teacher' },
  },
  // Bundles: parents (behind the PIN) and teachers. Never for a child's session.
  {
    path: '/printables',
    name: 'printables',
    component: () => import('./views/PrintablesView.vue'),
    meta: { auth: true, parent: true },
  },
  {
    path: '/printables/:id',
    name: 'bundle-print',
    component: () => import('./views/BundlePrintView.vue'),
    meta: { auth: true, parent: true },
  },
  { path: '/teacher/letter', name: 'letter', component: () => import('./views/LetterView.vue') },

  { path: '/progress', redirect: '/parent' },
  { path: '/stats', redirect: '/parent' },
  { path: '/practice', name: 'practice-home', redirect: () => `/practice/${useAuth().activeChild?.grade || 'K'}` },
  { path: '/practice/:grade', name: 'skills', component: () => import('./views/SkillPickerView.vue') },
  { path: '/worksheet/:id', name: 'worksheet', component: () => import('./views/WorksheetView.vue') },
  { path: '/worksheet/:id/results', name: 'results', component: () => import('./views/ResultsView.vue') },
  { path: '/print', name: 'print-builder', component: () => import('./views/PrintBuilderView.vue') },
  { path: '/print/:id', name: 'print', component: () => import('./views/PrintView.vue') },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('./views/NotFoundView.vue') },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
  const auth = useAuth()
  if (!auth.loaded) await auth.fetchMe()
  if (to.meta.guest && auth.isAuthed) return auth.home
  if (to.meta.auth && !auth.isAuthed) return { name: 'login', query: { next: to.fullPath } }
  if (to.meta.role && auth.isAuthed && auth.user.role !== to.meta.role) return auth.home
  if (to.meta.parent && !auth.unlocked) return { name: 'pin', query: { next: to.fullPath } }
  return true
})

export default router
