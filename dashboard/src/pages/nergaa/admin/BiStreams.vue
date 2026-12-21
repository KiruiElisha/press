<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'BI streaming', route: '/nergaa-admin/bi' },
				]"
			/>
			<template #actions>
				<Button label="Refresh" :loading="loading" @click="load">
					<template #prefix><lucide-refresh-cw class="h-4 w-4" /></template>
				</Button>
			</template>
		</Header>

		<div class="space-y-5 p-5">
			<div
				v-if="error"
				class="rounded-md border border-outline-red-2 bg-surface-red-1 px-4 py-3 text-base text-ink-red-4"
			>
				{{ error }}
			</div>

			<StatTiles v-if="data" :tiles="tiles" />

			<p v-if="data" class="text-base text-ink-gray-6">
				Each site below streams its database changes to Nergaa BI in real time.
				Customers switch a stream on from Nergaa BI; pausing it here stops
				sending until it is restarted.
			</p>

			<div
				v-if="data"
				class="overflow-x-auto rounded-lg border border-outline-gray-2"
			>
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Site</th>
							<th class="px-3 py-2 font-medium">State</th>
							<th class="px-3 py-2 font-medium">Database server</th>
							<th class="px-3 py-2 font-medium">Last change sent</th>
							<th class="px-3 py-2 text-right font-medium">Rows sent</th>
							<th class="px-3 py-2"></th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!data.streams.length">
							<td colspan="6" class="px-3 py-6 text-center text-ink-gray-5">
								No site streams to Nergaa BI yet.
							</td>
						</tr>
						<tr
							v-for="s in data.streams"
							:key="s.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2">
								<div class="font-medium text-ink-gray-9">{{ s.site }}</div>
								<div class="text-sm text-ink-gray-5">{{ s.team_title }}</div>
							</td>
							<td class="px-3 py-2">
								<Badge
									:label="s.enabled ? s.state || 'Starting' : 'Off'"
									:theme="s.enabled ? theme(s.state) : 'gray'"
								/>
								<div
									v-if="s.detail"
									class="mt-1 max-w-sm text-sm text-ink-gray-6"
								>
									{{ s.detail }}
								</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ s.database_server || "—" }}
								<div v-if="s.database_name" class="text-sm text-ink-gray-5">
									{{ s.database_name }}
								</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ ago(s.last_sent_at) }}
							</td>
							<td class="px-3 py-2 text-right tabular-nums text-ink-gray-8">
								{{ Number(s.rows_sent || 0).toLocaleString() }}
							</td>
							<td class="px-3 py-2 text-right">
								<Button
									size="sm"
									:label="s.enabled ? 'Pause' : 'Restart'"
									:loading="busy === s.name"
									@click="toggle(s)"
								/>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>
	</div>
</template>

<script setup>
import { Badge, Breadcrumbs, Button } from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'
import Header from '@/components/Header.vue'
import { ago, call, errorText, theme } from './admin'
import StatTiles from './StatTiles.vue'

const data = ref(null)
const loading = ref(false)
const error = ref('')
const busy = ref('')

const tiles = computed(() => {
	const s = data.value.summary
	return [
		{ label: 'Streams on', value: s.on },
		{ label: 'Streaming cleanly', value: s.healthy, tone: 'green' },
		{ label: 'With problems', value: s.problems, tone: 'red' },
		{ label: 'Rows sent', value: Number(s.rows_sent || 0).toLocaleString() },
	]
})

async function load() {
	loading.value = true
	try {
		data.value = await call('admin_bi_streams')
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	} finally {
		loading.value = false
	}
}

async function toggle(s) {
	busy.value = s.name
	try {
		await call('admin_bi_stream_toggle', {
			site: s.name,
			enabled: s.enabled ? 0 : 1,
		})
		toast.success(s.enabled ? `${s.site} paused` : `${s.site} restarting`)
		load()
	} catch (e) {
		toast.error(errorText(e))
	} finally {
		busy.value = ''
	}
}

let timer
onMounted(() => {
	load()
	timer = setInterval(() => !document.hidden && !loading.value && load(), 60000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>
