<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { ChevronDown, ChevronUp, Flag, Mail, Trash2, User, UserCheck } from 'lucide-vue-next'
import { useAddressBookStore } from '../../stores/addressBook'
import { useFlowStore } from '../../stores/flow'
import type { OaCanvasNode } from '../../types/flow'

const props = withDefaults(
  defineProps<{
    /** 仅展示节点与人员，不可排序、删除或选中（如模板管理页） */
    readOnly?: boolean
  }>(),
  { readOnly: false },
)

const flow = useFlowStore()
const book = useAddressBookStore()

onMounted(() => {
  void book.ensureLoaded()
})
const { nodes, selectedNodeId } = storeToRefs(flow)

function isEnd(n: OaCanvasNode) {
  return n.type === 'oaEnd'
}

function rowActive(id: string) {
  return selectedNodeId.value === id
}

function onRowClick(id: string) {
  if (props.readOnly) return
  flow.setSelection(id)
}

function onBackdropClick() {
  if (props.readOnly) return
  flow.setSelection(null)
}

function titleOf(n: OaCanvasNode): string {
  const t = n.data?.title
  return typeof t === 'string' ? t : ''
}

function modeOf(n: OaCanvasNode): 'serial' | 'any' | 'and' {
  const m = n.data?.mode
  if (m === 'any') return 'any'
  if (m === 'and') return 'and'
  return 'serial'
}

function modeLabel(n: OaCanvasNode): string {
  const t = modeOf(n)
  if (t === 'any') return '或签'
  if (t === 'and') return '会签'
  return '依次'
}

function assigneesOf(n: OaCanvasNode): number[] {
  const raw = n.data?.assignee_user_ids
  return Array.isArray(raw) ? raw.filter((x): x is number => typeof x === 'number') : []
}

function cardLabel(uid: number): string {
  return book.labelForUserId(uid)
}

function cardInitial(uid: number): string {
  const label = book.labelForUserId(uid)
  const tail = label.includes('-') ? label.split('-').pop() || label : label
  return tail.slice(0, 1) || '?'
}

const endIndex = computed(() => nodes.value.findIndex((x) => x.type === 'oaEnd'))
</script>

<template>
  <div class="ftl" :class="{ 'ftl--readonly': readOnly }" @click.self="onBackdropClick">
    <ul class="ftl-list">
      <li
        v-for="(n, idx) in nodes"
        :key="n.id"
        class="ftl-item"
        :class="{ 'ftl-item--active': !readOnly && rowActive(n.id) }"
      >
        <div class="ftl-rail" aria-hidden="true">
          <span class="ftl-dot" />
          <span v-if="idx < nodes.length - 1" class="ftl-line" />
        </div>

        <!-- 结束：仅一行文字 -->
        <div
          v-if="isEnd(n)"
          class="ftl-block ftl-block--end"
          :role="readOnly ? undefined : 'button'"
          :tabindex="readOnly ? undefined : 0"
          @click="onRowClick(n.id)"
          @keydown.enter="onRowClick(n.id)"
        >
          <div class="ftl-head">
            <span class="ftl-node-ico ftl-node-ico--end">
              <Flag class="h-3 w-3" aria-hidden="true" />
            </span>
            <span class="ftl-title-line">{{ titleOf(n) || '结束' }}</span>
          </div>
        </div>

        <!-- 审批 / 抄送：标题一行 + 人员小卡片 -->
        <div
          v-else
          class="ftl-block"
          :role="readOnly ? undefined : 'button'"
          :tabindex="readOnly ? undefined : 0"
          @click="onRowClick(n.id)"
          @keydown.enter="onRowClick(n.id)"
        >
          <div class="ftl-head">
            <span class="ftl-node-ico" :class="n.type === 'oaCc' ? 'ftl-node-ico--cc' : 'ftl-node-ico--ap'">
              <Mail v-if="n.type === 'oaCc'" class="h-3 w-3" aria-hidden="true" />
              <UserCheck v-else class="h-3 w-3" aria-hidden="true" />
            </span>
            <span class="ftl-title-line" :title="titleOf(n) || '未命名节点'">
              {{ titleOf(n) || '未命名节点' }}
            </span>
            <span class="ftl-pills">
              <span class="ftl-pill" :class="n.type === 'oaCc' ? 'ftl-pill--cc' : 'ftl-pill--ap'">
                {{ n.type === 'oaCc' ? '抄送' : '审批' }}
              </span>
              <span v-if="n.type === 'oaApproval'" class="ftl-pill ftl-pill--mode">
                {{ modeLabel(n) }}
              </span>
            </span>
            <div v-if="!readOnly" class="ftl-actions" @click.stop>
              <button
                type="button"
                class="ftl-act"
                title="上移"
                :disabled="idx <= 0"
                @click="flow.moveNode(n.id, -1)"
              >
                <ChevronUp class="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                class="ftl-act"
                title="下移"
                :disabled="endIndex < 0 || idx >= endIndex - 1"
                @click="flow.moveNode(n.id, 1)"
              >
                <ChevronDown class="h-3.5 w-3.5" />
              </button>
              <button type="button" class="ftl-act ftl-act--danger" title="删除" @click="flow.removeNode(n.id)">
                <Trash2 class="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          <div class="ftl-cards">
            <template v-if="assigneesOf(n).length">
              <div
                v-for="uid in assigneesOf(n)"
                :key="uid"
                class="ftl-mini-card"
                :title="cardLabel(uid)"
              >
                <div class="ftl-av" aria-hidden="true">{{ cardInitial(uid) }}</div>
                <span class="ftl-mini-text">{{ cardLabel(uid) }}</span>
              </div>
            </template>
            <div v-else class="ftl-mini-placeholder">
              <User class="ftl-ph-ico h-3.5 w-3.5" aria-hidden="true" />
              <span>{{ readOnly ? '未指定处理人' : '在右侧属性栏指定人员' }}</span>
            </div>
          </div>
        </div>
      </li>
    </ul>
  </div>
</template>

<style scoped>
.ftl {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-radius: 0.65rem;
  background: #0f1419;
  border: 1px solid rgba(51, 65, 85, 0.65);
}

.ftl-list {
  list-style: none;
  margin: 0;
  padding: 0.35rem 0.45rem 0.5rem;
  overflow-y: auto;
  min-height: 0;
  flex: 1;
}

.ftl-item {
  display: flex;
  gap: 0.45rem;
  align-items: stretch;
}

.ftl-item--active .ftl-block {
  outline: 1px solid rgba(56, 189, 248, 0.55);
  background: rgba(30, 41, 59, 0.65);
}

.ftl-rail {
  flex-shrink: 0;
  width: 0.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 0.45rem;
}

.ftl-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 999px;
  background: #64748b;
  border: 2px solid #1e293b;
  z-index: 1;
  flex-shrink: 0;
}

.ftl-line {
  flex: 1;
  width: 2px;
  min-height: 0.2rem;
  margin-top: 1px;
  background: linear-gradient(180deg, rgba(100, 116, 139, 0.85), rgba(51, 65, 85, 0.5));
  border-radius: 1px;
}

.ftl-block {
  flex: 1;
  min-width: 0;
  margin-bottom: 0.15rem;
  padding: 0.35rem 0.4rem 0.45rem;
  border-radius: 0.35rem;
  cursor: pointer;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
  transition:
    background 0.12s ease,
    outline 0.12s ease;
}

.ftl--readonly .ftl-block {
  cursor: default;
}

.ftl-block--end {
  padding-bottom: 0.35rem;
}

.ftl-block--end .ftl-head {
  min-height: 1.5rem;
}

.ftl-head {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
}

.ftl-node-ico {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 1.5rem;
  height: 1.5rem;
  border-radius: 999px;
  background: #475569;
  color: #e2e8f0;
}

.ftl-node-ico--ap {
  background: #334155;
  color: #93c5fd;
}

.ftl-node-ico--cc {
  background: #3b3560;
  color: #c4b5fd;
}

.ftl-node-ico--end {
  background: #475569;
  color: #cbd5e1;
}

.ftl-title-line {
  flex: 1;
  min-width: 0;
  font-size: 0.8125rem;
  font-weight: 600;
  color: #f1f5f9;
  letter-spacing: 0.01em;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ftl-pills {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 0.2rem;
}

.ftl-pill {
  font-size: 0.5625rem;
  font-weight: 600;
  padding: 0.08rem 0.28rem;
  border-radius: 0.25rem;
  line-height: 1.2;
}

.ftl-pill--ap {
  background: rgba(59, 130, 246, 0.2);
  color: #93c5fd;
}

.ftl-pill--cc {
  background: rgba(139, 92, 246, 0.22);
  color: #c4b5fd;
}

.ftl-pill--mode {
  background: rgba(14, 165, 233, 0.18);
  color: #7dd3fc;
}

.ftl-actions {
  flex-shrink: 0;
  display: flex;
  align-items: center;
}

.ftl-act {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.15rem;
  border: none;
  border-radius: 0.25rem;
  background: transparent;
  color: #64748b;
  cursor: pointer;
}

.ftl-act:hover:not(:disabled) {
  background: rgba(248, 250, 252, 0.08);
  color: #cbd5e1;
}

.ftl-act:disabled {
  opacity: 0.25;
  cursor: not-allowed;
}

.ftl-act--danger:hover:not(:disabled) {
  color: #fca5a5;
  background: rgba(239, 68, 68, 0.12);
}

/* 与标题左缘对齐：节点图标宽度 + gap */
.ftl-cards {
  display: flex;
  flex-wrap: wrap;
  gap: 0.35rem;
  margin-top: 0.4rem;
  padding-left: calc(1.5rem + 0.45rem);
}

.ftl-mini-card {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  max-width: 100%;
  padding: 0.28rem 0.45rem 0.28rem 0.28rem;
  border-radius: 0.4rem;
  background: rgba(30, 41, 59, 0.95);
  border: 1px solid rgba(71, 85, 105, 0.85);
}

.ftl-av {
  flex-shrink: 0;
  width: 1.75rem;
  height: 1.75rem;
  border-radius: 0.3rem;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.75rem;
  font-weight: 700;
  color: #0f172a;
  background: linear-gradient(135deg, #fecdd3, #fda4af);
}

.ftl-mini-text {
  font-size: 0.6875rem;
  color: #bae6fd;
  line-height: 1.35;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.ftl-mini-placeholder {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.25rem 0.4rem;
  font-size: 0.625rem;
  color: #64748b;
  border-radius: 0.35rem;
  border: 1px dashed rgba(71, 85, 105, 0.65);
}

.ftl-ph-ico {
  flex-shrink: 0;
  opacity: 0.7;
}

</style>
