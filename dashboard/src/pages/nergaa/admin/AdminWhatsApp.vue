<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'WhatsApp', route: '/nergaa-admin/whatsapp' },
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
				Customers link phones in ERPNext. This page shows whether each team has a gateway account.
				Notify number:
				{{ data.settings.notify_number || "not set" }}.
			</p>
			<div v-if="data" class="overflow-x-auto rounded-lg border border-outline-gray-2">
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Team</th>
							<th class="px-3 py-2 font-medium">Status</th>
							<th class="px-3 py-2 font-medium">Gateway account</th>
							<th class="px-3 py-2 font-medium">Updated</th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!data.accounts.length">
							<td colspan="4" class="px-3 py-6 text-center text-ink-gray-5">No WhatsApp accounts yet.</td>
						</tr>
						<tr
							v-for="a in data.accounts"
							:key="a.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2 font-medium text-ink-gray-9">{{ a.team_title || a.team }}</td>
							<td class="px-3 py-2">
								<Badge :label="a.status" :theme="theme(a.status)" />
								<div v-if="a.error" class="mt-1 text-sm text-ink-red-4">{{ a.error }}</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ a.gateway_account || "—" }}</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ ago(a.modified) }}</td>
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
import { ago, call, errorText, theme } from "./admin";
import StatTiles from "./StatTiles.vue";

const data = ref(null);
const loading = ref(false);
const error = ref("");

const tiles = computed(() => {
	const s = data.value.summary;
	return [
		{ label: "Accounts", value: s.accounts, hint: `${s.active} active` },
		{ label: "Failed", value: s.failed, tone: "red" },
		{
			label: "Notify",
			value: s.notify_ready ? "Ready" : "Not set",
			tone: s.notify_ready ? "green" : "red",
		},
	];
});

async function load() {
	loading.value = true;
	try {
		data.value = await call("admin_whatsapp");
		error.value = "";
	} catch (e) {
		error.value = errorText(e);
	} finally {
		loading.value = false;
	}
}

onMounted(load);
</script>
