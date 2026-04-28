<script setup lang="ts">
import { ref } from 'vue'
import { storeToRefs } from 'pinia'
import { Flag, Mail, Plus, UserCheck, X } from 'lucide-vue-next'
import { NButton, NSelect } from 'naive-ui'
import { useAddressBookStore } from '../../stores/addressBook'

export type FlowPreviewTag = { label: string; tone?: string }

export type FlowPreviewTimelineStep = {
  key: string
  title: string
  type: string
  approval_mode?: string
  preview_tags?: FlowPreviewTag[]
  assignee_editable?: boolean
}

defineProps<{
  steps: FlowPreviewTimelineStep[]
}>()

const nodeAssignees = defineModel<Record<string, number[]>>('nodeAssignees', {
  default: () => ({}),
})

const book = useAddressBookStore()
const { personnelSelectOptions } = storeToRefs(book)

const addingForKey = ref<string | null>(null)
const pickUserId = ref<number | null>(null)

function isEnd(s: FlowPreviewTimelineStep) {
  return s.type === 'end'
}

function isCc(s: FlowPreviewTimelineStep) {
  return s.type === 'cc'
}

function approvalModeLabel(s: FlowPreviewTimelineStep): string {
  const m = (s.approval_mode || 'or').toLowerCase()
  if (m === 'or' || m === 'any') return '或签'
  if (m === 'and') return '会签'
  return '依次'
}

function cardInitial(label: string): string {
  const parts = label.split(/[-－]/).map((x) => x.trim())
  const tail = parts[parts.length - 1] || label
  return tail.slice(0, 1) || '?'
}

function avatarClass(i: number): string {
  const n = i % 4
  if (n === 1) return 'fpt-av--b'
  if (n === 2) return 'fpt-av--c'
  if (n === 3) return 'fpt-av--d'
  return 'fpt-av--a'
}

function idsForStep(stepKey: string): number[] {
  return nodeAssignees.value[stepKey] ?? []
}

function labelForUid(uid: number): string {
  return book.labelForUserId(uid)
}

function removeUser(stepKey: string, uid: number) {
  const cur = [...(nodeAssignees.value[stepKey] ?? [])]
  const i = cur.indexOf(uid)
  if (i >= 0) cur.splice(i, 1)
  nodeAssignees.value = { ...nodeAssignees.value, [stepKey]: cur }
}

function addOptions(stepKey: string) {
  const cur = new Set(idsForStep(stepKey))
  return personnelSelectOptions.value.filter((o) => typeof o.value === 'number' && !cur.has(o.value))
}

function confirmAdd(stepKey: string) {
  if (pickUserId.value == null) return
  const uid = pickUserId.value
  const cur = [...(nodeAssignees.value[stepKey] ?? [])]
  if (cur.includes(uid)) return
  cur.push(uid)
  nodeAssignees.value = { ...nodeAssignees.value, [stepKey]: cur }
  pickUserId.value = null
  addingForKey.value = null
}

function startAdd(stepKey: string) {
  addingForKey.value = stepKey
  pickUserId.value = null
}

function cancelAdd() {
  addingForKey.value = null
  pickUserId.value = null
}
</script>

<template>
  <div class="fpt">
    <ul class="fpt-list">
      <li
        v-for="(s, idx) in steps"
        :key="s.key || String(idx)"
        class="fpt-item"
      >
        <div class="fpt-rail" aria-hidden="true">
          <span class="fpt-dot" />
          <span v-if="idx < steps.length - 1" class="fpt-line" />
        </div>

        <div v-if="isEnd(s)" class="fpt-block fpt-block--end">
          <div class="fpt-head">
            <span class="fpt-node-ico fpt-node-ico--end">
              <Flag class="h-3 w-3" aria-hidden="true" />
            </span>
            <span class="fpt-title-line">{{ s.title || '结束' }}</span>
          </div>
        </div>

        <div v-else class="fpt-block">
          <div class="fpt-head">
            <span class="fpt-node-ico" :class="isCc(s) ? 'fpt-node-ico--cc' : 'fpt-node-ico--ap'">
              <Mail v-if="isCc(s)" class="h-3 w-3" aria-hidden="true" />
              <UserCheck v-else class="h-3 w-3" aria-hidden="true" />
            </span>
            <span class="fpt-title-line" :title="s.title || '节点'">
              {{ s.title || '节点' }}
            </span>
            <span class="fpt-pills">
              <span class="fpt-pill" :class="isCc(s) ? 'fpt-pill--cc' : 'fpt-pill--ap'">
                {{ isCc(s) ? '抄送' : '审批' }}
              </span>
              <span v-if="!isCc(s)" class="fpt-pill fpt-pill--mode">
                {{ approvalModeLabel(s) }}
              </span>
            </span>
          </div>

          <!-- 可编辑：按 nodeAssignees 展示，支持删/加 -->
          <div v-if="s.assignee_editable && s.key" class="fpt-cards">
            <div
              v-for="(uid, ti) in idsForStep(s.key)"
              :key="`${s.key}-${uid}`"
              class="fpt-mini-card fpt-mini-card--editable"
            >
              <div class="fpt-av" :class="avatarClass(ti)" aria-hidden="true">
                {{ cardInitial(labelForUid(uid)) }}
              </div>
              <span class="fpt-mini-text">{{ labelForUid(uid) }}</span>
              <button
                type="button"
                class="fpt-card-remove"
                title="移除"
                aria-label="移除"
                @click="removeUser(s.key, uid)"
              >
                <X class="h-3 w-3" aria-hidden="true" />
              </button>
            </div>
            <template v-if="addingForKey === s.key">
              <div class="fpt-add-row">
                <NSelect
                  v-model:value="pickUserId"
                  class="fpt-add-select"
                  placeholder="选择人员"
                  filterable
                  clearable
                  :options="addOptions(s.key)"
                />
                <NButton size="tiny" type="primary" :disabled="pickUserId == null" @click="confirmAdd(s.key)">
                  确定
                </NButton>
                <NButton size="tiny" quaternary @click="cancelAdd">取消</NButton>
              </div>
            </template>
            <button
              v-else
              type="button"
              class="fpt-add-chip"
              title="添加人员"
              aria-label="添加人员"
              @click="startAdd(s.key)"
            >
              <Plus class="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <!-- 只读：沿用模板 preview_tags -->
          <div v-else-if="s.preview_tags?.length" class="fpt-cards">
            <div
              v-for="(tg, ti) in s.preview_tags"
              :key="ti"
              class="fpt-mini-card"
              :title="tg.label"
            >
              <div class="fpt-av" :class="avatarClass(ti)" aria-hidden="true">
                {{ cardInitial(tg.label) }}
              </div>
              <span class="fpt-mini-text">{{ tg.label }}</span>
            </div>
          </div>
        </div>
      </li>
    </ul>
  </div>
</template>

<style scoped>
/* 与流程设计页 FlowNodeTimelineEditor 只读版视觉对齐 */
.fpt {
  border-radius: 0.65rem;
  background: #0f1419;
  border: 1px solid rgba(51, 65, 85, 0.65);
  min-height: 0;
}

.fpt-list {
  list-style: none;
  margin: 0;
  padding: 0.35rem 0.45rem 0.5rem;
}

.fpt-item {
  display: flex;
  gap: 0.45rem;
  align-items: stretch;
}

.fpt-rail {
  flex-shrink: 0;
  width: 0.75rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding-top: 0.45rem;
}

.fpt-dot {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 999px;
  background: #64748b;
  border: 2px solid #1e293b;
  z-index: 1;
  flex-shrink: 0;
}

.fpt-line {
  flex: 1;
  width: 2px;
  min-height: 0.2rem;
  margin-top: 1px;
  background: linear-gradient(180deg, rgba(100, 116, 139, 0.85), rgba(51, 65, 85, 0.5));
  border-radius: 1px;
}

.fpt-block {
  flex: 1;
  min-width: 0;
  margin-bottom: 0.15rem;
  padding: 0.35rem 0.4rem 0.45rem;
  border-radius: 0.35rem;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
}

.fpt-block--end {
  padding-bottom: 0.35rem;
}

.fpt-block--end .fpt-head {
  min-height: 1.5rem;
}

.fpt-head {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
  flex-wrap: wrap;
}

.fpt-node-ico {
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

.fpt-node-ico--ap {
  background: #334155;
  color: #93c5fd;
}

.fpt-node-ico--cc {
  background: #3b3560;
  color: #c4b5fd;
}

.fpt-node-ico--end {
  background: #475569;
  color: #cbd5e1;
}

.fpt-title-line {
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

.fpt-pills {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  gap: 0.2rem;
}

.fpt-pill {
  font-size: 0.5625rem;
  font-weight: 600;
  padding: 0.08rem 0.28rem;
  border-radius: 0.25rem;
  line-height: 1.2;
}

.fpt-pill--ap {
  background: rgba(59, 130, 246, 0.2);
  color: #93c5fd;
}

.fpt-pill--cc {
  background: rgba(139, 92, 246, 0.22);
  color: #c4b5fd;
}

.fpt-pill--mode {
  background: rgba(14, 165, 233, 0.18);
  color: #7dd3fc;
}

.fpt-cards {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
  margin-top: 0.4rem;
  padding-left: calc(1.5rem + 0.45rem);
}

.fpt-mini-card {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  max-width: 100%;
  padding: 0.28rem 0.45rem 0.28rem 0.28rem;
  border-radius: 0.4rem;
  background: rgba(30, 41, 59, 0.95);
  border: 1px solid rgba(71, 85, 105, 0.85);
}

.fpt-mini-card--editable {
  padding-right: 0.28rem;
}

.fpt-card-remove {
  display: flex;
  align-items: center;
  justify-content: center;
  margin-left: 0.1rem;
  padding: 0.15rem;
  border: none;
  border-radius: 0.25rem;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  flex-shrink: 0;
}

.fpt-card-remove:hover {
  color: #f87171;
  background: rgba(239, 68, 68, 0.12);
}

.fpt-add-chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 2.1rem;
  height: 2.1rem;
  border-radius: 0.4rem;
  border: 1px dashed rgba(56, 189, 248, 0.45);
  background: rgba(14, 165, 233, 0.12);
  color: #7dd3fc;
  cursor: pointer;
  flex-shrink: 0;
  transition:
    background 0.15s ease,
    border-color 0.15s ease;
}

.fpt-add-chip:hover {
  background: rgba(14, 165, 233, 0.22);
  border-color: rgba(125, 211, 252, 0.55);
  color: #e0f2fe;
}

.fpt-add-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
  width: 100%;
  max-width: 20rem;
}

.fpt-add-select {
  flex: 1;
  min-width: 8rem;
}

.fpt-add-select :deep(.n-base-selection) {
  font-size: 0.75rem;
}

.fpt-av {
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
}

.fpt-av--a {
  background: linear-gradient(135deg, #fecdd3, #fda4af);
}

.fpt-av--b {
  background: linear-gradient(135deg, #fed7aa, #fdba74);
}

.fpt-av--c {
  background: linear-gradient(135deg, #fbcfe8, #f9a8d4);
}

.fpt-av--d {
  background: linear-gradient(135deg, #e9d5ff, #d8b4fe);
}

.fpt-mini-text {
  font-size: 0.6875rem;
  color: #bae6fd;
  line-height: 1.35;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
