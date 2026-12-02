<template>
  <div class="product-detail-page">

    <!-- Loading skeleton -->
    <div v-if="loading" class="pd-skeleton">
      <div class="skeleton-gallery">
        <div class="skeleton-thumb-col">
          <div v-for="i in 4" :key="i" class="skeleton-thumb" />
        </div>
        <div class="skeleton-main-img" />
      </div>
      <div class="skeleton-info">
        <div class="skeleton-line w-40" />
        <div class="skeleton-line w-70 tall" />
        <div class="skeleton-line w-30" />
        <div class="skeleton-line w-full" />
        <div class="skeleton-line w-full" />
        <div class="skeleton-line w-60" />
      </div>
    </div>

    <!-- Error state -->
    <div v-else-if="error" class="pd-error">
      <p>{{ error }}</p>
      <RouterLink to="/" class="back-link">← Về trang chủ</RouterLink>
    </div>

    <!-- Sản phẩm vải: layout riêng (bán theo mét, có thông số vải).
         Khăn lụa dùng chung layout này, bán theo cái (variant="scarf"). -->
    <FabricProductDetail
      v-else-if="product && (isFabric || isScarf)"
      :product="product"
      :related="related"
      :variant="isFabric ? 'fabric' : 'scarf'"
    />

    <!-- Product loaded -->
    <template v-else-if="product">
      <div class="pd-wrapper">

        <!-- Breadcrumb -->
        <nav class="breadcrumb" aria-label="Breadcrumb">
          <RouterLink to="/">Trang chủ</RouterLink>
          <span class="sep">/</span>
          <RouterLink v-if="product.category" :to="`/danh-muc/${product.category.slug}`">
            {{ product.category.name }}
          </RouterLink>
          <span class="sep">/</span>
          <RouterLink v-if="product.sub_category" :to="subCategoryLink">
            {{ product.sub_category }}
          </RouterLink>
          <span class="sep">/</span>
          <span class="breadcrumb-current" aria-current="page">{{ product.name }}</span>
        </nav>

        <div class="pd-layout">
        <!-- ── Gallery ─────────────────────────────────────────────── -->
        <div class="pd-gallery">
          <!-- Thumbnail strip -->
          <div class="thumb-strip">
            <button
              v-for="(img, i) in displayImages"
              :key="i"
              class="thumb-btn"
              :class="{ active: activeImg === i }"
              :aria-label="`Xem ảnh ${i + 1}`"
              @click="activeImg = i"
            >
              <div
                class="thumb-swatch"
                :style="isPlaceholderImg(img) ? { background: swatchGradient(img.color_hex) } : null"
              >
                <img v-if="!isPlaceholderImg(img)" :src="img.url" :alt="img.alt_text || product.name" class="thumb-photo" />
              </div>
            </button>
          </div>

          <!-- Main image -->
          <div class="main-img-wrap">
            <div
              class="main-img"
              :style="isPlaceholderImg(displayImages[activeImg])
                ? { background: swatchGradient(displayImages[activeImg]?.color_hex) } : null"
            >
              <img
                v-if="!isPlaceholderImg(displayImages[activeImg])"
                :src="displayImages[activeImg].url"
                :alt="displayImages[activeImg].alt_text || product.name"
                class="main-img-photo"
              />

              <!-- Overlay text (chỉ hiện khi chưa có ảnh thật) -->
              <div v-else class="img-overlay-text" aria-hidden="true">
                <span class="overlay-category">
                  {{ product.sub_category || product.category?.name || 'HUY VO' }}
                </span>
                <span class="overlay-logo">HU<em>Y</em>VO</span>
              </div>

              <!-- Badge -->
              <span v-if="product.is_new" class="img-badge">New</span>
            </div>
          </div>
        </div>

        <!-- ── Info panel ──────────────────────────────────────────── -->
        <div class="pd-info">

          <!-- Tên & giá -->
          <h1 class="pd-name">{{ product.name.toUpperCase() }}</h1>
          <p class="pd-price">
            {{ displayPrice }}
            <span v-if="hasDiscount" class="pd-price-old">{{ formatPrice(product.compare_at_price) }}</span>
            <span v-if="hasDiscount" class="pd-price-off">-{{ discountPercent }}%</span>
          </p>

          <!-- ── Lựa chọn hình thức may ── -->
          <div class="pd-option">
            <p class="opt-label">Lựa chọn hình thức may</p>
            <div class="opt-method-row">
              <div class="opt-method-left">
                <span class="opt-sublabel">May theo size</span>
                <div class="sizes-grid">
                  <button
                    v-for="sz in product.sizes"
                    :key="sz.id"
                    class="size-btn"
                    :class="{ active: selectedSize === sz.size && tailoringMethod === 'size', disabled: !sz.in_stock }"
                    :disabled="!sz.in_stock"
                    @click="selectSize(sz.size)"
                  >{{ sz.size }}</button>
                </div>
              </div>
              <button
                v-if="customTailoringActive"
                class="method-alt-btn"
                :class="{ active: tailoringMethod === 'custom' }"
                @click="tailoringMethod = 'custom'; selectedSize = null; sizeError = false"
              >May theo số đo</button>
            </div>
            <div class="opt-links">
              <button class="opt-link" @click="sizeGuideOpen = true">Hướng dẫn chọn size</button>
              <button class="opt-link" @click="measureGuideOpen = true">Hướng dẫn lấy số đo &amp; đặt may</button>
            </div>
            <p v-if="sizeError" class="opt-error" role="alert">Vui lòng chọn size hoặc chọn may theo số đo</p>
          </div>

          <!-- ── Lựa chọn tà trong ── -->
          <div v-if="liningOptions.length" class="pd-option">
            <p class="opt-label">Lựa chọn tà trong</p>
            <div class="opt-choice-row">
              <button
                v-for="opt in liningOptions" :key="opt.option_key"
                class="choice-btn" :class="{ active: liningType === opt.option_key }"
                @click="liningType = opt.option_key"
              >{{ opt.option_label }}</button>
            </div>
          </div>

          <!-- ── Lựa chọn màu sắc ── -->
          <div v-if="colorOptions.length" class="pd-option">
            <p class="opt-label">Lựa chọn màu sắc</p>
            <div class="opt-choice-row">
              <button
                v-for="opt in colorOptions" :key="opt.option_key"
                class="choice-btn" :class="{ active: colorOption === opt.option_key }"
                @click="colorOption = opt.option_key"
              >{{ opt.option_label }}</button>
            </div>
            <div class="opt-links opt-links--end">
              <button class="opt-link" @click="colorGuideOpen = true">Hướng dẫn chọn màu &amp; đặt may</button>
            </div>
          </div>

          <!-- ── Ghi chú ── -->
          <div class="pd-note-wrap">
            <input
              v-model="note"
              type="text"
              class="pd-note-input"
              placeholder="Ghi chú (nếu cần): Dáng suông (có chiết eo),..."
            />
          </div>

          <!-- ── Thêm vào giỏ ── -->
          <button
            class="add-to-cart-btn"
            :class="{ added: justAdded }"
            @click="handleAddToCart"
          >
            <span v-if="!justAdded">THÊM VÀO GIỎ HÀNG</span>
            <span v-else class="added-label">
              <svg viewBox="0 0 20 20" fill="currentColor" style="width:16px;height:16px">
                <path fill-rule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clip-rule="evenodd"/>
              </svg>
              ĐÃ THÊM VÀO GIỎ
            </span>
          </button>

        </div>
        </div><!-- end pd-layout -->

        <!-- ── Thông tin sản phẩm: card có tab ở header ── -->
        <section v-if="tabs.length" class="pd-info-card">
          <div class="pd-info-tabs" role="tablist">
            <button
              v-for="tab in tabs"
              :key="tab.key"
              class="pd-info-tab"
              :class="{ active: activeTab === tab.key }"
              role="tab"
              :aria-selected="activeTab === tab.key"
              @click="activeTab = tab.key"
            >{{ tab.label }}</button>
          </div>
          <!-- Nội dung soạn ở trang admin (đã lọc HTML trong renderRichText) -->
          <div class="pd-info-body rich-text" role="tabpanel" v-html="activeTabHtml" />
        </section>
      </div><!-- end pd-wrapper -->

      <!-- Related products carousel -->
      <section v-if="related.length" class="pd-related">
        <div class="pd-related-inner">

          <h2 class="related-title">SẢN PHẨM LIÊN QUAN</h2>

          <div class="rel-carousel">
            <!-- Prev arrow -->
            <button class="rel-arrow rel-arrow--prev" @click="relatedPrev" :disabled="relatedAtStart" aria-label="Trước">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2"><path d="M15 19l-7-7 7-7"/></svg>
            </button>

            <!-- Viewport -->
            <div class="rel-viewport" ref="relatedVp">
              <div class="rel-track" :style="relatedTrackStyle">
                <RouterLink
                  v-for="p in related"
                  :key="p.id"
                  :to="`/san-pham/${p.slug}`"
                  class="rel-slide"
                  :style="relatedItemW ? { width: relatedItemW + 'px' } : {}"
                >
                  <div class="rel-img" :class="{ 'has-photo': !isPlaceholderImg(p.images?.[0]) }">
                    <div class="rel-swatch" :style="isPlaceholderImg(p.images?.[0]) ? { background: swatchGradient(p.images?.[0]?.color_hex ?? p.color) } : null">
                      <img v-if="!isPlaceholderImg(p.images?.[0])" :src="p.images[0].url" :alt="p.name" class="rel-photo" />
                      <div v-else class="rel-img-overlay" aria-hidden="true">
                        <span class="rel-overlay-sub">{{ p.sub_category || 'ÁO DÀI' }}</span>
                        <span class="rel-overlay-logo">HU<em>Y</em>VO</span>
                      </div>
                    </div>
                  </div>
                  <div class="rel-info">
                    <h3 class="rel-name">{{ p.name.toUpperCase() }}</h3>
                    <p class="rel-price">
                      {{ formatPrice(p.price) }}
                      <span v-if="Number(p.compare_at_price) > Number(p.price)" class="rel-price-old">
                        {{ formatPrice(p.compare_at_price) }}
                      </span>
                    </p>
                  </div>
                </RouterLink>
              </div>
            </div>

            <!-- Next arrow -->
            <button class="rel-arrow rel-arrow--next" @click="relatedNext" :disabled="relatedAtEnd" aria-label="Tiếp theo">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.2"><path d="M9 5l7 7-7 7"/></svg>
            </button>
          </div>

        </div>
      </section>
    </template>

    <!-- Ba dialog hướng dẫn — nội dung admin sửa ở trang admin → Nội dung web -->
    <GuideModal
      v-model="sizeGuideOpen"
      :title="sizeGuide.title" :note="sizeGuide.note"
      :columns="sizeGuide.columns" :rows="sizeGuide.rows"
    />
    <GuideModal v-model="measureGuideOpen" :title="measureGuide.title" :html="measureGuide.html" />
    <GuideModal v-model="colorGuideOpen"   :title="colorGuide.title"   :html="colorGuide.html" />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute }             from 'vue-router'
import { useProduct }           from '@/composables/useProducts'
import { useNewArrivals }       from '@/composables/useProducts'
import { useCartStore }         from '@/stores/cart'
import { customizationApi, productsApi } from '@/api'
import FabricProductDetail      from '@/components/product/FabricProductDetail.vue'
import GuideModal               from '@/components/ui/GuideModal.vue'
import { renderRichText }       from '@/utils/richtext'
import { DIRECT_ROUTES }        from '@/composables/useCategories'
import { useSiteSettings, guideTable } from '@/composables/useSiteSettings'

const { settings } = useSiteSettings()

const route      = useRoute()
const cartStore  = useCartStore()
const slug       = computed(() => route.params.slug)

const { product, loading, error } = useProduct(slug)
const { products: allProducts }   = useNewArrivals(8)

// Customization options fetched once from backend
const customizationGroups = ref([])  // [{ group_key, group_label, options: [{option_key, price_adjustment, ...}] }]

// Local UI state
const activeImg        = ref(0)
const selectedSize     = ref(null)
const sizeError        = ref(false)
const activeTab        = ref('desc')
const justAdded        = ref(false)
const sizeGuideOpen    = ref(false)
const measureGuideOpen = ref(false)
const colorGuideOpen   = ref(false)
const customizeOpen    = ref(false)
const tailoringMethod  = ref(null)   // 'size' | 'custom'
const liningType       = ref(null)   // 'yem_roi' | 'lien_ta'
const colorOption      = ref(null)   // 'same' | 'custom_color'
const note             = ref('')

// Reset when product changes
watch(product, () => {
  activeImg.value       = 0
  selectedSize.value    = null
  sizeError.value       = false
  activeTab.value       = 'desc'
  tailoringMethod.value = null
  liningType.value      = null
  colorOption.value     = null
  note.value            = ''
})

// ── Customization helpers ─────────────────────────────────────────────────
function adjustmentFor(groupKey, optionKey) {
  if (!optionKey) return null
  const group = customizationGroups.value.find(g => g.group_key === groupKey)
  if (!group) return 0
  const opt = group.options.find(o => o.option_key === optionKey)
  return opt ? Number(opt.price_adjustment) : 0
}

function maxAdjFor(groupKey) {
  const group = customizationGroups.value.find(g => g.group_key === groupKey)
  if (!group || !group.options.length) return 0
  return Math.max(...group.options.map(o => Number(o.price_adjustment)))
}

function optionsFor(groupKey) {
  const group = customizationGroups.value.find(g => g.group_key === groupKey)
  return group ? group.options : []
}
const liningOptions         = computed(() => optionsFor('lining_type'))
const colorOptions          = computed(() => optionsFor('color_option'))
const customTailoringActive = computed(() => optionsFor('tailoring_method').some(o => o.option_key === 'custom'))

// ── Computed ─────────────────────────────────────────────────────────────
const allSelected = computed(() => {
  const methodOk = tailoringMethod.value === 'custom'
    || (tailoringMethod.value === 'size' && selectedSize.value)
  return methodOk && liningType.value && colorOption.value
})

const displayPrice = computed(() => {
  if (!product.value) return ''
  const base = Number(product.value.price)

  if (allSelected.value) {
    const adj = (adjustmentFor('tailoring_method', tailoringMethod.value) ?? 0)
              + (adjustmentFor('lining_type',      liningType.value)      ?? 0)
              + (adjustmentFor('color_option',      colorOption.value)     ?? 0)
    return formatPrice(base + adj)
  }

  // Show range: min (all cheapest = 0) to max total adjustment
  const maxAdj = maxAdjFor('tailoring_method') + maxAdjFor('lining_type') + maxAdjFor('color_option')
  if (!customizationGroups.value.length || maxAdj === 0) return formatPrice(base)
  return `${formatPrice(base)} – ${formatPrice(base + maxAdj)}`
})
const hasDiscount = computed(() => {
  const old = Number(product.value?.compare_at_price ?? 0)
  return old > Number(product.value?.price ?? 0)
})

const discountPercent = computed(() => {
  if (!hasDiscount.value) return 0
  const old = Number(product.value.compare_at_price)
  return Math.round((old - Number(product.value.price)) / old * 100)
})

/** Link danh mục con — trước đây trỏ nhầm về danh mục CHA. */
const subCategoryLink = computed(() => {
  const slug = product.value?.sub_category_slug
  if (!slug) return `/danh-muc/${product.value?.category?.slug ?? ''}`
  return DIRECT_ROUTES[slug] || `/danh-muc/${slug}`
})

const displayImages = computed(() => product.value?.images ?? [])

function isPlaceholderImg(img) {
  return !img?.url || img.url.includes('/placeholder/')
}

// Sản phẩm vải dùng layout riêng. Sản phẩm cũ chưa có product_type → suy ra từ
// danh mục "Lụa tơ tằm" (backend cũng làm y hệt trong _resolve_product_type).
const isFabric = computed(() => {
  const p = product.value
  if (!p) return false
  if (p.product_type) return p.product_type === 'fabric'
  return p.category?.slug === 'lua-to-tam'
})

// Khăn lụa: giá cố định, bán theo cái, không có tuỳ chọn may → dùng layout vải.
// Backend cũng bỏ kiểm tra size cho danh mục này khi đặt hàng (orders.py).
const isScarf = computed(() => product.value?.category?.slug === 'khan-lua')

const tabs = computed(() => {
  if (!product.value) return []
  const t = [
    { key: 'desc',     label: 'Mô tả',               content: product.value.description       ?? product.value.fabric ?? '—' },
  ]
  // Chất liệu chỉ là fallback của Mô tả trước đây -> điền cả hai thì không bao giờ hiện.
  if (product.value.fabric && product.value.fabric !== product.value.description) {
    t.push({ key: 'fabric', label: 'Chất liệu', content: product.value.fabric })
  }
  t.push(
    { key: 'care',     label: 'Hướng dẫn chăm sóc',  content: product.value.care_instructions ?? '—' },
    { key: 'shipping', label: 'Giao hàng & Đổi trả', content: product.value.shipping_info     ?? '—' },
  )
  return t
})

// Tab đang mở luôn phải nằm trong danh sách tab hiện có
watch(tabs, (list) => {
  if (list.length && !list.some(t => t.key === activeTab.value)) activeTab.value = list[0].key
})

const activeTabHtml = computed(() =>
  renderRichText(tabs.value.find(t => t.key === activeTab.value)?.content)
)

// Ưu tiên sản phẩm cùng danh mục (vải gợi ý vải, áo dài gợi ý áo dài),
// không có thì quay về danh sách hàng mới.
const categoryProducts = ref([])

watch(product, async (p) => {
  categoryProducts.value = []
  if (!p?.category_id) return
  try {
    const data = await productsApi.list({ category_id: p.category_id, per_page: 8 })
    categoryProducts.value = data.results ?? []
  } catch { /* không có gợi ý cùng danh mục → dùng hàng mới */ }
})

const related = computed(() => {
  if (!product.value) return []
  const pool = categoryProducts.value.length ? categoryProducts.value : allProducts.value
  return pool
    .filter(p => p.slug !== product.value.slug)
    .slice(0, 4)
})

// ── Helpers ─────────────────────────────────────────────────────────────
function formatPrice(price) {
  return Number(price).toLocaleString('vi-VN') + ' đ'
}

function swatchGradient(hex) {
  if (!hex) return 'linear-gradient(160deg, #ece5d5, #d4c8b0)'
  return `linear-gradient(160deg, ${hex}22 0%, ${hex}55 100%)`
}

function selectSize(size) {
  selectedSize.value   = size
  tailoringMethod.value = 'size'
  sizeError.value      = false
}

function handleAddToCart() {
  if (!tailoringMethod.value || (tailoringMethod.value === 'size' && !selectedSize.value)) {
    sizeError.value = true
    return
  }
  const size = tailoringMethod.value === 'custom' ? 'THEO SỐ ĐO' : selectedSize.value
  const adj  = (adjustmentFor('tailoring_method', tailoringMethod.value) ?? 0)
             + (adjustmentFor('lining_type',      liningType.value)      ?? 0)
             + (adjustmentFor('color_option',      colorOption.value)     ?? 0)

  cartStore.addItem(product.value, size, 1, {
    tailoring_method:  tailoringMethod.value,
    lining_type:       liningType.value,
    color_option:      colorOption.value,
    price_adjustment:  adj,
  })
  justAdded.value = true
  setTimeout(() => { justAdded.value = false }, 2000)
}

// ── Hướng dẫn chọn size ──────────────────────────────────────────────────
// Admin sửa được ở trang admin → Nội dung web; dưới đây là bản mặc định khi
// chưa cấu hình gì (hoặc API settings lỗi).
const SIZE_GUIDE_FALLBACK = {
  title: 'Hướng Dẫn Chọn Size',
  note: '* Số đo tính theo cm. Nếu số đo nằm giữa 2 size, chọn size lớn hơn.',
  columns: ['Size', 'Ngực (cm)', 'Eo (cm)', 'Hông (cm)', 'Chiều cao (cm)'],
  rows: [
    ['32', '76–80',   '60–64', '84–88',   '150–155'],
    ['34', '81–85',   '65–69', '89–93',   '153–158'],
    ['36', '86–90',   '70–74', '94–98',   '156–161'],
    ['38', '91–95',   '75–79', '99–103',  '158–163'],
    ['40', '96–100',  '80–84', '104–108', '160–165'],
    ['42', '101–106', '85–90', '109–114', '162–167'],
  ],
}

const sizeGuide = computed(() => guideTable(settings.value.size_guide, SIZE_GUIDE_FALLBACK))

// Hai hướng dẫn dạng bài viết (admin soạn bằng trình soạn thảo)
const measureGuide = computed(() => ({
  title: settings.value.measure_guide?.title || 'Hướng Dẫn Lấy Số Đo & Đặt May',
  html:  renderRichText(settings.value.measure_guide?.content) || '<p>Nội dung đang được cập nhật.</p>',
}))

const colorGuide = computed(() => ({
  title: settings.value.color_guide?.title || 'Hướng Dẫn Chọn Màu & Đặt May',
  html:  renderRichText(settings.value.color_guide?.content) || '<p>Nội dung đang được cập nhật.</p>',
}))

// ── Related carousel ─────────────────────────────────────────────────────
// Số sản phẩm hiện cùng lúc — 3 trên desktop, 2 tablet, 1 trên điện thoại
const relatedVisible = ref(3)
function slidesForViewport() {
  const w = window.innerWidth
  if (w < 520) return 1
  if (w < 900) return 2
  return 3
}

const relatedIndex = ref(0)
const relatedVp    = ref(null)
const relatedItemW = ref(0)
let   relatedTimer = null
let   relatedRO    = null

const relatedTrackStyle = computed(() => ({
  transform:  relatedItemW.value
    ? `translateX(-${relatedIndex.value * relatedItemW.value}px)`
    : 'translateX(0)',
  transition: 'transform .5s cubic-bezier(.25,.46,.45,.94)',
}))

async function calcItemW() {
  await nextTick()
  if (!relatedVp.value) return
  relatedVisible.value = slidesForViewport()
  relatedItemW.value   = relatedVp.value.offsetWidth / relatedVisible.value
  // Xoay ngang máy làm số slide hiện tăng lên → kéo index về trong giới hạn
  const max = Math.max(0, related.value.length - relatedVisible.value)
  if (relatedIndex.value > max) relatedIndex.value = max
}

watch(related, async () => {
  relatedIndex.value = 0
  await calcItemW()
})

const relatedAtStart = computed(() => relatedIndex.value === 0)
const relatedAtEnd   = computed(() => relatedIndex.value >= related.value.length - relatedVisible.value)

function relatedPrev() {
  if (!relatedAtStart.value) relatedIndex.value--
}
function relatedNext() {
  if (!relatedAtEnd.value) relatedIndex.value++
  else relatedIndex.value = 0  // autoplay quay vòng, nút thì bị disable
}

onMounted(async () => {
  // Fetch customization options once (price range display)
  try {
    const res = await customizationApi.listGrouped()
    customizationGroups.value = res.data
  } catch { /* fallback: show single price */ }

  await calcItemW()
  relatedRO = new ResizeObserver(calcItemW)
  if (relatedVp.value) relatedRO.observe(relatedVp.value)
  relatedTimer = setInterval(relatedNext, 15000)
})
onUnmounted(() => {
  clearInterval(relatedTimer)
  relatedRO?.disconnect()
})
</script>

<style scoped>
.product-detail-page {
  min-height: 80vh;
  background: var(--warm-white);
  padding-top: var(--page-top);
}

/* ── Centered wrapper (giống homepage pattern) ───────────────────────────── */
.pd-wrapper {
  max-width: 1300px;
  margin: 0 auto;
  padding: 0 var(--page-x);
}

/* ── Breadcrumb ──────────────────────────────────────────────────────────── */
.breadcrumb {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  padding: 16px 0;
  font-family: var(--font-body);
  font-size: 10px;
  letter-spacing: 1.8px;
  text-transform: uppercase;
  color: var(--text-muted);
  background: var(--warm-white);
}
.breadcrumb a {
  color: var(--text-muted);
  transition: color var(--transition);
}
.breadcrumb a:hover { color: var(--charcoal); }
.sep { opacity: .35; margin: 0 2px; }
.breadcrumb-current { color: var(--charcoal); font-weight: 500; }

/* ── Layout ──────────────────────────────────────────────────────────────── */
.pd-layout {
  display: grid;
  grid-template-columns: 58% 42%;
  align-items: start;
  background: var(--warm-white);
}

/* ── Gallery ─────────────────────────────────────────────────────────────── */
.pd-gallery {
  display: flex;
  gap: 10px;
  padding: 20px 24px 20px 0;
  position: sticky;
  top: 84px;
}

.thumb-strip {
  display: flex;
  flex-direction: column;
  gap: 6px;
  flex-shrink: 0;
}

.thumb-btn {
  width: 60px;
  aspect-ratio: 2 / 3;
  border: 1.5px solid var(--border);
  background: none;
  padding: 0;
  cursor: pointer;
  overflow: hidden;
  transition: border-color var(--transition);
}
.thumb-btn.active  { border-color: var(--charcoal); }
.thumb-btn:hover   { border-color: var(--gold); }

.thumb-swatch {
  width: 100%;
  height: 100%;
}
/* Ảnh co vừa khung theo tỷ lệ gốc, không cắt; phần thừa trong suốt */
.thumb-photo {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.main-img-wrap {
  flex: 1;
}

.main-img {
  width: 100%;
  aspect-ratio: 2 / 3;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.main-img-photo {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
  z-index: 0;
}

.img-overlay-text {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  z-index: 1;
  pointer-events: none;
}
.overlay-category {
  font-size: 10px;
  letter-spacing: 6px;
  text-transform: uppercase;
  color: rgba(255,255,255,.4);
  font-family: var(--font-body);
}
.overlay-logo {
  font-family: var(--font-display);
  font-size: 80px;
  font-weight: 300;
  letter-spacing: 14px;
  color: rgba(255,255,255,.15);
  line-height: 1;
}
.overlay-logo em { font-style: italic; }

.img-badge {
  position: absolute;
  top: 20px; left: 20px;
  background: var(--charcoal);
  color: var(--cream);
  font-family: var(--font-body);
  font-size: 8px;
  letter-spacing: 2.5px;
  text-transform: uppercase;
  padding: 5px 12px;
  z-index: 2;
}

/* ── Info panel ──────────────────────────────────────────────────────────── */
.pd-info {
  padding: 36px 0 48px 40px;
  background: var(--warm-white);
}

.pd-name {
  font-family: var(--font-display);
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.5px;
  line-height: 1.3;
  margin-bottom: 10px;
  color: var(--brand-red);
}

.pd-price {
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 400;
  color: var(--brand-red);
  margin-bottom: 28px;
  letter-spacing: 0;
}

.pd-price-old {
  margin-left: 10px;
  font-size: 15px;
  color: var(--text-2, #8a8a8a);
  text-decoration: line-through;
}

.pd-price-off {
  margin-left: 8px;
  font-size: 13px;
  letter-spacing: .04em;
  color: var(--brand-red);
  border: 1px solid currentColor;
  border-radius: 2px;
  padding: 1px 6px;
  vertical-align: 2px;
}

/* ── Option sections ─────────────────────────────────────────────────────── */
.pd-option {
  margin-bottom: 20px;
}

.opt-label {
  font-family: var(--font-body);
  font-size: 13px;
  font-weight: 700;
  color: var(--charcoal);
  margin-bottom: 10px;
}

.opt-sublabel {
  font-family: var(--font-body);
  font-size: 12px;
  font-weight: 400;
  color: var(--charcoal);
  margin-bottom: 8px;
  display: block;
}

/* Row: sizes trái + "May theo số đo" phải – căn TOP */
.opt-method-row {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 10px;
}
.opt-method-left {
  display: flex;
  flex-direction: column;
}

.sizes-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.size-btn {
  min-width: 38px;
  height: 32px;
  padding: 0 8px;
  border: 1px solid #C0C0BE;
  background: #fff;
  font-family: var(--font-body);
  font-size: 11px;
  font-weight: 400;
  color: var(--charcoal);
  cursor: pointer;
  border-radius: 4px;
  transition: all var(--transition);
}
.size-btn:hover:not(.disabled) { border-color: var(--charcoal); }
.size-btn.active {
  background: var(--charcoal);
  border-color: var(--charcoal);
  color: #fff;
}
.size-btn.disabled {
  color: #ccc;
  border-color: #e8e8e6;
  cursor: not-allowed;
  text-decoration: line-through;
}

.method-alt-btn {
  padding: 7px 16px;
  border: 1px solid #C0C0BE;
  background: #fff;
  border-radius: 4px;
  font-family: var(--font-body);
  font-size: 11px;
  font-weight: 400;
  color: var(--charcoal);
  cursor: pointer;
  white-space: nowrap;
  transition: all var(--transition);
  align-self: flex-start;
}
.method-alt-btn:hover { border-color: var(--charcoal); }
.method-alt-btn.active {
  background: var(--charcoal);
  border-color: var(--charcoal);
  color: #fff;
}

/* Links row */
.opt-links {
  display: flex;
  justify-content: space-between;
  margin-top: 8px;
}
.opt-links--end { justify-content: flex-end; }
.opt-link {
  background: none;
  border: none;
  font-family: var(--font-body);
  font-size: 11px;
  font-weight: 400;
  color: var(--charcoal);
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 2px;
  padding: 0;
  transition: color var(--transition);
}
.opt-link:hover { color: var(--brand-red); }

.opt-error {
  font-size: 11px;
  color: #c0395a;
  margin-top: 6px;
}

/* Two-choice button row */
.opt-choice-row {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.choice-btn {
  padding: 9px 22px;
  border: 1px solid #C0C0BE;
  background: #fff;
  border-radius: 5px;
  font-family: var(--font-body);
  font-size: 12px;
  color: var(--charcoal);
  cursor: pointer;
  transition: all var(--transition);
}
.choice-btn:hover { border-color: var(--charcoal); }
.choice-btn.active {
  background: var(--charcoal);
  border-color: var(--charcoal);
  color: #fff;
}

/* ── Note input ──────────────────────────────────────────────────────────── */
.pd-note-wrap { margin: 4px 0 20px; }
.pd-note-input {
  width: 100%;
  padding: 12px 16px;
  border: 1px solid #DDDDD8;
  border-radius: 8px;
  font-family: var(--font-body);
  font-size: 12px;
  color: var(--charcoal);
  background: #fff;
  outline: none;
  transition: border-color var(--transition);
}
.pd-note-input::placeholder { color: #B0B0A8; font-size: 12px; }
.pd-note-input:focus { border-color: #999; }

/* ── Add to cart ─────────────────────────────────────────────────────────── */
.add-to-cart-btn {
  width: 100%;
  padding: 17px;
  background: var(--brand-red);
  border: none;
  border-radius: 0;
  color: #fff;
  font-family: var(--font-body);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 3px;
  text-transform: uppercase;
  cursor: pointer;
  transition: background var(--transition);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  margin-bottom: 32px;
}
.add-to-cart-btn:hover { background: var(--brand-dark); }
.add-to-cart-btn.added { background: #2a5a2a; }
.added-label {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* ── Card thông tin sản phẩm (tab ở header) ──────────────────────────────── */
.pd-info-card {
  margin: 56px 0 8px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
}

.pd-info-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0;
  border-bottom: 1px solid var(--border);
  background: var(--warm-white, #faf8f5);
}

.pd-info-tab {
  flex: 0 0 auto;
  padding: 18px 28px;
  background: none;
  border: none;
  border-bottom: 2px solid transparent;
  font-family: var(--font-body);
  font-size: 13px;
  font-weight: 600;
  letter-spacing: 1.6px;
  text-transform: uppercase;
  color: var(--text-muted);
  cursor: pointer;
  white-space: nowrap;
  transition: color var(--transition), border-color var(--transition), background var(--transition);
}
.pd-info-tab:hover { color: var(--charcoal); }
.pd-info-tab.active {
  color: var(--brand-red);
  border-bottom-color: var(--brand-red);
  background: #fff;
}

.pd-info-body { padding: 28px 32px 32px; }
.pd-info-body p {
  font-family: var(--font-display);
  font-size: 16px;
  line-height: 1.9;
  color: var(--text-dark);
}
.pd-info-body p + p { margin-top: 14px; }

@media (max-width: 640px) {
  .pd-info-tabs { overflow-x: auto; flex-wrap: nowrap; }
  .pd-info-tab  { padding: 15px 18px; font-size: 12px; }
  .pd-info-body { padding: 22px 20px 26px; }
}

/* ── Related products carousel ───────────────────────────────────────────── */
.pd-related {
  background: var(--warm-white);
}
.pd-related-inner {
  max-width: 1300px;
  margin: 0 auto;
  padding: 64px 48px 72px;
}

.related-title {
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--brand-red);
  margin-bottom: 40px;
}

/* Carousel */
.rel-carousel {
  display: flex;
  align-items: center;
  gap: 20px;
  overflow: hidden; /* catch bất kỳ bleed nào */
}

.rel-viewport {
  flex: 1;
  min-width: 0; /* quan trọng: cho phép flex item shrink đúng */
  overflow: hidden;
}

.rel-track {
  display: flex;
  will-change: transform;
}

.rel-slide {
  flex-shrink: 0;
  flex-grow: 0;
  padding: 0 10px;
  display: block;
  color: inherit;
  text-decoration: none;
  box-sizing: border-box;
}

.rel-img {
  aspect-ratio: 2 / 3;
  overflow: hidden;
  margin-bottom: 16px;
  background: var(--cream-dark);
}
.rel-img.has-photo { background: transparent; }

.rel-swatch {
  width: 100%;
  height: 100%;
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  transition: transform .55s cubic-bezier(.25,.46,.45,.94);
}
.rel-slide:hover .rel-swatch { transform: scale(1.03); }

.rel-photo {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.rel-img-overlay {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  pointer-events: none;
}
.rel-overlay-sub {
  font-size: 9px;
  letter-spacing: 5px;
  text-transform: uppercase;
  color: rgba(255,255,255,.4);
  font-family: var(--font-body);
}
.rel-overlay-logo {
  font-family: var(--font-display);
  font-size: 52px;
  font-weight: 300;
  letter-spacing: 10px;
  color: rgba(255,255,255,.15);
  line-height: 1;
}
.rel-overlay-logo em { font-style: italic; }

.rel-info { padding: 0 4px; }

.rel-name {
  font-family: var(--font-display);
  font-size: 14px;
  font-weight: 700;
  color: var(--charcoal);
  line-height: 1.35;
  margin-bottom: 6px;
  transition: color var(--transition);
}
.rel-slide:hover .rel-name { color: var(--brand-red); }

.rel-price {
  font-family: var(--font-body);
  font-size: 12px;
  color: var(--charcoal);
  letter-spacing: 0.3px;
}
.rel-price-old {
  margin-left: 6px;
  color: var(--text-muted);
  text-decoration: line-through;
}

/* Arrows */
.rel-arrow {
  flex-shrink: 0;
  width: 44px;
  height: 44px;
  background: none;
  border: 1px solid #C8C8C6;
  color: var(--charcoal);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color var(--transition), color var(--transition);
  border-radius: 0;
}
.rel-arrow:hover:not(:disabled) { border-color: var(--charcoal); color: var(--brand-red); }
.rel-arrow:disabled { opacity: .25; cursor: default; }
.rel-arrow svg { width: 20px; height: 20px; }

/* ── Skeleton ────────────────────────────────────────────────────────────── */
.pd-skeleton {
  display: grid;
  grid-template-columns: 55% 45%;
  min-height: 80vh;
}
.skeleton-gallery {
  display: flex;
  gap: 10px;
  padding: 28px 16px 28px 48px;
}
.skeleton-thumb-col {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.skeleton-thumb {
  width: 60px;
  height: 76px;
  background: var(--cream-dark);
  animation: shimmer 1.5s ease infinite;
}
.skeleton-main-img {
  flex: 1;
  background: var(--cream-dark);
  animation: shimmer 1.5s ease infinite;
}
.skeleton-info {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 40px 48px 40px 36px;
}
.skeleton-line {
  height: 14px;
  background: var(--cream-dark);
  border-radius: 2px;
  animation: shimmer 1.5s ease infinite;
}
.skeleton-line.tall  { height: 32px; }
.skeleton-line.w-30  { width: 30%; }
.skeleton-line.w-40  { width: 40%; }
.skeleton-line.w-60  { width: 60%; }
.skeleton-line.w-70  { width: 70%; }
.skeleton-line.w-full { width: 100%; }

@keyframes shimmer {
  0%, 100% { opacity: 1; }
  50%       { opacity: .5; }
}

/* ── Error ───────────────────────────────────────────────────────────────── */
.pd-error {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 50vh;
  gap: 16px;
  color: var(--text-muted);
}
.back-link {
  font-family: var(--font-body);
  font-size: 10px;
  letter-spacing: 2px;
  text-transform: uppercase;
  border-bottom: 1px solid var(--charcoal);
  padding-bottom: 2px;
  color: var(--charcoal);
  transition: color var(--transition);
}
.back-link:hover { color: var(--gold); }

/* Modal hướng dẫn nằm trong components/ui/GuideModal.vue */

/* ══ Responsive ═══════════════════════════════════════════════════════ */
@media (max-width: 1024px) {
  .pd-layout { grid-template-columns: 54% 46%; }
  .pd-info   { padding: 30px 0 40px 26px; }
  .pd-name   { font-size: 25px; }
}

/* Ảnh và thông tin xếp dọc — thumbnail chuyển thành hàng ngang dưới ảnh */
@media (max-width: 860px) {
  .pd-layout  { grid-template-columns: 1fr; }
  .pd-gallery {
    position: static;
    flex-direction: column-reverse;
    gap: 8px;
    padding: 16px 0 0;
  }
  .thumb-strip {
    flex-direction: row;
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
    padding-bottom: 4px;
    scrollbar-width: none;
  }
  .thumb-strip::-webkit-scrollbar { display: none; }
  .thumb-btn { width: 52px; }
  .pd-info   { padding: 24px 0 24px; }
  .pd-info-card { margin-top: 28px; }
  .pd-name   { font-size: 23px; }
  .pd-price  { margin-bottom: 20px; }
  .pd-related-inner { padding: 36px var(--page-x) 52px; }
  .related-title { font-size: 20px; }
}

@media (max-width: 560px) {
  .breadcrumb { font-size: 9px; letter-spacing: 1.2px; padding: 12px 0; }
  .pd-name    { font-size: 21px; }
  .add-to-cart-btn { width: 100%; }
  .pd-info-body { padding: 20px 16px 24px; }
}
</style>
