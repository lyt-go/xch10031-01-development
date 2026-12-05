import { request } from './client'
import { moduleMeta } from '@/data/modules'
import type { ActionResult, EntryRow, OverviewResult, PageResult } from '@/data/types'

export { moduleMeta }

export async function listEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<PageResult> {
  const query = new URLSearchParams(filters)
  query.set('size', '200')
  const items: EntryRow[] = []
  for (let page = 1; ; page++) {
    query.set('page', String(page))
    const response = await request(`/api/${key}?${query}`)
    if (!response.ok) throw new Error('业务数据读取失败')
    const result: PageResult = await response.json()
    items.push(...result.items)
    if (!result.items.length || items.length >= result.total) {
      return { ...result, items, total: items.length }
    }
  }
}

export async function createEntry(
  key: string,
  values: Record<string, string>,
): Promise<ActionResult> {
  const response = await request(`/api/${key}`, {
    method: 'POST',
    body: JSON.stringify({ values }),
  })
  return await response.json()
}

export async function runAction(
  key: string,
  id: number,
  action: string,
): Promise<ActionResult> {
  const response = await request(`/api/${key}/${id}/actions`, {
    method: 'POST',
    body: JSON.stringify({ action }),
  })
  return await response.json()
}

export async function downloadEntries(
  key: string,
  filters: Record<string, string> = {},
): Promise<void> {
  const query = new URLSearchParams(filters).toString()
  const response = await request(`/api/${key}/export?${query}`)
  if (!response.ok) throw new Error('业务数据导出失败')
  const url = URL.createObjectURL(await response.blob())
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${key}.csv`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}

export async function loadOverview(): Promise<OverviewResult> {
  const response = await request('/api/overview')
  if (!response.ok) throw new Error('运营概览读取失败')
  return await response.json()
}

// ----- 换防办理工作流：领取/查回、签到资格、旧检查补报、交接复核 -----

export type HandoverClaim = {
  team: string
  claim_time: string
}

export type CheckinRequestBody = {
  request_time: string
  remark?: string
}

export type SupplementBody = {
  inspection_id: number
  team: string
  signer: string
  finish_time: string
  result: string
}

async function postRelief<T>(path: string, body: unknown): Promise<T> {
  const response = await request(path, { method: 'POST', body: JSON.stringify(body) })
  return await response.json()
}

export function claimHandover(id: number, body: HandoverClaim): Promise<ActionResult> {
  return postRelief(`/api/relief/handovers/${id}/claim`, body)
}

export async function queryClaim(id: number, team: string): Promise<ActionResult> {
  const query = new URLSearchParams({ team })
  const response = await request(`/api/relief/handovers/${id}/claim?${query}`)
  return await response.json()
}

export function requestCheckin(id: number, body: CheckinRequestBody): Promise<ActionResult> {
  return postRelief(`/api/relief/handovers/${id}/checkin`, body)
}

export function supplementInspection(id: number, body: SupplementBody): Promise<ActionResult> {
  return postRelief(`/api/relief/handovers/${id}/inspections/supplement`, body)
}

export function completeHandover(id: number): Promise<ActionResult> {
  return postRelief(`/api/relief/handovers/${id}/complete`, {})
}

export type ReviewCheck = { item: string; pass: boolean; detail: string }

export type HandoverReview = {
  ok: boolean
  message: string
  handover: EntryRow
  inspections: EntryRow[]
  checkins: EntryRow[]
  open_inspections: EntryRow[]
  checks: ReviewCheck[]
  can_complete: boolean
}

export async function reviewHandover(id: number): Promise<HandoverReview> {
  const response = await request(`/api/relief/handovers/${id}/review`)
  if (!response.ok) throw new Error('交接复核读取失败')
  return await response.json()
}
