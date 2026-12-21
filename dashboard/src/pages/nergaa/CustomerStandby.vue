<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs :items="[{ label: 'Hot standby', route: '/nergaa-standby' }]" />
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
				A live copy of each protected site, a few seconds behind. To protect a site, write to support;
				we send a one-time command for its server.
			</p>

			<div v-if="data" class="overflow-x-auto rounded-lg border border-outline-gray-2">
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
							<td class="px-3 py-2 text-ink-gray-7">{{ ago(s.files_last_sync) }}</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ ago(s.last_heartbeat) }}</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ s.location || "Nairobi" }}</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>
	</div>
</template>

<script setup>
import { Badge, Breadcrumbs, Button } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import Header from "@/components/Header.vue";
import { ago, call, errorText, lagText, theme } from "./admin/admin";
import StatTiles from "./admin/StatTiles.vue";

const data = ref(null);
const loading = ref(false);
const error = ref("");

const tiles = computed(() => {
	const s = data.value.summary;
	return [
		{ label: "Protected sites", value: s.protected, hint: `${s.healthy} replicating cleanly` },
		{ label: "Need attention", value: s.attention, tone: "red" },
		{ label: "Worst lag", value: lagText(s.max_lag), tone: s.max_lag > 300 ? "red" : "green" },
	];
});

async function load() {
	loading.value = true;
	try {
		data.value = await call("standby_mine");
		error.value = "";
	} catch (e) {
		error.value = errorText(e);
	} finally {
		loading.value = false;
	}
}

onMounted(load);
</script>
