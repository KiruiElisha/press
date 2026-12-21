<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'Hot standby', route: '/nergaa-admin/standby' },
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

			<!-- Replica servers -->
			<section v-if="data">
				<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">
					Replica servers
				</h2>
				<div v-if="!data.replicas.length" class="text-base text-ink-gray-5">
					No replica servers yet. Add one in desk (DR Replica Server).
				</div>
				<div class="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
					<div
						v-for="r in data.replicas"
						:key="r.name"
						class="rounded-lg border border-outline-gray-2 px-4 py-3"
					>
						<div class="flex items-center gap-2">
							<lucide-server class="h-4 w-4 text-ink-gray-5" />
							<span
								class="flex-1 truncate text-base font-medium text-ink-gray-9"
							>
								{{ r.server_name || r.name }}
							</span>
							<Badge :label="r.status" :theme="theme(r.status)" />
						</div>
						<div class="mt-2 grid grid-cols-2 gap-1 text-sm text-ink-gray-6">
							<span>{{ r.location || "No location" }}</span>
							<span class="text-right"
								>{{ r.sites }}
								site{{ r.sites === 1 ? "" : "s" }}</span
							>
							<span>MariaDB {{ r.mariadb_version || "?" }}</span>
							<span class="text-right">seen {{ ago(r.last_seen) }}</span>
						</div>
					</div>
				</div>
			</section>

			<!-- Protected sites -->
			<section v-if="data">
				<div class="mb-2 flex flex-wrap items-center gap-3">
					<h2 class="flex-1 text-lg font-semibold text-ink-gray-9">
						Protected sites
					</h2>
					<TabButtons
						:buttons="[
							{ label: `All (${liveSites.length})`, value: 'all' },
							{ label: `Needs attention (${troubled.length})`, value: 'attention' },
						]"
						v-model="siteTab"
					/>
				</div>
				<div class="overflow-x-auto rounded-lg border border-outline-gray-2">
					<table class="w-full text-base">
						<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
							<tr>
								<th class="px-3 py-2 font-medium">Site</th>
								<th class="px-3 py-2 font-medium">Status</th>
								<th class="px-3 py-2 font-medium">Lag</th>
								<th class="px-3 py-2 font-medium">Files synced</th>
								<th class="px-3 py-2 font-medium">Heartbeat</th>
								<th class="px-3 py-2 font-medium">Replica</th>
								<th class="px-3 py-2"></th>
							</tr>
						</thead>
						<tbody>
							<tr v-if="!shownSites.length">
								<td colspan="7" class="px-3 py-6 text-center text-ink-gray-5">
									{{ siteTab === "attention" ? "Every site is healthy." : "No protected sites yet." }}
								</td>
							</tr>
							<tr
								v-for="s in shownSites"
								:key="s.name"
								class="border-t border-outline-gray-1 align-top"
							>
								<td class="px-3 py-2">
									<div class="font-medium text-ink-gray-9">{{ s.site }}</div>
									<div class="text-sm text-ink-gray-5">
										{{ s.customer || s.team || "" }}
									</div>
									<div
										v-if="s.last_error || s.alert_state"
										class="mt-1 max-w-md text-sm text-ink-red-4"
									>
										{{ s.alert_state || s.last_error }}
									</div>
								</td>
								<td class="px-3 py-2">
									<Badge :label="s.status" :theme="theme(s.status)" />
									<div v-if="s.fence" class="mt-1 text-sm text-ink-gray-5">
										source fenced
									</div>
								</td>
								<td
									class="px-3 py-2"
									:class="(s.lag_seconds || 0) > 300 ? 'text-ink-red-4 font-medium' : 'text-ink-gray-8'"
								>
									{{ lagText(s.lag_seconds) }}
									<div
										v-if="s.transactions_behind"
										class="text-sm text-ink-gray-5"
									>
										{{ s.transactions_behind }}
										behind
									</div>
								</td>
								<td class="px-3 py-2 text-ink-gray-7">
									{{ ago(s.files_last_sync) }}
								</td>
								<td class="px-3 py-2 text-ink-gray-7">
									{{ ago(s.last_heartbeat) }}
								</td>
								<td class="px-3 py-2 text-ink-gray-7">
									{{ s.replica_server || "—" }}
								</td>
								<td class="px-3 py-2 text-right">
									<Dropdown :options="menu(s)">
										<Button variant="ghost">
											<template #icon
												><lucide-more-horizontal class="h-4 w-4" /></template
											>
										</Button>
									</Dropdown>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<div v-if="data" class="grid gap-5 lg:grid-cols-2">
				<!-- Queued work on the replicas -->
				<section>
					<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">
						Queued actions
					</h2>
					<div
						v-if="!data.actions.length"
						class="rounded-lg border border-outline-gray-2 px-4 py-6 text-center text-base text-ink-gray-5"
					>
						Nothing queued.
					</div>
					<div
						v-for="a in data.actions"
						:key="a.name"
						class="flex items-center gap-3 border-b border-outline-gray-1 py-2 text-base"
					>
						<Badge :label="a.status" :theme="theme(a.status)" />
						<span class="font-medium text-ink-gray-9">{{ a.action }}</span>
						<span class="flex-1 truncate text-ink-gray-6"
							>{{ a.protected_site || a.replica_server }}</span
						>
						<span class="text-sm text-ink-gray-5">{{ ago(a.creation) }}</span>
					</div>
				</section>

				<!-- What happened -->
				<section>
					<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">
						Recent events
					</h2>
					<div
						v-if="!data.events.length"
						class="rounded-lg border border-outline-gray-2 px-4 py-6 text-center text-base text-ink-gray-5"
					>
						No events yet.
					</div>
					<div
						v-for="e in data.events"
						:key="e.name"
						class="flex gap-3 border-b border-outline-gray-1 py-2"
					>
						<span
							class="mt-1.5 h-2 w-2 shrink-0 rounded-full"
							:class="{
								'bg-surface-red-5': e.severity === 'Critical',
								'bg-surface-amber-3': e.severity === 'Warning',
								'bg-surface-gray-4': e.severity === 'Info',
							}"
						/>
						<div class="min-w-0 flex-1">
							<div class="text-base text-ink-gray-9">
								{{ e.event_type }}
								<span class="text-ink-gray-5"
									>· {{ e.protected_site || e.replica_server }}</span
								>
							</div>
							<div v-if="e.message" class="truncate text-sm text-ink-gray-6">
								{{ e.message }}
							</div>
						</div>
						<span class="shrink-0 text-sm text-ink-gray-5"
							>{{ ago(e.creation) }}</span
						>
					</div>
				</section>
			</div>
		</div>

		<Dialog
			v-if="failover"
			v-model="failoverOpen"
			:options="{ title: `Fail over ${failover.site}?`, size: 'md' }"
		>
			<template #body-content>
				<div class="space-y-3 text-base text-ink-gray-8">
					<p>
						The standby copy on <b>{{ failover.replica_server }}</b> becomes the
						live, writable site. This can't be undone from here: the old server
						has to be onboarded again afterwards.
					</p>
					<FormControl
						label="Type the site name to confirm"
						v-model="confirmText"
						:placeholder="failover.site"
					/>
					<ErrorMessage :message="failoverError" />
				</div>
			</template>
			<template #actions>
				<Button
					class="w-full"
					variant="solid"
					theme="red"
					label="Fail over now"
					:disabled="confirmText.trim().toLowerCase() !== failover.site"
					:loading="busy"
					@click="doFailover"
				/>
			</template>
		</Dialog>
	</div>
</template>

<script setup>
import {
	Badge,
	Breadcrumbs,
	Button,
	Dialog,
	Dropdown,
	ErrorMessage,
	FormControl,
	TabButtons,
} from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'
import Header from '@/components/Header.vue'
import { ago, call, errorText, lagText, theme } from './admin'
import StatTiles from './StatTiles.vue'

const data = ref(null)
const loading = ref(false)
const error = ref('')
const siteTab = ref('all')
const failover = ref(null)
const failoverOpen = ref(false)
const confirmText = ref('')
const failoverError = ref('')
const busy = ref(false)

const liveSites = computed(() =>
	(data.value?.sites || []).filter((s) => s.status !== 'Removed'),
)
const troubled = computed(() =>
	liveSites.value.filter(
		(s) =>
			['Degraded', 'Failing Over', 'Failed Over'].includes(s.status) ||
			s.alert_state,
	),
)
const shownSites = computed(() =>
	siteTab.value === 'attention' ? troubled.value : liveSites.value,
)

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
			label: 'Replicas online',
			value: `${s.replicas_online} / ${s.replicas}`,
			tone: s.replicas && s.replicas_online === s.replicas ? 'green' : 'red',
		},
		{
			label: 'Worst lag',
			value: lagText(s.max_lag),
			tone: s.max_lag > 300 ? 'red' : 'green',
		},
	]
})

const LABELS = {
	pause: 'Pause replication',
	resume: 'Resume replication',
	reseed: 'Take a fresh copy',
	backup_now: 'Back up on the replica now',
}

function menu(s) {
	const items = s.actions.map((a) => ({
		label: LABELS[a],
		onClick: () => act(s, a),
	}))
	if (s.can_fail_over) {
		items.push({
			label: 'Fail over…',
			onClick: () => {
				failover.value = s
				confirmText.value = ''
				failoverError.value = ''
				failoverOpen.value = true
			},
		})
	}
	items.push({
		label: 'Open in desk',
		onClick: () => window.open(`/app/protected-site/${s.name}`, '_blank'),
	})
	return items
}

async function load() {
	loading.value = true
	try {
		data.value = await call('admin_standby')
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	} finally {
		loading.value = false
	}
}

async function act(s, action) {
	try {
		const msg = await call('admin_standby_action', { site: s.name, action })
		toast.success(msg || 'Queued')
		load()
	} catch (e) {
		toast.error(errorText(e))
	}
}

async function doFailover() {
	busy.value = true
	failoverError.value = ''
	try {
		const msg = await call('admin_standby_action', {
			site: failover.value.name,
			action: 'failover',
			confirm_site: confirmText.value,
		})
		toast.success(msg || 'Failover queued')
		failoverOpen.value = false
		load()
	} catch (e) {
		failoverError.value = errorText(e)
	} finally {
		busy.value = false
	}
}

// Replication health changes by the minute: keep it current while the page is open, quietly.
let timer
onMounted(() => {
	load()
	timer = setInterval(() => !document.hidden && !loading.value && load(), 60000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>
