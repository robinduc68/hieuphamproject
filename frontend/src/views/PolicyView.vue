<template>
  <div class="policy-page">
    <h1 class="policy-title">{{ page.title }}</h1>
    <div class="policy-body rich-text" v-html="html" />
  </div>
</template>

<script setup>
// 4 trang chính sách ở chân trang (/chinh-sach-bao-mat, -doi-tra, -thanh-toan, -van-chuyen).
// Nội dung admin sửa trong trang admin → "Nội dung web" → "Trang chính sách"
// (site_settings key 'policy_pages'). File JSON chỉ là dự phòng khi API chưa có cấu hình.
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useSiteSettings } from '@/composables/useSiteSettings'
import { renderRichText } from '@/utils/richtext'
import FALLBACK from '@/data/policyPages.json'

const route = useRoute()
const { settings } = useSiteSettings()

const page = computed(() => {
  const slug = route.params.slug
  const saved = settings.value.policy_pages?.[slug]
  return saved?.content ? saved : (FALLBACK[slug] ?? { title: '', content: '' })
})
const html = computed(() => renderRichText(page.value.content))
</script>

<style scoped>
.policy-page {
  min-height: 80vh;
  background: var(--bg-gray);
  padding: var(--page-top) var(--page-x) 96px;
}

.policy-title {
  font-family: var(--font-display);
  font-size: 36px;
  font-weight: 700;
  letter-spacing: 4px;
  text-transform: uppercase;
  color: var(--brand-red);
  text-align: center;
  margin-bottom: 48px;
}

.policy-body {
  max-width: 860px;
  margin: 0 auto;   /* chữ, tiêu đề, danh sách: theo .rich-text như tab "Giao hàng & Đổi trả" */
}

@media (max-width: 768px) {
  .policy-page  { padding-bottom: 64px; }
  .policy-title { font-size: 26px; letter-spacing: 2px; margin-bottom: 32px; }
}
</style>
