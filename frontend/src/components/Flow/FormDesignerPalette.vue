<script setup lang="ts">
import {
  Type,
  AlignLeft,
  Calendar,
  Paperclip,
  Link2,
  List,
  Building2,
  User,
  CircleDot,
  CheckSquare,
} from 'lucide-vue-next'
import type { DesignerFieldType } from '../../stores/formDesigner'

const DRAG_MIME = 'application/x-oa-field-type'

type PaletteItem = { type: DesignerFieldType; label: string; icon: typeof Type }

const items: PaletteItem[] = [
  { type: 'text', label: '单行文本', icon: Type },
  { type: 'textarea', label: '多行文本', icon: AlignLeft },
  { type: 'date', label: '日期', icon: Calendar },
  { type: 'attachment', label: '附件', icon: Paperclip },
  { type: 'related', label: '关联流程', icon: Link2 },
  { type: 'select', label: '下拉框', icon: List },
  { type: 'department', label: '部门', icon: Building2 },
  { type: 'personnel', label: '人员', icon: User },
  { type: 'radio', label: '单选框', icon: CircleDot },
  { type: 'checkbox', label: '复选框', icon: CheckSquare },
]

function onDragStart(e: DragEvent, type: DesignerFieldType) {
  e.dataTransfer?.setData(DRAG_MIME, type)
  e.dataTransfer!.effectAllowed = 'copy'
}
</script>

<template>
  <div class="palette">
    <p class="palette-hint">从左侧拖拽添加字段（列表页 / 详情展示）</p>
    <div class="palette-grid">
      <div
        v-for="it in items"
        :key="it.type"
        class="palette-chip"
        draggable="true"
        :title="`拖拽添加：${it.label}`"
        @dragstart="(e) => onDragStart(e, it.type)"
      >
        <component :is="it.icon" class="palette-ic" aria-hidden="true" />
        <span>{{ it.label }}</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.palette {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  padding: 0.75rem 0.65rem;
  border-radius: 0.75rem;
  border: 1px solid rgba(148, 163, 184, 0.22);
  background: rgba(30, 41, 59, 0.55);
}

.palette-hint {
  flex-shrink: 0;
  margin: 0 0 0.65rem;
  font-size: 0.6875rem;
  line-height: 1.4;
  color: var(--text-muted);
}

.palette-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.45rem;
  align-content: start;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-gutter: stable;
}

.palette-chip {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.4rem 0.45rem;
  border-radius: 0.5rem;
  font-size: 0.6875rem;
  font-weight: 500;
  color: var(--text-primary);
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid var(--border-light);
  cursor: grab;
  user-select: none;
  transition:
    border-color 0.15s ease,
    background 0.15s ease;
}

.palette-chip:hover {
  border-color: var(--border-accent);
  background: rgba(34, 211, 238, 0.06);
}

.palette-chip:active {
  cursor: grabbing;
}

.palette-ic {
  width: 0.875rem;
  height: 0.875rem;
  flex-shrink: 0;
  opacity: 0.85;
}
</style>
