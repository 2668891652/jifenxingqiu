<template>
  <div class="app-shell">
    <router-view />
    <TabBar v-if="showTab" />
    <AnnouncementPopup />
    <ToastHost />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AnnouncementPopup from './components/AnnouncementPopup.vue'
import TabBar from './components/TabBar.vue'
import ToastHost from './components/ToastHost.vue'

const route = useRoute()
const showTab = computed(() => route.meta.tab === true)
</script>
