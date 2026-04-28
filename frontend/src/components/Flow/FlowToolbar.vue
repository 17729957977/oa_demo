<script setup lang="ts">
import { useFlowStore } from '../../stores/flow'
import { GitBranchPlus, MailPlus, RotateCcw, Trash2 } from 'lucide-vue-next'

const flow = useFlowStore()
</script>

<template>
  <div class="flow-toolbar">
    <button type="button" class="tb-btn" @click="flow.addApprovalNode()">
      <GitBranchPlus class="tb-ico" aria-hidden="true" />
      添加审批节点
    </button>
    <button type="button" class="tb-btn" @click="flow.addCcNode()">
      <MailPlus class="tb-ico" aria-hidden="true" />
      添加抄送
    </button>
    <span class="tb-sep" aria-hidden="true" />
    <button type="button" class="tb-btn tb-btn--ghost" @click="flow.loadSample()">
      <RotateCcw class="tb-ico" aria-hidden="true" />
      加载示例
    </button>
    <button type="button" class="tb-btn tb-btn--danger" @click="flow.resetEmpty()">
      <Trash2 class="tb-ico" aria-hidden="true" />
      清空流程
    </button>
  </div>
</template>

<style scoped>
.flow-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.25rem 0.35rem;
  padding: 0.2rem 0.35rem;
  border-radius: 0.45rem;
  border: 1px solid rgba(148, 163, 184, 0.4);
  background: rgba(248, 250, 252, 0.85);
  /* 浅色底栏上必须用深色字，避免继承全局 --text-primary（浅色）导致看不见 */
  color: #0f172a;
}

.tb-ico {
  width: 0.8125rem;
  height: 0.8125rem;
  flex-shrink: 0;
  color: inherit;
}

.tb-sep {
  width: 1px;
  height: 0.875rem;
  margin: 0 0.1rem;
  background: rgba(148, 163, 184, 0.45);
}

.tb-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  padding: 0.2rem 0.4rem;
  border-radius: 0.3rem;
  font-size: 0.6875rem;
  font-weight: 500;
  line-height: 1.2;
  color: #0f172a;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(203, 213, 225, 0.85);
  cursor: pointer;
  transition:
    border-color 0.15s ease,
    color 0.15s ease,
    background 0.15s ease;
}

.tb-btn:hover {
  border-color: rgba(2, 132, 199, 0.55);
  color: #0369a1;
}

.tb-btn--ghost {
  background: transparent;
  color: #1e293b;
}

.tb-btn--ghost:hover {
  color: #0369a1;
}

.tb-btn--danger:hover {
  color: #b91c1c;
  border-color: rgba(239, 68, 68, 0.45);
}
</style>
