<template>
  <section class="page" data-module="relief_handover">
    <header class="page-head">
      <div>
        <h2>换防办理</h2>
        <p class="page-desc">
          指挥席把已到场队伍的负责区段和接班时段交给具体巡护队；接班队领取交接单后办理下一时段签到，
          前队未交回的旧检查仍由原队负责人补报，检查结果不会丢在交班之间。
        </p>
      </div>
      <div class="page-actions">
        <button class="btn primary" data-testid="open-create" type="button" @click="openCreate">
          登记换防交接单
        </button>
        <button class="btn" type="button" @click="reloadAll">刷新</button>
      </div>
    </header>

    <div class="stat-row">
      <article class="stat-card">
        <span class="stat-label">交接单</span>
        <strong class="stat-value">{{ handovers.length }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">待领取</span>
        <strong class="stat-value">{{ countBy(handovers, '待领取') }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">检查中（未交回）</span>
        <strong class="stat-value">{{ countBy(inspections, '检查中') }}</strong>
      </article>
      <article class="stat-card">
        <span class="stat-label">已允许签到</span>
        <strong class="stat-value">{{ checkins.length }}</strong>
      </article>
    </div>

    <p v-if="errorMessage" class="error-text" role="alert">{{ errorMessage }}</p>
    <p v-if="infoMessage" class="info-text" role="status">{{ infoMessage }}</p>

    <div class="relief-tabs" role="tablist">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        type="button"
        class="relief-tab"
        :class="{ active: activeTab === tab.key }"
        :data-testid="`tab-${tab.key}`"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
      </button>
    </div>

    <!-- 交接单与工作流 -->
    <div v-if="activeTab === 'handover'" class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th v-for="column in handoverFields" :key="column">{{ column }}</th>
            <th>交接状态</th>
            <th>办理</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in handovers" :key="String(row.id)" :data-testid="`row-${row.id}`" :data-status="String(row.status)">
            <td v-for="column in handoverFields" :key="column">{{ row[column] ?? '—' }}</td>
            <td>{{ row.status }}</td>
            <td class="row-actions">
              <button class="link" type="button" :data-testid="`claim-${row.id}`" @click="openClaim(row)">
                领取/查回
              </button>
              <button class="link" type="button" :data-testid="`checkin-${row.id}`" @click="openCheckin(row)">
                申请签到资格
              </button>
              <button class="link" type="button" :data-testid="`review-${row.id}`" @click="openReview(row)">
                交接复核
              </button>
            </td>
          </tr>
          <tr v-if="!handovers.length">
            <td :colspan="handoverFields.length + 2" class="empty-state">暂无换防交接单</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 现场检查台账 -->
    <div v-if="activeTab === 'inspection'" class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th v-for="column in inspectionFields" :key="column">{{ column }}</th>
            <th>当前状态</th>
            <th>办理</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in inspections" :key="String(row.id)" :data-status="String(row.status)">
            <td v-for="column in inspectionFields" :key="column">{{ row[column] ?? '—' }}</td>
            <td>{{ row.status }}</td>
            <td class="row-actions">
              <button
                class="link"
                type="button"
                :disabled="row.status === '已完成'"
                :data-testid="`supplement-${row.id}`"
                @click="openSupplement(row)"
              >
                补报检查结果
              </button>
            </td>
          </tr>
          <tr v-if="!inspections.length">
            <td :colspan="inspectionFields.length + 2" class="empty-state">暂无现场检查记录</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 签到资格台账 -->
    <div v-if="activeTab === 'checkin'" class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th v-for="column in checkinFields" :key="column">{{ column }}</th>
            <th>资格状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in checkins" :key="String(row.id)" :data-status="String(row.资格状态)">
            <td v-for="column in checkinFields" :key="column">{{ row[column] ?? '—' }}</td>
            <td>{{ row.资格状态 }}</td>
          </tr>
          <tr v-if="!checkins.length">
            <td :colspan="checkinFields.length + 1" class="empty-state">
              暂无签到资格，接班队领取交接单后可申请
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 下达交接单 -->
    <div v-if="showCreate" class="modal-backdrop" data-testid="create-modal">
      <form class="modal" @submit.prevent="submitCreate">
        <h3>登记换防交接单</h3>
        <label v-for="field in createFieldList" :key="field" class="create-field">
          <span>{{ field }}</span>
          <input v-model="createValues[field]" :data-testid="`create-${field}`" :required="requiredCreate.includes(field)" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="showCreate = false">取消</button>
          <button class="btn primary" data-testid="submit-create" type="submit" :disabled="submitting">
            {{ submitting ? '提交中…' : '下达交接' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 领取 / 查回 -->
    <div v-if="claimTarget" class="modal-backdrop" data-testid="claim-modal">
      <form class="modal" @submit.prevent="submitClaim">
        <h3>领取交接单 {{ claimTarget.交接单号 }}</h3>
        <p class="modal-hint">重试不会重复领用同一接班时段；领取失败可先查回是否已接手。</p>
        <label class="create-field">
          <span>接班队伍</span>
          <input v-model="claimForm.team" data-testid="claim-team" required />
        </label>
        <label class="create-field">
          <span>领取时间</span>
          <input v-model="claimForm.claim_time" data-testid="claim-time" placeholder="YYYY-MM-DD HH:MM" required />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="claimTarget = null">取消</button>
          <button class="btn" type="button" data-testid="claim-query" :disabled="submitting" @click="submitQueryClaim">
            查回接手状态
          </button>
          <button class="btn primary" type="submit" data-testid="claim-submit" :disabled="submitting">
            {{ submitting ? '提交中…' : '确认领取' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 签到资格申请 -->
    <div v-if="checkinTarget" class="modal-backdrop" data-testid="checkin-modal">
      <form class="modal" @submit.prevent="submitCheckin">
        <h3>申请现场签到资格</h3>
        <p class="modal-hint">
          交接单 {{ checkinTarget.交接单号 }}｜{{ checkinTarget.接班队伍 }}｜接班时段 {{ checkinTarget.接班时段 }}
        </p>
        <label class="create-field">
          <span>申请时间</span>
          <input v-model="checkinForm.request_time" data-testid="checkin-time" placeholder="YYYY-MM-DD HH:MM" required />
        </label>
        <label class="create-field">
          <span>备注</span>
          <input v-model="checkinForm.remark" data-testid="checkin-remark" />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="checkinTarget = null">取消</button>
          <button class="btn primary" type="submit" data-testid="checkin-submit" :disabled="submitting">
            {{ submitting ? '提交中…' : '提交资格请求' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 旧检查补报 -->
    <div v-if="supplementTarget" class="modal-backdrop" data-testid="supplement-modal">
      <form class="modal" @submit.prevent="submitSupplement">
        <h3>补报现场检查 {{ supplementTarget.检查编号 }}</h3>
        <p class="modal-hint">
          该检查归属 {{ supplementTarget.负责队伍 }}，只有原负责队伍的负责人能签完检查结果。
        </p>
        <label class="create-field">
          <span>补报队伍</span>
          <input v-model="supplementForm.team" data-testid="supplement-team" required />
        </label>
        <label class="create-field">
          <span>检查负责人</span>
          <input v-model="supplementForm.signer" data-testid="supplement-signer" required />
        </label>
        <label class="create-field">
          <span>实际结束时间</span>
          <input v-model="supplementForm.finish_time" data-testid="supplement-finish" placeholder="YYYY-MM-DD HH:MM" required />
        </label>
        <label class="create-field">
          <span>检查结果</span>
          <input v-model="supplementForm.result" data-testid="supplement-result" required />
        </label>
        <div class="page-actions">
          <button class="btn" type="button" @click="supplementTarget = null">取消</button>
          <button class="btn primary" type="submit" data-testid="supplement-submit" :disabled="submitting">
            {{ submitting ? '提交中…' : '补报完成' }}
          </button>
        </div>
      </form>
    </div>

    <!-- 交接复核 -->
    <div v-if="review" class="modal-backdrop" data-testid="review-modal">
      <div class="modal modal-wide">
        <h3>交接复核 · {{ review.handover.交接单号 }}</h3>
        <p class="modal-hint">
          {{ review.handover.关联火情 }}｜{{ review.handover.负责区段 }}｜
          交班 {{ review.handover.交班队伍 }} → 接班 {{ review.handover.接班队伍 }}
        </p>
        <ul class="review-checks">
          <li v-for="chk in review.checks" :key="chk.item" :class="{ failed: !chk.pass }">
            <span class="review-flag">{{ chk.pass ? '✓' : '✗' }}</span>
            <strong>{{ chk.item }}</strong>
            <em>{{ chk.detail }}</em>
          </li>
        </ul>
        <h4>区段现场检查（09:40–10:15 跨交接时段）</h4>
        <ul class="review-list">
          <li v-for="item in review.inspections" :key="String(item.id)">
            {{ item.检查编号 }}｜{{ item.负责队伍 }}｜{{ item.开始时间 }} 至
            {{ item.实际结束 || item.计划结束 }}｜{{ item.status }}
          </li>
          <li v-if="!review.inspections.length" class="empty-state">暂无检查记录</li>
        </ul>
        <h4>接班时段签到资格</h4>
        <ul class="review-list">
          <li v-for="item in review.checkins" :key="String(item.id)">
            {{ item.接班时段 }}｜{{ item.值守队伍 }}｜{{ item.资格状态 }}
          </li>
          <li v-if="!review.checkins.length" class="empty-state">尚无被允许的签到资格</li>
        </ul>
        <div class="page-actions">
          <button class="btn" type="button" data-testid="review-close" @click="review = null">关闭</button>
          <button
            class="btn primary"
            type="button"
            data-testid="review-complete"
            :disabled="submitting || !review.can_complete"
            @click="submitComplete"
          >
            {{ review.can_complete ? '确认换防完成' : '仍有未交回检查，暂不能完成' }}
          </button>
        </div>
      </div>
    </div>

    <footer class="page-foot">
      <span>交接单 {{ handovers.length }} 条 · 现场检查 {{ inspections.length }} 条 · 签到资格 {{ checkins.length }} 条</span>
    </footer>
  </section>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'

import {
  claimHandover,
  completeHandover,
  createEntry,
  listEntries,
  queryClaim,
  requestCheckin,
  reviewHandover,
  supplementInspection,
  type HandoverReview,
} from '@/api/backend-service'
import type { EntryRow } from '@/data/types'

const handoverFields = [
  '交接单号', '关联火情', '负责区段', '交班队伍', '接班队伍',
  '接班时段', '下达时间', '领取时间', '未交回检查', '备注说明',
]
const inspectionFields = [
  '检查编号', '关联火情', '负责区段', '负责队伍', '检查负责人',
  '开始时间', '计划结束', '实际结束', '检查结果', '备注说明',
]
const checkinFields = [
  '关联火情', '负责区段', '接班时段', '值守队伍', '交接单号', '申请时间', '备注说明',
]
const requiredCreate = ['交接单号', '关联火情', '负责区段', '交班队伍', '接班队伍', '接班时段', '下达时间']
const createFieldList = [...requiredCreate, '备注说明']

const tabs = [
  { key: 'handover', label: '换防交接单' },
  { key: 'inspection', label: '现场检查' },
  { key: 'checkin', label: '值守签到' },
] as const

const activeTab = ref<(typeof tabs)[number]['key']>('handover')
const handovers = ref<EntryRow[]>([])
const inspections = ref<EntryRow[]>([])
const checkins = ref<EntryRow[]>([])
const errorMessage = ref('')
const infoMessage = ref('')
const submitting = ref(false)
const showCreate = ref(false)
const createValues = ref<Record<string, string>>({})

const claimTarget = ref<EntryRow | null>(null)
const claimForm = ref({ team: '', claim_time: '' })
const checkinTarget = ref<EntryRow | null>(null)
const checkinForm = ref({ request_time: '', remark: '' })
const supplementTarget = ref<EntryRow | null>(null)
const supplementForm = ref({ team: '', signer: '', finish_time: '', result: '' })
const review = ref<HandoverReview | null>(null)

function countBy(rows: EntryRow[], status: string): number {
  return rows.filter((row) => row.status === status).length
}

function flash(message: string, ok: boolean) {
  if (ok) {
    infoMessage.value = message
    errorMessage.value = ''
  } else {
    errorMessage.value = message
    infoMessage.value = ''
  }
}

async function reloadAll() {
  try {
    const [handoverPage, inspectionPage, checkinPage] = await Promise.all([
      listEntries('relief_handover'),
      listEntries('site_inspection'),
      listEntries('duty_checkin'),
    ])
    handovers.value = handoverPage.items
    inspections.value = inspectionPage.items
    checkins.value = checkinPage.items
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : '换防数据读取失败'
  }
}

function openCreate() {
  createValues.value = Object.fromEntries(createFieldList.map((field) => [field, '']))
  errorMessage.value = ''
  showCreate.value = true
}

async function submitCreate() {
  submitting.value = true
  try {
    const result = await createEntry('relief_handover', createValues.value)
    if (!result.ok) throw new Error(result.message)
    showCreate.value = false
    flash(result.message, true)
    await reloadAll()
  } catch (error) {
    flash(error instanceof Error ? error.message : '交接单下达失败', false)
  } finally {
    submitting.value = false
  }
}

function openClaim(row: EntryRow) {
  claimTarget.value = row
  claimForm.value = { team: String(row.接班队伍 ?? ''), claim_time: '' }
  errorMessage.value = ''
}

async function submitClaim() {
  if (!claimTarget.value) return
  submitting.value = true
  try {
    const result = await claimHandover(Number(claimTarget.value.id), { ...claimForm.value })
    flash(result.message, result.ok)
    if (result.ok) claimTarget.value = null
    await reloadAll()
  } catch (error) {
    flash(error instanceof Error ? error.message : '领取失败', false)
  } finally {
    submitting.value = false
  }
}

async function submitQueryClaim() {
  if (!claimTarget.value) return
  submitting.value = true
  try {
    const result = await queryClaim(Number(claimTarget.value.id), claimForm.value.team)
    flash(result.message, result.ok)
    await reloadAll()
  } catch (error) {
    flash(error instanceof Error ? error.message : '查回失败', false)
  } finally {
    submitting.value = false
  }
}

function openCheckin(row: EntryRow) {
  checkinTarget.value = row
  checkinForm.value = { request_time: '', remark: '' }
  errorMessage.value = ''
}

async function submitCheckin() {
  if (!checkinTarget.value) return
  submitting.value = true
  try {
    const result = await requestCheckin(Number(checkinTarget.value.id), { ...checkinForm.value })
    flash(result.message, result.ok)
    if (result.ok) checkinTarget.value = null
    await reloadAll()
  } catch (error) {
    flash(error instanceof Error ? error.message : '签到资格申请失败', false)
  } finally {
    submitting.value = false
  }
}

function openSupplement(row: EntryRow) {
  supplementTarget.value = row
  supplementForm.value = {
    team: String(row.负责队伍 ?? ''),
    signer: String(row.检查负责人 ?? ''),
    finish_time: '',
    result: '',
  }
  errorMessage.value = ''
}

async function submitSupplement() {
  if (!supplementTarget.value) return
  submitting.value = true
  try {
    const related = handovers.value.find(
      (row) => row.交班队伍 === supplementTarget.value?.负责队伍
        && row.关联火情 === supplementTarget.value?.关联火情
        && row.负责区段 === supplementTarget.value?.负责区段,
    )
    if (!related) throw new Error('找不到对应的换防交接单，不能跨单补报')
    const result = await supplementInspection(Number(related.id), {
      inspection_id: Number(supplementTarget.value.id),
      ...supplementForm.value,
    })
    flash(result.message, result.ok)
    if (result.ok) supplementTarget.value = null
    await reloadAll()
  } catch (error) {
    flash(error instanceof Error ? error.message : '检查补报失败', false)
  } finally {
    submitting.value = false
  }
}

async function openReview(row: EntryRow) {
  try {
    review.value = await reviewHandover(Number(row.id))
    errorMessage.value = ''
  } catch (error) {
    flash(error instanceof Error ? error.message : '复核读取失败', false)
  }
}

async function submitComplete() {
  if (!review.value) return
  submitting.value = true
  try {
    const result = await completeHandover(Number(review.value.handover.id))
    flash(result.message, result.ok)
    if (result.ok) review.value = null
    await reloadAll()
  } catch (error) {
    flash(error instanceof Error ? error.message : '确认完成失败', false)
  } finally {
    submitting.value = false
  }
}

onMounted(reloadAll)
</script>

<style scoped>
.relief-tabs {
  display: flex;
  gap: 8px;
  margin: 16px 0;
}

.relief-tab {
  padding: 8px 18px;
  border: 1px solid var(--border);
  border-radius: 6px;
  background: #fff;
  color: #555;
  cursor: pointer;
}

.relief-tab.active {
  background: var(--primary);
  border-color: var(--primary);
  color: #fff;
}

.modal-hint {
  font-size: 13px;
  color: #666;
  margin: 0 0 12px;
}

.modal-wide {
  max-width: 720px;
}

.review-checks {
  list-style: none;
  padding: 0;
  margin: 0 0 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.review-checks li {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #f6ffed;
  border: 1px solid #b7eb8f;
  border-radius: 6px;
  font-size: 13px;
}

.review-checks li.failed {
  background: #fff1f0;
  border-color: #ff4d4f;
}

.review-flag {
  font-weight: 700;
}

.review-checks em {
  font-style: normal;
  color: #666;
  margin-left: auto;
}

.review-list {
  margin: 0 0 16px;
  padding-left: 18px;
  font-size: 13px;
  color: #333;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.info-text {
  color: #389e0d;
}
</style>
