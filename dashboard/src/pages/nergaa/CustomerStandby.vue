<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[{ label: 'Hot standby', route: '/nergaa-standby' }]"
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

			<p class="text-base text-ink-gray-6">
				A live copy of each protected site, a few seconds behind. To protect a
				site, write to support; we send a one-time command for its server.
			</p>

			<div
				v-if="data"
				class="overflow-x-auto rounded-lg border border-outline-gray-2"
			>
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Site</th>
							<th class="px-3 py-2 font-medium">Status</th>
							<th class="px-3 py-2 font-medium">Lag</th>
							<th class="px-3 py-2 font-medium">Files synced</th>
							<th class="px-3 py-2 font-medium">Heartbeat</th>
							<th class="px-3 py-2 font-medium">Standby</th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!data.sites.length">
							<td colspan="6" class="px-3 py-6 text-center text-ink-gray-5">
								No sites on hot standby yet.
							</td>
						</tr>
						<tr
							v-for="s in data.sites"
							:key="s.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2">
								<div class="font-medium text-ink-gray-9">{{ s.site }}</div>
								<div
									v-if="s.last_error || s.alert_state"
									class="mt-1 max-w-md text-sm text-ink-red-4"
								>
									{{ s.alert_state || s.last_error }}
								</div>
							</td>
							<td class="px-3 py-2">
								<Badge :label="s.status" :theme="theme(s.status)" />
							</td>
							<td
								class="px-3 py-2"
								:class="(s.lag_seconds || 0) > 300 ? 'font-medium text-ink-red-4' : 'text-ink-gray-8'"
							>
								{{ lagText(s.lag_seconds) }}
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ ago(s.files_last_sync) }}
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ ago(s.last_heartbeat) }}
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ s.location || "Nairobi" }}
							</td>
						</tr>
					</tbody>
				</table>
			</div>

			<div class="flex items-center justify-between pt-3">
				<div>
					<h2 class="text-lg font-semibold text-ink-gray-9">
						With Frappe Cloud
					</h2>
					<p class="mt-1 text-base text-ink-gray-6">
						A site kept on your Frappe Cloud account and here, one a copy of the
						other from regular backups. One address; it moves to the copy if the
						main site stops answering.
					</p>
				</div>
				<Button label="Add" :disabled="!fc" @click="adding = true">
					<template #prefix><lucide-plus class="h-4 w-4" /></template>
				</Button>
			</div>

			<div
				v-if="fc"
				class="overflow-x-auto rounded-lg border border-outline-gray-2"
			>
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Address</th>
							<th class="px-3 py-2 font-medium">Main site</th>
							<th class="px-3 py-2 font-medium">Status</th>
							<th class="px-3 py-2 font-medium">Copy as of</th>
							<th class="px-3 py-2 font-medium">Next copy</th>
							<th class="px-3 py-2"></th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!fc.standbys.length">
							<td colspan="6" class="px-3 py-6 text-center text-ink-gray-5">
								No sites kept with Frappe Cloud yet.
							</td>
						</tr>
						<tr
							v-for="s in fc.standbys"
							:key="s.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2">
								<div class="font-medium text-ink-gray-9">{{ s.site }}</div>
								<div
									v-if="s.last_error"
									class="mt-1 max-w-md text-sm text-ink-red-4"
								>
									{{ s.last_error }}
								</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								<div>
									{{ s.primary === "Frappe Cloud" ? s.frappe_cloud_site : s.nergaa_site }}
								</div>
								<div class="text-sm text-ink-gray-5">
									on {{ s.primary }}, copy on
									{{ s.primary === "Frappe Cloud" ? s.nergaa_site : s.frappe_cloud_site }}
								</div>
							</td>
							<td class="px-3 py-2">
								<Badge :label="s.status" :theme="theme(s.status)" />
								<div
									v-if="s.step !== 'Idle'"
									class="mt-1 text-sm text-ink-gray-5"
								>
									{{ s.step }}…
								</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ ago(s.last_synced_at) }}
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ ["Active", "Setting Up"].includes(s.status) ? ago(s.next_sync) : "—" }}
							</td>
							<td class="px-3 py-2 text-right whitespace-nowrap">
								<Button
									v-if="s.status === 'Failed Over'"
									variant="solid"
									label="Switch back"
									@click="act('fc_standby_switch_back', s, `Copy what was entered on the copy back to ${s.primary}, then move ${s.site} back? Anything entered during the copy is lost.`)"
								/>
								<template v-else-if="s.status !== 'Switching Back'">
									<Button
										:label="s.status === 'Paused' ? 'Resume' : 'Pause'"
										@click="act('fc_standby_pause', s, null, { paused: s.status === 'Paused' ? 0 : 1 })"
									/>
									<Button
										class="ml-2"
										label="Remove"
										@click="act('fc_standby_remove', s, `Stop keeping ${s.site} with Frappe Cloud? Both sites stay as they are.`)"
									/>
								</template>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>
		<AddFcStandbyDialog
			v-if="adding"
			:sites="fc.sites"
			:root="fc.root"
			@added="load"
			@close="adding = false"
		/>
	</div>
</template>

<script setup>
import { Badge, Breadcrumbs, Button } from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import Header from '@/components/Header.vue'
import { confirmDialog } from '@/utils/components'
import AddFcStandbyDialog from './AddFcStandbyDialog.vue'
import { ago, call, errorText, lagText, theme } from './admin/admin'
import StatTiles from './admin/StatTiles.vue'

const data = ref(null)
const loading = ref(false)
const error = ref('')
const fc = ref(null)
const adding = ref(false)

const tiles = computed(() => {
	const s = data.value.summary
	return [
		{
			label: 'Protected sites',
			value: s.protected,
			hint: `${s.healthy} replicating cleanly`,
		},
		{ label: 'Need attention', value: s.attention, tone: 'red' },
		{
			label: 'Worst lag',
			value: lagText(s.max_lag),
			tone: s.max_lag > 300 ? 'red' : 'green',
		},
	]
})

async function load() {
	loading.value = true
	try {
		;[data.value, fc.value] = await Promise.all([
			call('standby_mine'),
			call('fc_standby_mine'),
		])
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	} finally {
		loading.value = false
	}
}

async function run(method, s, extra) {
	try {
		await call(method, { name: s.name, ...extra })
		await load()
	} catch (e) {
		toast.error(errorText(e))
	}
}

function act(method, s, question, extra = {}) {
	if (!question) return run(method, s, extra)
	confirmDialog({
		title: s.site,
		message: question,
		primaryAction: {
			label: 'Continue',
			variant: 'solid',
			onClick: async ({ hide }) => {
				await run(method, s, extra)
				hide()
			},
		},
	})
}

const route = useRoute()
onMounted(async () => {
	await load()
	adding.value = Boolean(fc.value && route.query.add === 'frappe-cloud')
})
</script>
