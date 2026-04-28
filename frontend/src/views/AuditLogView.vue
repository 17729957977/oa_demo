<script setup lang="ts">
import axios from 'axios'
import { onMounted, ref } from 'vue'
import * as api from '../api/audit'
import type { AuditLogRow } from '../api/audit'

function parseOptionalInt(s: string): number | undefined {
  const t = s.trim()
  if (t === '') return undefined
  const n = Number(t)
  return Number.isFinite(n) && Number.isInteger(n) ? n : undefined
}

const instanceIdInput = ref('')
const operatorIdInput = ref('')
const applicantIdInput = ref('')
const page = ref(1)
const pageSize = ref(50)

const list = ref<AuditLogRow[]>([])
const loading = ref(false)
const err = ref('')

function buildParams(): api.ListAuditLogsParams {
  const instance_id = parseOptionalInt(instanceIdInput.value)
  const operator_id = parseOptionalInt(operatorIdInput.value)
  const applicant_id = parseOptionalInt(applicantIdInput.value)
  const p: api.ListAuditLogsParams = {
    page: page.value,
    page_size: pageSize.value,
  }
  if (instance_id !== undefined) p.instance_id = instance_id
  if (operator_id !== undefined) p.operator_id = operator_id
  if (applicant_id !== undefined) p.applicant_id = applicant_id
  return p
}

async function load() {
  loading.value = true
  err.value = ''
  try {
    list.value = await api.listAuditLogs(buildParams())
  } catch (e) {
    if (axios.isAxiosError(e)) {
      const d = e.response?.data as { detail?: string } | undefined
      err.value = typeof d?.detail === 'string' ? d.detail : e.message || '加载失败'
    } else {
      err.value = '加载失败'
    }
    list.value = []
  } finally {
    loading.value = false
  }
}

function onSearch() {
  page.value = 1
  void load()
}

function prevPage() {
  if (page.value <= 1) return
  page.value -= 1
  void load()
}

function nextPage() {
  if (list.value.length < pageSize.value) return
  page.value += 1
  void load()
}

onMounted(() => {
  void load()
})
</script>

<template>
  <div class="page">
    <h2>审计日志</h2>
    <form class="filters" @submit.prevent="onSearch">
      <label class="field">
        <span>实例 ID</span>
        <input v-model="instanceIdInput" type="text" inputmode="numeric" placeholder="可选" />
      </label>
      <label class="field">
        <span>操作人 ID</span>
        <input v-model="operatorIdInput" type="text" inputmode="numeric" placeholder="可选" />
      </label>
      <label class="field">
        <span>发起人 ID</span>
        <input v-model="applicantIdInput" type="text" inputmode="numeric" placeholder="可选" />
      </label>
      <label class="field">
        <span>每页条数</span>
        <select v-model.number="pageSize">
          <option :value="20">20</option>
          <option :value="50">50</option>
          <option :value="100">100</option>
        </select>
      </label>
      <button type="submit" class="btn primary" :disabled="loading">查询</button>
    </form>
    <div class="pager-bar">
      <button type="button" class="btn" :disabled="loading || page <= 1" @click="prevPage">上一页</button>
      <span class="muted">第 {{ page }} 页</span>
      <button
        type="button"
        class="btn"
        :disabled="loading || list.length < pageSize"
        @click="nextPage"
      >
        下一页
      </button>
    </div>
    <p v-if="loading" class="muted">加载中…</p>
    <p v-else-if="err" class="err">{{ err }}</p>
    <div v-else class="table-wrap">
      <table class="table">
        <thead>
          <tr>
            <th>ID</th>
            <th>实例</th>
            <th>动作</th>
            <th>操作人</th>
            <th>节点</th>
            <th>状态</th>
            <th>时间</th>
            <th>备注</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in list" :key="row.id">
            <td>{{ row.id }}</td>
            <td>{{ row.instance_id }}</td>
            <td>{{ row.action }}</td>
            <td>{{ row.actor?.name || row.actor_id }}</td>
            <td>{{ row.node_key || '—' }}</td>
            <td class="small">{{ row.before_status }} → {{ row.after_status }}</td>
            <td class="small">{{ row.created_at?.slice(0, 19)?.replace('T', ' ') }}</td>
            <td class="comment">{{ row.comment || '—' }}</td>
          </tr>
          <tr v-if="!list.length">
            <td colspan="8" class="muted center">暂无数据</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
h2 {
  margin: 0 0 16px;
  font-size: 20px;
}
.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 12px 16px;
  align-items: flex-end;
  margin-bottom: 12px;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
  color: #595959;
}
.field input,
.field select {
  min-width: 120px;
  padding: 6px 10px;
  border: 1px solid #d9d9d9;
  border-radius: 6px;
  font-size: 14px;
}
.btn {
  padding: 6px 14px;
  border-radius: 6px;
  border: 1px solid #d9d9d9;
  background: #fff;
  font-size: 13px;
  cursor: pointer;
}
.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.btn.primary {
  border-color: #1e6bff;
  background: #1e6bff;
  color: #fff;
}
.pager-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}
.table-wrap {
  overflow-x: auto;
  border: 1px solid #e8e8e8;
  border-radius: 8px;
}
.table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.table th,
.table td {
  padding: 10px 12px;
  text-align: left;
  border-bottom: 1px solid #f0f0f0;
  vertical-align: top;
}
.table th {
  background: #fafafa;
  font-weight: 500;
  color: #262626;
}
.table tbody tr:last-child td {
  border-bottom: none;
}
.small {
  white-space: nowrap;
  font-size: 12px;
  color: #595959;
}
.comment {
  max-width: 200px;
  word-break: break-word;
}
.center {
  text-align: center;
}
.err {
  color: #cf1322;
}
</style>
