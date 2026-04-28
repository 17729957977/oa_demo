import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/LoginView.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      component: () => import('../views/AppLayout.vue'),
      children: [
        { path: '', redirect: '/templates' },
        { path: 'templates', name: 'templates', component: () => import('../views/TemplateListView.vue') },
        {
          path: 'templates/:id/new',
          name: 'instance-new',
          component: () => import('../views/InstanceFormView.vue'),
        },
        { path: 'instances', name: 'instances', component: () => import('../views/InstanceListView.vue') },
        { path: 'instances/:id', name: 'instance-detail', component: () => import('../views/InstanceDetailView.vue') },
        { path: 'audit-logs', name: 'audit-logs', component: () => import('../views/AuditLogView.vue') },
        {
          path: 'flow-design',
          name: 'flow-design',
          component: () => import('../views/FlowDesignView.vue'),
        },
        {
          path: 'template-management',
          name: 'template-management',
          component: () => import('../views/TemplateManagementView.vue'),
        },
        {
          path: 'prd/flow-category-prototype',
          name: 'prd-flow-category-prototype',
          component: () => import('../views/prd/FlowCategoryPrototypeView.vue'),
        },
        {
          path: 'prd/address-book-prototype',
          name: 'prd-address-book-prototype',
          component: () => import('../views/prd/AddressBookPrototypeView.vue'),
        },
      ],
    },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.public) return true
  if (!auth.token) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (!auth.user) {
    try {
      await auth.loadMe()
    } catch {
      auth.logout()
      return { name: 'login', query: { redirect: to.fullPath } }
    }
  }
  return true
})

export default router
