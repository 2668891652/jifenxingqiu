<template>
  <div class="page no-tab settings-page">
    <NavBar title="个人资料与安全" />
    <SettingsProfileSection />
    <SettingsIdentitySection />
    <SettingsLoginPasswordSection />
    <SettingsPayPasswordSection />
  </div>
</template>

<script setup>
import NavBar from '../components/NavBar.vue'
import SettingsIdentitySection from '../components/settings/SettingsIdentitySection.vue'
import SettingsLoginPasswordSection from '../components/settings/SettingsLoginPasswordSection.vue'
import SettingsPayPasswordSection from '../components/settings/SettingsPayPasswordSection.vue'
import SettingsProfileSection from '../components/settings/SettingsProfileSection.vue'
</script>

<style scoped>
.settings-page {
  padding-bottom: 48px;
}
</style>
