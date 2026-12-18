<template>
  <div class="app-shell">
    <router-view />
    <TabBar v-if="showTab" />
    <ToastHost />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import TabBar from './components/TabBar.vue'
import ToastHost from './components/ToastHost.vue'

const route = useRoute()
const showTab = computed(() => route.meta.tab === true)
</script>
