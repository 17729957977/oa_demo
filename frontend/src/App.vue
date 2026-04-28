<script setup lang="ts">
import { RouterView } from 'vue-router'
import { NConfigProvider, NDialogProvider, NMessageProvider } from 'naive-ui'
// Note: UI store is imported in main.ts via side effects for global theme/pinia reactivity
// We avoid importing here to prevent unused variable linting in strict TS config
</script>

<template>
  <NConfigProvider :theme="null" class="h-screen overflow-hidden">
    <NDialogProvider>
      <NMessageProvider>
        <div class="h-screen flex flex-col bg-[var(--bg-darker)] text-[var(--text-primary)]">
          <RouterView />
        </div>
      </NMessageProvider>
    </NDialogProvider>
  </NConfigProvider>
</template>

<style>
/* Ensure full height and dark theme base */
html, body, #app {
  height: 100%;
  margin: 0;
  overflow: hidden;
  background: var(--bg-darker);
}

.n-config-provider {
  height: 100%;
}
</style>
