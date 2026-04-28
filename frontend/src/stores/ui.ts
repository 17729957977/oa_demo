import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useUIStore = defineStore('ui', () => {
  // Theme state
  const isDark = ref(true)
  const propertyPanelOpen = ref(false)
  const propertyPanelWidth = ref(320)
  const activePanelTab = ref<'properties' | 'controls' | 'history'>('properties')

  // Computed for glassmorphism classes
  const glassClass = computed(() => ({
    glass: true,
    'dark': isDark.value,
  }))

  // Actions
  function togglePropertyPanel() {
    propertyPanelOpen.value = !propertyPanelOpen.value
  }

  function setPanelWidth(width: number) {
    propertyPanelWidth.value = Math.max(240, Math.min(480, width))
  }

  function setActivePanelTab(tab: 'properties' | 'controls' | 'history') {
    activePanelTab.value = tab
  }

  function toggleTheme() {
    isDark.value = !isDark.value
    // In future, could sync with Naive UI theme
    if (!isDark.value) {
      document.documentElement.classList.remove('dark')
    } else {
      document.documentElement.classList.add('dark')
    }
  }

  return {
    // State
    isDark,
    propertyPanelOpen,
    propertyPanelWidth,
    activePanelTab,
    glassClass,

    // Actions
    togglePropertyPanel,
    setPanelWidth,
    setActivePanelTab,
    toggleTheme,
  }
})
