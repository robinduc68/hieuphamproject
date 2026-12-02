<template>
  <div class="shop-page">

    <h1 class="page-title">{{ pageTitle }}</h1>

    <button class="filter-toggle" :aria-expanded="filtersOpen" @click="filtersOpen = !filtersOpen">
      BỘ LỌC
      <span v-if="selectedSlug" class="filter-toggle-count">1</span>
      <svg class="filter-toggle-caret" :class="{ open: filtersOpen }" viewBox="0 0 12 8" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M1 1l5 5 5-5"/></svg>
    </button>

    <div class="shop-layout">

      <!-- ── Sidebar ── -->
      <aside class="shop-sidebar" :class="{ 'is-open': filtersOpen }">

        <div class="filter-section">
          <h3 class="filter-title">BỘ LỌC</h3>

          <div v-if="catsLoading && !categories.length" class="cat-loading">Đang tải danh mục…</div>

          <div v-else class="category-list">
            <!-- Tất cả -->
            <label class="cat-item">
              <input type="checkbox" :checked="!selectedSlug" @change="select(null)" />
              <span>Tất cả</span>
            </label>

            <!-- Danh mục + danh mục con, lấy từ API -->
            <template v-for="cat in filterCats" :key="cat.id">
              <label class="cat-item">
                <input type="checkbox" :checked="selectedSlug === cat.slug" @change="select(cat.slug)" />
                <span>{{ cat.name }}</span>
              </label>
              <label
                v-for="sub in cat.subcategories"
                :key="sub.id"
                class="cat-item cat-sub"
              >
                <input type="checkbox" :checked="selectedSlug === sub.slug" @change="select(sub.slug)" />
                <span>{{ sub.name }}</span>
              </label>
            </template>

            <!-- Danh mục có trang riêng (Lụa tơ tằm) — link, không checkbox -->
            <RouterLink
              v-for="cat in directCats"
              :key="cat.id"
              :to="DIRECT_ROUTES[cat.slug]"
              class="lua-link"
            >Chọn mẫu {{ cat.name }}</RouterLink>
          </div>
        </div>

        <button class="btn-filter" @click="applyFilter">TÌM THEO BỘ LỌC</button>
        <button class="btn-reset" @click="resetFilters">BỎ BỘ LỌC</button>

      </aside>

      <!-- ── Main ── -->
      <main class="shop-main">

        <!-- Loading -->
        <div v-if="loading" class="product-grid">
          <div v-for="i in 12" :key="i" class="skeleton">
            <div class="skel-img" />
            <div class="skel-line" style="width:60%" />
            <div class="skel-line" style="width:40%" />
          </div>
        </div>

        <!-- Error -->
        <div v-else-if="error" class="feedback">
          <p>{{ error }}</p>
          <button class="btn-reset" @click="fetch">Thử lại</button>
        </div>

        <!-- Empty -->
        <div v-else-if="!products.length" class="feedback">
          <p>Không tìm thấy sản phẩm phù hợp.</p>
          <button class="btn-reset" @click="resetFilters">Bỏ bộ lọc</button>
        </div>

        <!-- Grid -->
        <div v-else class="product-grid">
          <RouterLink
            v-for="p in products"
            :key="p.id"
            :to="`/san-pham/${p.slug}`"
            class="product-card"
          >
            <div class="product-img-wrap" :class="{ 'has-photo': p.images && p.images.length }">
              <img
                v-if="p.images && p.images.length"
                :src="p.images[0].url"
                :alt="p.name"
                class="product-img"
              />
              <div v-else class="product-img-placeholder" :style="{ background: placeholderBg(p) }" />
              <span v-if="p.is_new" class="badge-new">Mới</span>
            </div>
            <p class="product-name">{{ p.name }}</p>
            <p class="product-price">
              {{ formatPrice(p.price) }}
              <span v-if="Number(p.compare_at_price) > Number(p.price)" class="product-price-old">
                {{ formatPrice(p.compare_at_price) }}
              </span>
            </p>
          </RouterLink>
        </div>

        <!-- Phân trang -->
        <div v-if="totalPages > 1" class="pagination">
          <button class="pg-btn" :disabled="params.page === 1" @click="goPage(params.page - 1)">←</button>
          <button
            v-for="n in pageNumbers" :key="n"
            class="pg-btn" :class="{ active: n === params.page }"
            @click="goPage(n)"
          >{{ n }}</button>
          <button class="pg-btn" :disabled="params.page === totalPages" @click="goPage(params.page + 1)">→</button>
        </div>

      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProducts }   from '@/composables/useProducts'
import { useCategories, resolveSlug, DIRECT_ROUTES } from '@/composables/useCategories'

const route  = useRoute()
const router = useRouter()

const { categories, loading: catsLoading } = useCategories()

const filtersOpen = ref(false)   // sidebar bộ lọc trên mobile

// Slug đang chọn — có thể là danh mục cha hoặc danh mục con
const selectedSlug = ref(route.query.category || null)
const searchTerm   = ref(route.query.search   || '')

const { products, total, loading, error, params, fetch } = useProducts({
  page:     Number(route.query.page) || 1,
  per_page: 12,
  // Đoán là danh mục cha để lần fetch đầu đã đúng cho trường hợp phổ biến;
  // khi danh mục nạp xong, applyFromRoute() sẽ chỉnh lại nếu là danh mục con.
  category: selectedSlug.value || undefined,
  search:   searchTerm.value   || undefined,
})

/**
 * Dựng params gọi API từ state hiện tại. Slug được phân giải theo cây danh mục:
 * là danh mục con thì gửi `subcategory`, còn lại gửi `category`.
 */
function buildParams(page) {
  const next = {
    page,
    per_page:    params.value.per_page,
    category:    undefined,
    subcategory: undefined,
    search:      searchTerm.value || undefined,
  }
  if (selectedSlug.value) {
    const { type } = resolveSlug(selectedSlug.value, categories.value)
    // type === null khi danh mục chưa nạp xong → tạm coi là danh mục cha
    if (type === 'subcategory') next.subcategory = selectedSlug.value
    else                        next.category    = selectedSlug.value
  }
  return next
}

/** Chỉ gán khi thực sự khác, tránh fetch lại thừa */
function setParams(next) {
  if (JSON.stringify(next) !== JSON.stringify(params.value)) params.value = next
}

/** Dựng lại params từ URL + cây danh mục hiện có */
function applyFromRoute() {
  selectedSlug.value = route.query.category || null
  searchTerm.value   = route.query.search   || ''
  setParams(buildParams(Number(route.query.page) || 1))
}

// Menu header điều hướng vào /cua-hang?category=… hoặc ?search=…
watch(() => [route.query.category, route.query.search, route.query.page], applyFromRoute)
// Danh mục nạp xong → phân giải lại slug (cha hay con)
watch(categories, applyFromRoute)

// ── Computed ──────────────────────────────────────────────────────────────
const filterCats = computed(() => categories.value.filter(c => !DIRECT_ROUTES[c.slug]))
const directCats = computed(() => categories.value.filter(c =>  DIRECT_ROUTES[c.slug]))

const pageTitle = computed(() => {
  if (searchTerm.value) return `KẾT QUẢ CHO “${searchTerm.value}”`
  const { category, subcategory } = resolveSlug(selectedSlug.value, categories.value)
  return (subcategory?.name || category?.name || 'Tất cả sản phẩm').toUpperCase()
})

const totalPages = computed(() => Math.ceil(total.value / params.value.per_page))
const pageNumbers = computed(() => {
  const pages = [], cur = params.value.page, last = totalPages.value
  for (let i = Math.max(1, cur - 2); i <= Math.min(last, cur + 2); i++) pages.push(i)
  return pages
})

// ── Actions ───────────────────────────────────────────────────────────────
/**
 * Đưa state lên URL rồi lọc luôn. Không chờ watcher vì nếu query không đổi
 * thì router.replace là no-op và watcher sẽ không chạy.
 */
function syncQuery(page = 1) {
  const q = {}
  if (selectedSlug.value) q.category = selectedSlug.value
  if (searchTerm.value)   q.search   = searchTerm.value
  if (page > 1)           q.page     = page
  router.replace({ query: q })
  setParams(buildParams(page))
}

// Tick vào là lọc luôn, không phải bấm nút mới thấy đổi
function select(slug) {
  selectedSlug.value = slug === selectedSlug.value ? null : slug
  syncQuery(1)
}

function applyFilter() {
  syncQuery(1)
}

function resetFilters() {
  selectedSlug.value = null
  searchTerm.value   = ''
  syncQuery(1)
}

function goPage(p) {
  syncQuery(p)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

// ── Helpers ───────────────────────────────────────────────────────────────
const COLORS = ['#D4B896','#A8C4BC','#C4A8B8','#B8C4A8','#C4B4A0','#A0B8C4']
function placeholderBg(p) {
  return COLORS[p.id % COLORS.length]
}

function formatPrice(price) {
  if (!price) return ''
  const num = Number(price)
  return num.toLocaleString('vi-VN') + ' đ'
}
</script>

<style scoped>
/* ── Tổng thể ── */
.shop-page {
  min-height: 80vh;
  background: var(--bg-gray);
  padding: var(--page-top) var(--page-x) 64px;
}

/* ── Tiêu đề ── */
.page-title {
  font-family: var(--font-display);
  font-size: 40px;
  font-weight: 700;
  letter-spacing: 4px;
  color: var(--brand-red);
  text-align: center;
  margin-bottom: 32px;
}

/* ── Layout ── */
.shop-layout {
  display: flex;
  gap: 28px;
  max-width: 1300px;
  margin: 0 auto;
  align-items: flex-start;
}

/* ── Sidebar ── */
.shop-sidebar {
  width: 300px;
  flex-shrink: 0;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  display: flex;
  flex-direction: column;
}

.filter-section { margin-bottom: 24px; }

.filter-title {
  font-family: var(--font-body);
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 2px;
  color: var(--brand-red);
  margin-bottom: 16px;
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.cat-loading {
  font-family: var(--font-body);
  font-size: 13px;
  color: var(--text-medium);
  padding: 8px 4px;
}

.cat-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 7px 4px;
  cursor: pointer;
  font-family: var(--font-body);
  font-size: 13px;
  color: var(--text-dark);
  transition: color var(--transition);
}
.cat-item:hover { color: var(--brand-red); }

.cat-item input[type="checkbox"] {
  accent-color: var(--brand-red);
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  cursor: pointer;
}

/* Sub-categories indent */
.cat-sub {
  padding-left: 24px;
}

/* Lụa Tơ Tằm link */
.lua-link {
  display: inline-block;
  margin-top: 8px;
  padding: 6px 4px;
  font-family: var(--font-body);
  font-size: 13px;
  color: var(--brand-red);
  text-decoration: underline;
  text-underline-offset: 3px;
  cursor: pointer;
  transition: opacity var(--transition);
}
.lua-link:hover { opacity: 0.7; }

/* Buttons */
.btn-filter {
  width: 100%;
  padding: 13px;
  background: var(--brand-red);
  border: none;
  border-radius: 999px;
  color: #fff;
  font-family: var(--font-body);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 2px;
  cursor: pointer;
  margin-bottom: 10px;
  transition: background var(--transition);
}
.btn-filter:hover { background: var(--brand-dark); }

.btn-reset {
  width: 100%;
  padding: 12px;
  background: #fff;
  border: 1.5px solid var(--brand-red);
  border-radius: 999px;
  color: var(--brand-red);
  font-family: var(--font-body);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 2px;
  cursor: pointer;
  transition: background var(--transition), color var(--transition);
}
.btn-reset:hover { background: var(--brand-red); color: #fff; }

/* ── Main ── */
.shop-main {
  flex: 1;
  min-width: 0;
}

/* ── Product grid 4 cột ── */
.product-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}

.product-card {
  display: block;
  text-decoration: none;
  color: inherit;
  cursor: pointer;
}

/* Khung cố định 2:3 cho mọi sản phẩm (danh sách lẫn vải/khăn/quần áo) */
.product-img-wrap {
  width: 100%;
  aspect-ratio: 2 / 3;
  border-radius: 10px;
  overflow: hidden;
  margin-bottom: 10px;
  position: relative;
  background: #e8e4dc;
  transition: transform var(--transition), box-shadow var(--transition);
}
.product-card:hover .product-img-wrap {
  transform: translateY(-3px);
  box-shadow: 0 8px 24px rgba(0,0,0,.12);
}

/* Có ảnh thật: nền trong suốt, ảnh co vừa khung theo tỷ lệ gốc, không cắt */
.product-img-wrap.has-photo { background: transparent; }
.product-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}
.product-img-placeholder {
  width: 100%;
  height: 100%;
}

.badge-new {
  position: absolute;
  top: 10px; left: 10px;
  background: var(--brand-red);
  color: #fff;
  font-family: var(--font-body);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 1.5px;
  text-transform: uppercase;
  padding: 4px 9px;
  border-radius: 2px;
}

.product-name {
  font-family: var(--font-body);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.5px;
  color: var(--text-dark);
  text-align: center;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.product-price {
  font-family: var(--font-body);
  font-size: 12px;
  color: var(--text-medium);
  text-align: center;
}

.product-price-old {
  margin-left: 6px;
  color: var(--text-light, #9a9a9a);
  text-decoration: line-through;
}

/* ── Skeleton ── */
.skel-img {
  aspect-ratio: 2 / 3;
  background: #e0ddd8;
  border-radius: 10px;
  margin-bottom: 10px;
  animation: pulse 1.5s ease infinite;
}
.skel-line {
  height: 11px;
  background: #e0ddd8;
  margin: 0 auto 7px;
  border-radius: 3px;
  animation: pulse 1.5s ease infinite;
}
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.45} }

/* ── Feedback ── */
.feedback {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  min-height: 40vh;
  color: var(--text-medium);
  font-size: 14px;
  text-align: center;
}
.feedback .btn-reset { width: auto; padding: 12px 32px; }

/* ── Pagination ── */
.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 4px;
  margin-top: 40px;
  padding-top: 32px;
  border-top: 1px solid #ddd;
}
.pg-btn {
  width: 38px; height: 38px;
  border: 1px solid #ddd;
  background: transparent;
  font-family: var(--font-body);
  font-size: 12px;
  color: var(--text-medium);
  cursor: pointer;
  border-radius: 4px;
  display: flex; align-items: center; justify-content: center;
  transition: all .2s;
}
.pg-btn:hover:not(:disabled) { border-color: var(--brand-red); color: var(--brand-red); }
.pg-btn.active { background: var(--brand-red); border-color: var(--brand-red); color: #fff; }
.pg-btn:disabled { opacity: .3; cursor: default; }

/* ── Bộ lọc gập trên mobile ── */
.filter-toggle {
  display: none;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  width: 100%;
  max-width: 1300px;
  margin: 0 auto 14px;
  padding: 13px 16px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
  font-family: var(--font-body);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  color: var(--charcoal);
}
.filter-toggle-count {
  margin-left: auto;
  padding: 1px 8px;
  border-radius: 999px;
  background: var(--brand-red);
  color: #fff;
  font-size: 11px;
  letter-spacing: 0;
}
.filter-toggle-caret { width: 12px; height: 8px; transition: transform var(--transition); flex-shrink: 0; }
.filter-toggle-caret.open { transform: rotate(180deg); }

/* ── Responsive ── */
@media (max-width: 1024px) {
  .product-grid { grid-template-columns: repeat(3, 1fr); }
}
@media (max-width: 900px) {
  .shop-layout  { flex-direction: column; }
  .shop-sidebar { width: 100%; display: none; }
  .shop-sidebar.is-open { display: flex; }
  .filter-toggle { display: flex; }
}
@media (max-width: 768px) {
  .shop-page   { padding-bottom: 48px; }
  .page-title  { font-size: 24px; letter-spacing: 2px; }
  .product-grid { grid-template-columns: repeat(2, 1fr); gap: 14px; }
}
@media (max-width: 420px) {
  .product-grid { gap: 10px; }
  .product-name { font-size: 11px; }
}
</style>
