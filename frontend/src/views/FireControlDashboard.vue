<template>
  <section class="page">
    <header class="page-head">
      <div>
        <h2>防火指挥数据链路</h2>
        <p class="page-desc">跨模块数据全景视图，展示监测→发现→扑救→灾后的完整业务链路。</p>
      </div>
      <button class="btn" @click="reload" :disabled="state === 'loading'">刷新</button>
    </header>

    <p v-if="state === 'error'" role="alert">数据链路暂时无法读取。 <button class="btn" @click="reload">重试</button></p>
    <p v-else-if="state === 'loading'" role="status">正在加载数据链路…</p>

    <!-- 概览卡片 -->
    <div v-if="state === 'ready'" class="stat-row">
      <article v-for="card in overviewCards" :key="card.label" class="stat-card">
        <span class="stat-label">{{ card.label }}</span>
        <strong class="stat-value">{{ card.value }}</strong>
        <small class="stat-detail">{{ card.detail }}</small>
      </article>
    </div>

    <!-- 链路详情 -->
    <div v-if="state === 'ready'" class="chains-grid">
      <section v-for="chain in chains" :key="chain.name" class="chain-card">
        <h3 class="chain-title">{{ chain.name }}</h3>
        <p class="chain-desc">{{ chain.desc }}</p>
        <div class="chain-steps">
          <div
            v-for="(step, i) in chain.steps"
            :key="step.module"
            class="chain-step"
            :class="{ 'step-active': step.pending > 0, 'step-abnormal': step.abnormal > 0 }"
          >
            <div class="step-connector" v-if="i > 0">
              <span class="connector-line"></span>
              <span class="connector-arrow">→</span>
            </div>
            <div class="step-box">
              <div class="step-label">{{ step.label }}</div>
              <div class="step-stats">
                <span class="step-total">共{{ step.total }}</span>
                <span v-if="step.pending" class="step-pending">待{{ step.pending }}</span>
                <span v-if="step.abnormal" class="step-abnormal-tag">异{{ step.abnormal }}</span>
              </div>
              <div v-if="step.cross_ref_count" class="step-cross">🔗 跨模块引用: {{ step.cross_ref_count }}</div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- 跨模块引用详情 -->
    <div v-if="state === 'ready'" class="cross-ref-section">
      <h3 class="section-title">跨模块数据引用详情</h3>
      <div v-for="(value, key) in crossRefs" :key="key" class="cross-module">
        <h4 class="cross-module-title">{{ value.label }}（引用数: {{ value.ref_count }}）</h4>
        <div class="cross-items">
          <div v-for="item in value.items.slice(0, 5)" :key="item.id" class="cross-item">
            <span class="cross-item-id">#{item.id}</span>
            <span class="cross-item-status" :class="item.status">{{ item.status }}</span>
            <div class="cross-item-refs">
              <span v-for="(refIds, refModule) in item.cross_refs" :key="refModule" class="cross-ref-tag">
                {{ moduleLabel(refModule) }} × {{ refIds.length }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { fetchJson } from '@/api/client'
import { MODULE_BY_KEY } from '@/data/modules'

interface StepInfo {
  module: string
  label: string
  total: number
  pending: number
  abnormal: number
  cross_ref_count: number
}

interface ChainInfo {
  name: string
  desc: string
  step_count: number
  cross_refs: number
  steps: StepInfo[]
}

interface LinkOverview {
  chains: ChainInfo[]
}

interface CrossRefItem {
  id: number
  status: string
  label: string
  cross_refs: Record<string, number[]>
}

interface CrossRefModule {
  label: string
  ref_count: number
  items: CrossRefItem[]
}

interface CrossRefs {
  [module: string]: CrossRefModule
}

const state = ref<'loading' | 'ready' | 'error'>('loading')
const chains = ref<ChainInfo[]>([])
const crossRefs = ref<CrossRefs>({})

const overviewCards = computed(() => {
  const totalChains = chains.value.length
  const totalCrossRefs = chains.value.reduce((sum, c) => sum + c.cross_refs, 0)
  const totalPending = chains.value.reduce((sum, c) => sum + c.steps.reduce((s, step) => s + step.pending, 0), 0)
  const totalAbnormal = chains.value.reduce((sum, c) => sum + c.steps.reduce((s, step) => s + step.abnormal, 0), 0)
  return [
    { label: '数据链路', value: totalChains, detail: '组跨模块业务链' },
    { label: '跨模块引用', value: totalCrossRefs, detail: '条数据关联' },
    { label: '待处理事项', value: totalPending, detail: '项待处理任务' },
    { label: '异常记录', value: totalAbnormal, detail: '条异常需要关注' },
  ]
})

function moduleLabel(key: string): string {
  const meta = MODULE_BY_KEY.get(key)
  return meta ? meta.name : key
}

async function reload() {
  state.value = 'loading'
  try {
    const [overviewData, crossData] = await Promise.all([
      fetchJson<LinkOverview>('/api/dashboard/link-overview'),
      fetchJson<CrossRefs>('/api/dashboard/cross-refs'),
    ])
    chains.value = overviewData.chains
    crossRefs.value = crossData
    state.value = 'ready'
  } catch {
    state.value = 'error'
  }
}
onMounted(reload)
</script>

<style scoped>
.chains-grid {
  display: flex;
  flex-direction: column;
  gap: 24px;
  margin-top: 24px;
}

.chain-card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 16px 20px;
}

.chain-title {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin: 0 0 4px;
}

.chain-desc {
  font-size: 13px;
  color: #666;
  margin: 0 0 16px;
}

.chain-steps {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 0;
}

.chain-step {
  display: flex;
  align-items: flex-start;
}

.step-connector {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin: 0 8px;
  padding-top: 20px;
}

.connector-line {
  width: 2px;
  height: 16px;
  background: var(--border);
}

.connector-arrow {
  font-size: 18px;
  font-weight: bold;
  color: var(--primary);
}

.step-box {
  background: #f5f7fa;
  border: 1px solid var(--border);
  border-radius: 6px;
  padding: 10px 14px;
  min-width: 120px;
}

.step-active {
  .step-box {
    background: #fff7e6;
    border-color: #faad14;
  }
}

.step-abnormal {
  .step-box {
    background: #fff1f0;
    border-color: #ff4d4f;
  }
}

.step-label {
  font-size: 13px;
  font-weight: 600;
  color: #333;
  margin-bottom: 6px;
}

.step-stats {
  display: flex;
  gap: 8px;
  font-size: 12px;
}

.step-total { color: #666; }
.step-pending { color: #faad14; }
.step-abnormal-tag { color: #ff4d4f; }

.step-cross {
  font-size: 11px;
  color: var(--primary);
  margin-top: 4px;
}

.stat-detail {
  display: block;
  font-size: 12px;
  color: #888;
  font-weight: normal;
  margin-top: 2px;
}

.cross-ref-section {
  margin-top: 32px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin-bottom: 16px;
}

.cross-module {
  margin-bottom: 16px;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 12px 16px;
}

.cross-module-title {
  font-size: 14px;
  font-weight: 600;
  margin: 0 0 8px;
  color: #333;
}

.cross-items {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.cross-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  background: #fafafa;
  border-radius: 4px;
  font-size: 13px;
}

.cross-item-id {
  color: var(--primary);
  font-weight: 600;
}

.cross-item-status {
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 12px;
  background: #e8f4fd;
  color: #096dd9;
}

.cross-item-refs {
  display: flex;
  gap: 6px;
  margin-left: auto;
  flex-wrap: wrap;
}

.cross-ref-tag {
  padding: 2px 8px;
  border-radius: 10px;
  background: #e6f7ff;
  color: var(--primary);
  font-size: 11px;
}
</style>