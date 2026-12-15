<script setup>
// 没存进档案的学习记录：地图上只占一个小按钮，点开逐份列出来——等着存的「再存一次」，被拒收的「重新送去存」，
// 每份都能单独「复制学习记录」（回到对话里粘贴发送）。宽屏在地图底部，窄栏放在「页面有点窄」里。
import { reactive, ref } from "vue";

const props = defineProps({ desk: Object });
const open = ref(false);
const copied = reactive({});
const when = (at) => { const d = new Date(at || 0); return at ? `${d.getMonth() + 1}月${d.getDate()}日 ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}` : ""; };
function copy(r) {
  props.desk.copyOne(r.key).then((ok) => {
    copied[r.key] = ok ? "已复制，回对话粘贴" : "没复制成功";
    setTimeout(() => { delete copied[r.key]; }, 4000);
  });
}
</script>

<template>
  <div class="rescue">
    <div v-if="open" class="rescue-card" role="dialog" aria-label="没存好的学习记录">
      <p class="rescue-tip">这些练习做完了，记录还没存进学习档案。先点「再存一次」；还不行就复制学习记录，回到对话里粘贴发送。</p>
      <ul>
        <li v-for="r in desk.state.records" :key="r.key">
          <div class="rr-head">
            <b>练习 {{ r.session }}</b>
            <span :class="['rr-state', r.state]">{{ r.state === "rejected" ? "被存档拒收" : "等着存" }}</span>
          </div>
          <small v-if="r.at">做完：{{ when(r.at) }}</small>
          <small v-if="r.error" class="rr-err">{{ r.error }}</small>
          <div class="rr-act">
            <button type="button" @click="desk.saveOne(r.key)">{{ r.state === "rejected" ? "重新送去存" : "再存一次" }}</button>
            <button type="button" class="ghost" @click="copy(r)">{{ copied[r.key] || "复制学习记录" }}</button>
          </div>
        </li>
      </ul>
    </div>
    <button class="desk-chip" type="button" :aria-expanded="open" @click="open = !open">
      {{ desk.state.unsaved }} · {{ open ? "收起" : "看看" }}
    </button>
  </div>
</template>
