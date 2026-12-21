<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'Private sites', route: '/nergaa-admin/private-sites' },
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
			<p class="text-base text-ink-gray-6">
				Sites the desktop app created on the private host. They keep a NERGAA Cloud address and do not
				appear in Press Sites.
			</p>
			<div v-if="data" class="overflow-x-auto rounded-lg border border-outline-gray-2">
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Site</th>
							<th class="px-3 py-2 font-medium">Team</th>
							<th class="px-3 py-2 font-medium">Status</th>
							<th class="px-3 py-2 font-medium">Address</th>
							<th class="px-3 py-2 font-medium">Plan</th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!data.sites.length">
							<td colspan="5" class="px-3 py-6 text-center text-ink-gray-5">No private sites yet.</td>
						</tr>
						<tr
							v-for="s in data.sites"
							:key="s.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2">
								<div class="font-medium text-ink-gray-9">{{ s.site }}</div>
								<div v-if="s.error" class="mt-1 text-sm text-ink-red-4">{{ s.error }}</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ s.team_title || s.team }}</td>
							<td class="px-3 py-2">
								<Badge :label="s.status" :theme="theme(s.status)" />
							</td>
							<td class="px-3 py-2">
								<Badge :label="s.domain_status || 'Pending'" :theme="theme(s.domain_status)" />
							</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ s.billing_plan || "—" }}</td>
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
import { call, errorText, theme } from "./admin";
import StatTiles from "./StatTiles.vue";

const data = ref(null);
const loading = ref(false);
const error = ref("");

const tiles = computed(() => {
	const s = data.value.summary;
	return [
		{ label: "Private sites", value: s.sites, hint: `${s.active} active` },
		{ label: "Building", value: s.pending },
		{ label: "Broken", value: s.broken, tone: "red" },
	];
});

async function load() {
	loading.value = true;
	try {
		data.value = await call("admin_private_sites");
		error.value = "";
	} catch (e) {
		error.value = errorText(e);
	} finally {
		loading.value = false;
	}
}

onMounted(load);
</script>
