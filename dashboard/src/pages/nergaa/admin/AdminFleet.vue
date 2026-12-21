<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'Fleet', route: '/nergaa-admin/fleet' },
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

			<section v-if="data">
				<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Servers</h2>
				<div class="overflow-x-auto rounded-lg border border-outline-gray-2">
					<table class="w-full text-base">
						<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
							<tr>
								<th class="px-3 py-2 font-medium">Server</th>
								<th class="px-3 py-2 font-medium">Team</th>
								<th class="px-3 py-2 font-medium">Status</th>
								<th class="px-3 py-2 font-medium">Where</th>
							</tr>
						</thead>
						<tbody>
							<tr v-if="!data.servers.length">
								<td colspan="4" class="px-3 py-6 text-center text-ink-gray-5">No servers yet.</td>
							</tr>
							<tr
								v-for="s in data.servers"
								:key="s.name"
								class="border-t border-outline-gray-1 align-top"
							>
								<td class="px-3 py-2">
									<div class="font-medium text-ink-gray-9">{{ s.name }}</div>
									<div class="text-sm text-ink-gray-5">{{ s.public_ip || s.role }}</div>
									<div v-if="s.error" class="mt-1 text-sm text-ink-red-4">{{ s.error }}</div>
								</td>
								<td class="px-3 py-2 text-ink-gray-7">{{ s.team_title || s.team || "—" }}</td>
								<td class="px-3 py-2">
									<Badge :label="s.suspended ? 'Suspended' : s.status" :theme="theme(s.suspended ? 'Failed' : s.status)" />
								</td>
								<td class="px-3 py-2 text-ink-gray-7">
									{{ s.hosting || s.source || "—" }}
									<span v-if="s.region"> · {{ s.region }}</span>
								</td>
							</tr>
						</tbody>
					</table>
				</div>
			</section>

			<section v-if="data">
				<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Cloud accounts</h2>
				<div
					v-if="!data.accounts.length"
					class="rounded-lg border border-outline-gray-2 px-4 py-6 text-center text-base text-ink-gray-5"
				>
					None.
				</div>
				<div
					v-for="a in data.accounts"
					:key="a.name"
					class="flex items-center gap-3 border-b border-outline-gray-1 py-2 text-base"
				>
					<Badge :label="a.status" :theme="theme(a.status)" />
					<span class="flex-1 truncate font-medium text-ink-gray-9">{{ a.account_name }}</span>
					<span class="text-ink-gray-6">{{ a.provider }}</span>
					<span class="text-ink-gray-6">{{ a.team_title || a.team || "NERGAA" }}</span>
					<span v-if="a.offer_to_customers" class="text-sm text-ink-gray-5">offered</span>
				</div>
			</section>

			<div v-if="data" class="grid gap-5 lg:grid-cols-2">
				<section>
					<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Orders waiting for payment</h2>
					<div
						v-if="!data.orders.length"
						class="rounded-lg border border-outline-gray-2 px-4 py-6 text-center text-base text-ink-gray-5"
					>
						None.
					</div>
					<div
						v-for="o in data.orders"
						:key="o.name"
						class="flex items-center gap-3 border-b border-outline-gray-1 py-2 text-base"
					>
						<span class="flex-1 truncate font-medium text-ink-gray-9">{{ o.team_title || o.team }}</span>
						<span class="text-ink-gray-6">{{ o.role }} · {{ o.size_label }}</span>
						<span>{{ money(o.price_usd) }} USD</span>
					</div>
				</section>
				<section>
					<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Own-server connections</h2>
					<div
						v-if="!data.connections.length"
						class="rounded-lg border border-outline-gray-2 px-4 py-6 text-center text-base text-ink-gray-5"
					>
						None pending or failed.
					</div>
					<div
						v-for="c in data.connections"
						:key="c.name"
						class="border-b border-outline-gray-1 py-2 text-base"
					>
						<div class="flex items-center gap-2">
							<Badge :label="c.status" :theme="theme(c.status)" />
							<span class="font-medium text-ink-gray-9">{{ c.team_title || c.team }}</span>
							<span class="text-ink-gray-6">{{ c.role }} {{ c.public_ip || "" }}</span>
						</div>
						<div v-if="c.error" class="mt-1 text-sm text-ink-red-4">{{ c.error }}</div>
					</div>
				</section>
			</div>
		</div>
	</div>
</template>

<script setup>
import { Badge, Breadcrumbs, Button } from "frappe-ui";
import { computed, onMounted, ref } from "vue";
import Header from "@/components/Header.vue";
import { call, errorText, money, theme } from "./admin";
import StatTiles from "./StatTiles.vue";

const data = ref(null);
const loading = ref(false);
const error = ref("");

const tiles = computed(() => {
	const s = data.value.summary;
	return [
		{ label: "Servers", value: s.servers, hint: `${s.active} active` },
		{ label: "Need attention", value: s.attention, tone: "red" },
		{ label: "Unpaid orders", value: s.unpaid_orders },
		{ label: "Pending connections", value: s.pending_connections },
	];
});

async function load() {
	loading.value = true;
	try {
		data.value = await call("admin_fleet");
		error.value = "";
	} catch (e) {
		error.value = errorText(e);
	} finally {
		loading.value = false;
	}
}

onMounted(load);
</script>
