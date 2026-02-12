<template>
  <div>
    <table border="1" cellpadding="8" cellspacing="0">
      <thead>
        <tr>
          <th>ID</th>
          <th>任务名</th>
          <th>店铺</th>
          <th>上次状态</th>
          <th>上次运行时间</th>
          <th>操作</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="t in tasks" :key="t.id">
          <td>{{ t.id }}</td>
          <td>{{ t.name }}</td>
          <td>{{ t.shop_name }}</td>
          <td>{{ t.last_status }}</td>
          <td>{{ t.last_run_at }}</td>
          <td>
            <button @click="rerun(t.id)" :disabled="loadingIds.has(t.id)">重试</button>
            <button @click="viewRuns(t.id)">查看运行记录</button>
          </td>
        </tr>
      </tbody>
    </table>

    <div v-if="runsTaskId" style="margin-top:16px;">
      <h3>任务 {{ runsTaskId }} 的运行记录</h3>
      <table border="1" cellpadding="6" cellspacing="0">
        <thead>
          <tr>
            <th>Run ID</th>
            <th>外部 Run ID</th>
            <th>状态</th>
            <th>开始时间</th>
            <th>结束时间</th>
            <th>详情</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in runs" :key="r.id">
            <td>{{ r.id }}</td>
            <td>{{ r.external_run_id }}</td>
            <td>{{ r.status }}</td>
            <td>{{ r.started_at }}</td>
            <td>{{ r.finished_at }}</td>
            <td style="max-width:360px;word-break:break-word;">{{ r.detail }}</td>
          </tr>
        </tbody>
      </table>
      <button style="margin-top:8px;" @click="closeRuns">关闭</button>
    </div>

    <div style="margin-top:20px;">
      <h3>影刀外部运行记录（近一天）</h3>
      <button @click="loadExternalRuns">查询影刀运行记录</button>
      <div v-if="externalLoading">加载中...</div>
      <div v-if="externalError" style="color:red">{{ externalError }}</div>
      <table v-if="externalRuns.length" border="1" cellpadding="6" cellspacing="0" style="margin-top:8px;">
        <thead>
          <tr>
            <th>序号</th>
            <th>jobUuid / id</th>
            <th>scheduleUuid</th>
            <th>robotUuid</th>
            <th>createTime</th>
            <th>status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(r, idx) in externalRuns" :key="idx">
            <td>{{ idx+1 }}</td>
            <td>{{ r.jobUuid || r.jobUuidList || r.id || r.jobUuid }}</td>
            <td>{{ r.scheduleUuid || r.schedule_uuid }}</td>
            <td>{{ r.robotUuid || r.robot_uuid }}</td>
            <td>{{ r.createTime || r.create_time }}</td>
            <td>{{ r.status }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const tasks = ref([])
const loadingIds = ref(new Set())

const load = async () => {
  const res = await axios.get('/api/tasks')
  tasks.value = res.data
}

const runs = ref([])
const runsTaskId = ref(null)

const viewRuns = async (taskId) => {
  try {
    const res = await axios.get(`/api/tasks/${taskId}/runs`)
    runs.value = res.data
    runsTaskId.value = taskId
  } catch (e) {
    alert('获取运行记录失败: ' + e)
  }
}

const closeRuns = () => {
  runsTaskId.value = null
  runs.value = []
}

const externalRuns = ref([])
const externalLoading = ref(false)
const externalError = ref("")

const loadExternalRuns = async () => {
  externalError.value = ""
  externalLoading.value = true
  try {
    const res = await axios.get(`/api/external/runs`)
    // 根据影刀返回结构，data 可能包了一层 data 或直接为记录数组
    let data = res.data
    if (data.get && typeof data.get === 'function') {
      // unlikely, but keep safe
    }
    // 尝试解析常见结构
    if (data.data && Array.isArray(data.data.records || data.data.list || data.data)) {
      externalRuns.value = data.data.records || data.data.list || data.data
    } else if (Array.isArray(data.records)) {
      externalRuns.value = data.records
    } else if (Array.isArray(data.list)) {
      externalRuns.value = data.list
    } else if (Array.isArray(data)) {
      externalRuns.value = data
    } else {
      externalRuns.value = []
      externalError.value = JSON.stringify(data)
    }
  } catch (e) {
    externalError.value = e.toString()
  } finally {
    externalLoading.value = false
  }
}

const rerun = async (id) => {
  loadingIds.value.add(id)
  try {
    const res = await axios.post(`/api/tasks/${id}/rerun`)
    const runId = res.data.run_id
    alert('已加入重试队列，run_id: ' + (runId || '无'))
  } catch (e) {
    alert('调用失败: ' + e)
  } finally {
    loadingIds.value.delete(id)
    load()
  }
}

onMounted(load)
</script>
