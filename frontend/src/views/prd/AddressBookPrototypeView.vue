<script setup lang="ts">
/**
 * PRD 线框原型：通讯录 — 部门、小组、成员维护，以及「标签化」自定义小组（如审批小组）。
 * 默认示例与 backend/app/data/address_book.py 中 8 部门及成员一致；数据仅内存，不与接口 / Pinia 同步。
 */
import { computed, ref } from 'vue'
import {
  NAlert,
  NButton,
  NCard,
  NCollapse,
  NCollapseItem,
  NInput,
  NModal,
  NPopconfirm,
  NSelect,
  NSpace,
  NTabPane,
  NTabs,
  NTag,
  useMessage,
} from 'naive-ui'
import { Pencil, Plus, RotateCcw, Trash2, UserPlus } from 'lucide-vue-next'

const message = useMessage()

function rid(): string {
  return `prd_ab_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`
}

interface PrdTeam {
  id: string
  name: string
}

interface PrdDept {
  id: string
  name: string
  teams: PrdTeam[]
}

interface PrdMember {
  id: string
  name: string
  deptId: string
  teamId: string | null
}

/** 由指定人员组成的自定义小组，可打业务标签（如「审批小组」） */
interface PrdTaggedGroup {
  id: string
  /** 小组名称（管理用） */
  name: string
  /** 标签，用于流程配置等场景识别 */
  tag: string
  memberIds: string[]
}

/** 与 backend/app/data/address_book.py 中 CANONICAL_DEPARTMENTS + MEMBERS_BY_DEPARTMENT 一致 */
const PRD_DEPARTMENT_ORDER = [
  '总经办',
  '行政办公室',
  '投资部',
  '智能数据部',
  '技术策划部',
  '软件开发部',
  '智能应用部',
  '系统研发部',
] as const

const PRD_MEMBERS_BY_DEPARTMENT: Record<(typeof PRD_DEPARTMENT_ORDER)[number], string[]> = {
  总经办: ['王明', '李婷', '陈浩', '刘洋', '赵欣', '周磊'],
  行政办公室: ['庞友华', '梁翠丽', '吴芳', '郑强', '孙丽', '何敏', '冯涛'],
  投资部: ['杨宝圣', '钱进', '蒋薇', '韩雪', '邓超', '许可'],
  智能数据部: ['罗斌', '沈悦', '丁远', '曹颖', '彭飞', '曾倩', '董磊'],
  技术策划部: ['章魏康', '黄伟', '林娜', '袁杰', '戴琳', '姚军'],
  软件开发部: ['程宇', '方敏', '任辉', '石蕾', '侯刚', '夏洁', '龚涛'],
  智能应用部: ['谢佳钊', '张三', '欧洋', '卢静', '薛峰', '钱坤'],
  系统研发部: ['蒋程', '傅敏', '魏强', '谭丽', '阎磊', '叶欣', '余波'],
}

function seedData() {
  const depts: PrdDept[] = []
  const deptIdByName = new Map<string, string>()
  for (const name of PRD_DEPARTMENT_ORDER) {
    const id = rid()
    deptIdByName.set(name, id)
    depts.push({ id, name, teams: [] })
  }

  const members: PrdMember[] = []
  for (const deptName of PRD_DEPARTMENT_ORDER) {
    const deptId = deptIdByName.get(deptName)!
    for (const personName of PRD_MEMBERS_BY_DEPARTMENT[deptName]) {
      members.push({ id: rid(), name: personName, deptId, teamId: null })
    }
  }

  /** 标签小组示例：成员均来自「智能应用部」种子名单 */
  const tagMemberNames = ['张三', '谢佳钊', '钱坤'] as const
  const tagIds = tagMemberNames
    .map((n) => members.find((m) => m.name === n)?.id)
    .filter((id): id is string => !!id)

  const taggedGroups: PrdTaggedGroup[] = [
    {
      id: rid(),
      name: '智能应用部审批示例',
      tag: '审批小组',
      memberIds: tagIds,
    },
  ]
  return { depts, members, taggedGroups }
}

const seed = seedData()
const departments = ref<PrdDept[]>(seed.depts)
const members = ref<PrdMember[]>(seed.members)
const taggedGroups = ref<PrdTaggedGroup[]>(seed.taggedGroups)

const deptNameModal = ref(false)
const deptNameDraft = ref('')
const editingDeptId = ref<string | null>(null)

const teamModal = ref(false)
const teamDraft = ref('')
const teamDeptId = ref<string | null>(null)
const editingTeamId = ref<string | null>(null)

const memberModal = ref(false)
const memberNameDraft = ref('')
const memberDeptId = ref<string | null>(null)
const memberTeamId = ref<string | null>(null)
const editingMemberId = ref<string | null>(null)

const groupModal = ref(false)
const groupNameDraft = ref('')
const groupTagDraft = ref('')
const groupMemberIds = ref<string[]>([])
const editingGroupId = ref<string | null>(null)

const teamsForMemberDept = computed(() => {
  const d = departments.value.find((x) => x.id === memberDeptId.value)
  return d?.teams ?? []
})

/** 有小组时为「部门 / 小组」，否则仅部门名（与 meta 通讯录扁平部门展示一致） */
const memberSelectOptions = computed(() =>
  members.value.map((m) => {
    const d = departments.value.find((x) => x.id === m.deptId)
    const t = m.teamId ? d?.teams.find((x) => x.id === m.teamId) : undefined
    const path = d ? (t ? `${d.name} / ${t.name}` : d.name) : ''
    return { label: `${m.name}（${path}）`, value: m.id }
  }),
)

function resetDemo() {
  const s = seedData()
  departments.value = s.depts
  members.value = s.members
  taggedGroups.value = s.taggedGroups
  message.success('已恢复示例数据')
}

function openNewDept() {
  editingDeptId.value = null
  deptNameDraft.value = ''
  deptNameModal.value = true
}

function openEditDept(d: PrdDept) {
  editingDeptId.value = d.id
  deptNameDraft.value = d.name
  deptNameModal.value = true
}

function saveDept() {
  const name = deptNameDraft.value.trim()
  if (!name) {
    message.warning('请填写部门名称')
    return
  }
  if (editingDeptId.value) {
    const d = departments.value.find((x) => x.id === editingDeptId.value)
    if (d) d.name = name
  } else {
    departments.value.push({ id: rid(), name, teams: [] })
  }
  deptNameModal.value = false
  message.success('已保存（仅原型）')
}

function deleteDept(d: PrdDept) {
  const id = d.id
  departments.value = departments.value.filter((x) => x.id !== id)
  members.value = members.value.filter((m) => m.deptId !== id)
  taggedGroups.value = taggedGroups.value.map((g) => ({
    ...g,
    memberIds: g.memberIds.filter((mid) => members.value.some((m) => m.id === mid)),
  }))
  message.success('已删除部门及下属小组；相关成员已移除')
}

function openNewTeam(deptId: string) {
  teamDeptId.value = deptId
  editingTeamId.value = null
  teamDraft.value = ''
  teamModal.value = true
}

function openEditTeam(dept: PrdDept, team: PrdTeam) {
  teamDeptId.value = dept.id
  editingTeamId.value = team.id
  teamDraft.value = team.name
  teamModal.value = true
}

function saveTeam() {
  const name = teamDraft.value.trim()
  const deptId = teamDeptId.value
  if (!name || !deptId) return
  const dept = departments.value.find((x) => x.id === deptId)
  if (!dept) return
  if (editingTeamId.value) {
    const t = dept.teams.find((x) => x.id === editingTeamId.value)
    if (t) t.name = name
  } else {
    dept.teams.push({ id: rid(), name })
  }
  teamModal.value = false
  message.success('已保存（仅原型）')
}

function deleteTeam(dept: PrdDept, team: PrdTeam) {
  dept.teams = dept.teams.filter((t) => t.id !== team.id)
  for (const m of members.value) {
    if (m.deptId === dept.id && m.teamId === team.id) m.teamId = null
  }
  message.success('已删除小组；原成员仍保留在部门下，小组置空')
}

function openNewMember(deptId?: string) {
  editingMemberId.value = null
  memberNameDraft.value = ''
  memberDeptId.value = deptId ?? departments.value[0]?.id ?? null
  memberTeamId.value = null
  memberModal.value = true
}

function openEditMember(m: PrdMember) {
  editingMemberId.value = m.id
  memberNameDraft.value = m.name
  memberDeptId.value = m.deptId
  memberTeamId.value = m.teamId
  memberModal.value = true
}

function saveMember() {
  const name = memberNameDraft.value.trim()
  if (!name || !memberDeptId.value) {
    message.warning('请填写姓名并选择部门')
    return
  }
  const dept = departments.value.find((x) => x.id === memberDeptId.value)
  const tid = memberTeamId.value
  if (tid && !dept?.teams.some((t) => t.id === tid)) {
    message.warning('所选小组不属于当前部门')
    return
  }
  if (editingMemberId.value) {
    const m = members.value.find((x) => x.id === editingMemberId.value)
    if (m) {
      m.name = name
      m.deptId = memberDeptId.value
      m.teamId = tid
    }
  } else {
    members.value.push({
      id: rid(),
      name,
      deptId: memberDeptId.value,
      teamId: tid,
    })
  }
  memberModal.value = false
  message.success('已保存（仅原型）')
}

function deleteMember(m: PrdMember) {
  members.value = members.value.filter((x) => x.id !== m.id)
  for (const g of taggedGroups.value) {
    g.memberIds = g.memberIds.filter((id) => id !== m.id)
  }
  message.success('已删除成员')
}

function memberLabel(id: string): string {
  return members.value.find((m) => m.id === id)?.name ?? id
}

function openNewTaggedGroup() {
  editingGroupId.value = null
  groupNameDraft.value = ''
  groupTagDraft.value = '审批小组'
  groupMemberIds.value = []
  groupModal.value = true
}

function openEditTaggedGroup(g: PrdTaggedGroup) {
  editingGroupId.value = g.id
  groupNameDraft.value = g.name
  groupTagDraft.value = g.tag
  groupMemberIds.value = [...g.memberIds]
  groupModal.value = true
}

function saveTaggedGroup() {
  const name = groupNameDraft.value.trim()
  const tag = groupTagDraft.value.trim()
  if (!name || !tag) {
    message.warning('请填写小组名称与标签')
    return
  }
  if (!groupMemberIds.value.length) {
    message.warning('请至少选择一名成员')
    return
  }
  if (editingGroupId.value) {
    const g = taggedGroups.value.find((x) => x.id === editingGroupId.value)
    if (g) {
      g.name = name
      g.tag = tag
      g.memberIds = [...groupMemberIds.value]
    }
  } else {
    taggedGroups.value.push({
      id: rid(),
      name,
      tag,
      memberIds: [...groupMemberIds.value],
    })
  }
  groupModal.value = false
  message.success('已保存（仅原型）')
}

function deleteTaggedGroup(id: string) {
  taggedGroups.value = taggedGroups.value.filter((x) => x.id !== id)
  message.success('已删除该标签小组')
}

const deptOptions = computed(() =>
  departments.value.map((d) => ({ label: d.name, value: d.id })),
)

const teamOptionsForModal = computed(() =>
  teamsForMemberDept.value.map((t) => ({ label: t.name, value: t.id })),
)

function onMemberDeptChange() {
  memberTeamId.value = null
}

function deptMembers(deptId: string) {
  return members.value.filter((m) => m.deptId === deptId)
}

function teamName(dept: PrdDept, teamId: string | null): string {
  if (!teamId) return '—'
  return dept.teams.find((t) => t.id === teamId)?.name ?? '—'
}
</script>

<template>
  <div class="prd-ab">
    <header class="prd-ab-head">
      <h1 class="prd-ab-title">通讯录设置与分组（PRD 示例）</h1>
      <p class="prd-ab-sub">
        演示管理员维护部门、小组、成员，以及将<strong>任意成员</strong>勾选为<strong>自定义小组</strong>并打上业务<strong>标签</strong>（如「审批小组」）。<strong>默认示例</strong>与仓库内系统通讯录种子（<code>address_book.py</code> 八个标准部门及成员名单）<strong>一致</strong>；本页仍在浏览器内存中编辑，不与 <code>/api/meta/address-book</code> 读写联动，点「重置示例」可恢复该默认。
      </p>
    </header>

    <NAlert type="info" class="prd-ab-banner" :bordered="false">
      本页为<strong>示例原型</strong>：数据仅存当前标签页内存，刷新即丢失。
    </NAlert>

    <div class="prd-ab-toolbar">
      <NButton quaternary size="small" @click="resetDemo">
        <template #icon>
          <RotateCcw class="h-3.5 w-3.5" aria-hidden="true" />
        </template>
        重置示例
      </NButton>
    </div>

    <NTabs type="line" animated class="prd-ab-tabs">
      <NTabPane name="org" tab="组织架构（部门 / 小组 / 成员）">
        <NSpace vertical size="large">
          <NCard class="glass prd-ab-card" :bordered="false" size="small" title="部门与小组">
            <template #header-extra>
              <NButton size="small" type="primary" @click="openNewDept">
                <template #icon>
                  <Plus class="h-3.5 w-3.5" aria-hidden="true" />
                </template>
                新建部门
              </NButton>
            </template>

            <NCollapse v-if="departments.length" display-directive="show">
              <NCollapseItem
                v-for="d in departments"
                :key="d.id"
                :title="d.name"
                :name="d.id"
              >
                <template #header-extra>
                  <NSpace size="small" @click.stop>
                    <NButton size="tiny" quaternary @click="openEditDept(d)">
                      <Pencil class="h-3 w-3" aria-hidden="true" />
                    </NButton>
                    <NPopconfirm @positive-click="deleteDept(d)">
                      <template #trigger>
                        <NButton size="tiny" quaternary type="error">
                          <Trash2 class="h-3 w-3" aria-hidden="true" />
                        </NButton>
                      </template>
                      删除整个部门及其小组？成员将一并从通讯录移除。
                    </NPopconfirm>
                  </NSpace>
                </template>

                <div class="prd-ab-block">
                  <div class="prd-ab-block-h">
                    <span class="prd-ab-block-t">小组</span>
                    <NButton size="tiny" @click="openNewTeam(d.id)">
                      <Plus class="h-3 w-3" aria-hidden="true" />
                      添加小组
                    </NButton>
                  </div>
                  <ul v-if="d.teams.length" class="prd-ab-list">
                    <li v-for="t in d.teams" :key="t.id" class="prd-ab-li">
                      <span>{{ t.name }}</span>
                      <NSpace size="small">
                        <NButton size="tiny" quaternary @click="openEditTeam(d, t)">编辑</NButton>
                        <NPopconfirm @positive-click="deleteTeam(d, t)">
                          <template #trigger>
                            <NButton size="tiny" quaternary type="error">删除</NButton>
                          </template>
                          删除该小组？
                        </NPopconfirm>
                      </NSpace>
                    </li>
                  </ul>
                  <p v-else class="prd-ab-muted">暂无小组，可先添加。</p>
                </div>

                <div class="prd-ab-block">
                  <div class="prd-ab-block-h">
                    <span class="prd-ab-block-t">成员</span>
                    <NButton size="tiny" type="primary" @click="openNewMember(d.id)">
                      <template #icon>
                        <UserPlus class="h-3 w-3" aria-hidden="true" />
                      </template>
                      添加成员
                    </NButton>
                  </div>
                  <ul v-if="deptMembers(d.id).length" class="prd-ab-list">
                    <li v-for="m in deptMembers(d.id)" :key="m.id" class="prd-ab-li">
                      <span>
                        <strong>{{ m.name }}</strong>
                        <span class="prd-ab-muted"> · {{ teamName(d, m.teamId) }}</span>
                      </span>
                      <NSpace size="small">
                        <NButton size="tiny" quaternary @click="openEditMember(m)">编辑</NButton>
                        <NPopconfirm @positive-click="deleteMember(m)">
                          <template #trigger>
                            <NButton size="tiny" quaternary type="error">删除</NButton>
                          </template>
                          从通讯录移除该成员？
                        </NPopconfirm>
                      </NSpace>
                    </li>
                  </ul>
                  <p v-else class="prd-ab-muted">本部门暂无成员。</p>
                </div>
              </NCollapseItem>
            </NCollapse>
            <p v-else class="prd-ab-muted">暂无部门，请点击「新建部门」。</p>
          </NCard>
        </NSpace>
      </NTabPane>

      <NTabPane name="tags" tab="标签小组（自定义人选 + 标签）">
        <NCard class="glass prd-ab-card" :bordered="false" size="small" title="业务标签小组">
          <template #header-extra>
            <NButton size="small" type="primary" @click="openNewTaggedGroup">
              <Plus class="h-3.5 w-3.5" aria-hidden="true" />
              新建标签小组
            </NButton>
          </template>
          <p class="prd-ab-hint">
            从全公司成员中<strong>勾选多人</strong>组成一个小组，并填写<strong>标签</strong>（例如「审批小组」），用于在流程设计里引用「按标签选人」等需求描述。
          </p>
          <ul v-if="taggedGroups.length" class="prd-ab-tag-list">
            <li v-for="g in taggedGroups" :key="g.id" class="prd-ab-tag-card">
              <div class="prd-ab-tag-top">
                <div>
                  <span class="prd-ab-tag-name">{{ g.name }}</span>
                  <NTag size="small" type="success" round class="ml-2">{{ g.tag }}</NTag>
                </div>
                <NSpace size="small">
                  <NButton size="tiny" quaternary @click="openEditTaggedGroup(g)">
                    <Pencil class="h-3 w-3" aria-hidden="true" />
                    编辑
                  </NButton>
                  <NPopconfirm @positive-click="deleteTaggedGroup(g.id)">
                    <template #trigger>
                      <NButton size="tiny" quaternary type="error">
                        <Trash2 class="h-3 w-3" aria-hidden="true" />
                      </NButton>
                    </template>
                    删除该标签小组？
                  </NPopconfirm>
                </NSpace>
              </div>
              <div class="prd-ab-tag-members">
                <span class="prd-ab-muted">成员：</span>
                <NTag
                  v-for="mid in g.memberIds"
                  :key="mid"
                  size="small"
                  :bordered="false"
                  class="mr-1 mb-1"
                >
                  {{ memberLabel(mid) }}
                </NTag>
              </div>
            </li>
          </ul>
          <p v-else class="prd-ab-muted">暂无标签小组，请点击「新建标签小组」。</p>
        </NCard>
      </NTabPane>
    </NTabs>

    <!-- 部门 -->
    <NModal
      v-model:show="deptNameModal"
      preset="card"
      :title="editingDeptId ? '编辑部门' : '新建部门'"
      class="max-w-md"
    >
      <NInput v-model:value="deptNameDraft" maxlength="40" show-count placeholder="部门名称" />
      <template #footer>
        <NSpace justify="end">
          <NButton @click="deptNameModal = false">取消</NButton>
          <NButton type="primary" @click="saveDept">确定</NButton>
        </NSpace>
      </template>
    </NModal>

    <!-- 小组 -->
    <NModal v-model:show="teamModal" preset="card" :title="editingTeamId ? '编辑小组' : '新建小组'" class="max-w-md">
      <NInput v-model:value="teamDraft" maxlength="40" show-count placeholder="小组名称" />
      <template #footer>
        <NSpace justify="end">
          <NButton @click="teamModal = false">取消</NButton>
          <NButton type="primary" @click="saveTeam">确定</NButton>
        </NSpace>
      </template>
    </NModal>

    <!-- 成员 -->
    <NModal
      v-model:show="memberModal"
      preset="card"
      :title="editingMemberId ? '编辑成员' : '添加成员'"
      class="max-w-md"
    >
      <NSpace vertical class="w-full">
        <NInput v-model:value="memberNameDraft" maxlength="20" show-count placeholder="姓名" />
        <NSelect
          v-model:value="memberDeptId"
          :options="deptOptions"
          placeholder="所属部门"
          @update:value="onMemberDeptChange"
        />
        <NSelect
          v-model:value="memberTeamId"
          :options="teamOptionsForModal"
          clearable
          placeholder="所属小组（可选）"
        />
      </NSpace>
      <template #footer>
        <NSpace justify="end">
          <NButton @click="memberModal = false">取消</NButton>
          <NButton type="primary" @click="saveMember">确定</NButton>
        </NSpace>
      </template>
    </NModal>

    <!-- 标签小组 -->
    <NModal
      v-model:show="groupModal"
      preset="card"
      :title="editingGroupId ? '编辑标签小组' : '新建标签小组'"
      class="max-w-lg"
    >
      <NSpace vertical class="w-full">
        <NInput v-model:value="groupNameDraft" maxlength="40" show-count placeholder="小组名称（如：财务线常用审批）" />
        <NInput v-model:value="groupTagDraft" maxlength="24" show-count placeholder="标签（如：审批小组）" />
        <NSelect
          v-model:value="groupMemberIds"
          multiple
          filterable
          :options="memberSelectOptions"
          placeholder="选择成员（可多选）"
          max-tag-count="responsive"
        />
      </NSpace>
      <template #footer>
        <NSpace justify="end">
          <NButton @click="groupModal = false">取消</NButton>
          <NButton type="primary" @click="saveTaggedGroup">确定</NButton>
        </NSpace>
      </template>
    </NModal>
  </div>
</template>

<style scoped>
/* 深色玻璃背景下统一用浅色字，避免 Naive 默认深字叠在深色上看不清 */
.prd-ab {
  width: 100%;
  max-width: 56rem;
  color: #ffffff;
}

.prd-ab-head {
  margin-bottom: 0.75rem;
}

.prd-ab-title {
  margin: 0 0 0.35rem;
  font-size: 1.25rem;
  font-weight: 600;
  color: #ffffff;
}

.prd-ab-sub {
  margin: 0;
  font-size: 0.8125rem;
  line-height: 1.55;
  color: rgba(255, 255, 255, 0.78);
}

.prd-ab-sub :deep(strong) {
  color: #ffffff;
  font-weight: 600;
}

.prd-ab-banner {
  margin-bottom: 0.75rem;
  border-radius: 0.5rem;
}

.prd-ab-toolbar {
  margin-bottom: 0.5rem;
}

.prd-ab-toolbar :deep(.n-button) {
  color: rgba(255, 255, 255, 0.88) !important;
}

.prd-ab-tabs :deep(.n-tabs-nav) {
  margin-bottom: 0.75rem;
}

.prd-ab :deep(.n-tabs-tab) {
  color: rgba(255, 255, 255, 0.55) !important;
}

.prd-ab :deep(.n-tabs-tab--active) {
  color: #ffffff !important;
  font-weight: 600;
}

.prd-ab :deep(.n-tabs-tab:hover) {
  color: rgba(255, 255, 255, 0.88) !important;
}

.prd-ab-card {
  border-radius: 0.65rem;
}

.prd-ab-block {
  margin-bottom: 1rem;
}

.prd-ab-block:last-child {
  margin-bottom: 0;
}

.prd-ab-block-h {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 0.5rem;
}

.prd-ab-block-t {
  font-size: 0.8125rem;
  font-weight: 600;
  color: rgba(255, 255, 255, 0.82);
}

.prd-ab-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.prd-ab-li {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.4rem 0.5rem;
  border-radius: 0.4rem;
  border: 1px solid var(--border-light);
  margin-bottom: 0.35rem;
  font-size: 0.8125rem;
  background: var(--card-bg-light);
  color: rgba(255, 255, 255, 0.92);
}

.prd-ab-li :deep(strong) {
  color: #ffffff;
  font-weight: 600;
}

.prd-ab-muted {
  margin: 0;
  font-size: 0.8125rem;
  color: rgba(255, 255, 255, 0.62) !important;
}

.prd-ab-hint {
  margin: 0 0 1rem;
  font-size: 0.8125rem;
  line-height: 1.5;
  color: rgba(255, 255, 255, 0.78);
}

.prd-ab-hint :deep(strong) {
  color: #ffffff;
}

.prd-ab-tag-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.prd-ab-tag-card {
  padding: 0.75rem 0.85rem;
  border-radius: 0.55rem;
  border: 1px solid var(--border-light);
  margin-bottom: 0.65rem;
  background: var(--card-bg-light);
}

.prd-ab-tag-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 0.5rem;
  margin-bottom: 0.5rem;
}

.prd-ab-tag-name {
  font-weight: 600;
  font-size: 0.875rem;
  color: #ffffff;
}

.prd-ab-tag-members {
  font-size: 0.8125rem;
  color: rgba(255, 255, 255, 0.88);
}

/* Collapse / Card 标题与箭头：Naive 默认深色字 */
.prd-ab :deep(.n-collapse-item__header) {
  color: #ffffff !important;
}

.prd-ab :deep(.n-collapse-item__header-main) {
  color: #ffffff !important;
}

.prd-ab :deep(.n-collapse-item-arrow) {
  color: rgba(255, 255, 255, 0.85) !important;
}

.prd-ab :deep(.n-card-header__main) {
  color: #ffffff !important;
  font-weight: 600;
}

.prd-ab :deep(.n-card__content) {
  color: rgba(255, 255, 255, 0.9);
}

/* 顶栏提示条：保证正文可读 */
.prd-ab-banner :deep(.n-alert-body) {
  color: rgba(255, 255, 255, 0.92) !important;
}

.prd-ab-banner :deep(.n-alert-body__content) {
  color: rgba(255, 255, 255, 0.92) !important;
}

.ml-2 {
  margin-left: 0.35rem;
}

.mr-1 {
  margin-right: 0.25rem;
}

.mb-1 {
  margin-bottom: 0.25rem;
}
</style>
