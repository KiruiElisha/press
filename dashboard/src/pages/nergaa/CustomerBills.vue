<template>
	<div class="space-y-5 p-5">
		<div
			v-if="error"
			class="rounded-md border border-outline-red-2 bg-surface-red-1 px-4 py-3 text-base text-ink-red-4"
		>
			{{ error }}
		</div>
		<div
			v-if="paidMessage"
			class="rounded-md border border-outline-gray-2 px-4 py-3 text-base text-ink-gray-8"
		>
			{{ paidMessage }}
		</div>

		<div v-if="data" class="grid grid-cols-2 gap-3 md:grid-cols-3">
			<div class="rounded-lg border border-outline-gray-2 px-4 py-3">
				<div class="text-sm text-ink-gray-5">This month</div>
				<div class="mt-1 text-2xl font-semibold text-ink-gray-9">
					{{ money(data.running_monthly_usd) }} USD
				</div>
				<div v-if="kes(data.running_monthly_usd)" class="text-sm text-ink-gray-5">
					{{ kes(data.running_monthly_usd) }}
				</div>
			</div>
			<div class="rounded-lg border border-outline-gray-2 px-4 py-3">
				<div class="text-sm text-ink-gray-5">Open bills</div>
				<div class="mt-1 text-2xl font-semibold text-ink-gray-9">{{ openBills.length }}</div>
			</div>
			<div class="rounded-lg border border-outline-gray-2 px-4 py-3">
				<div class="text-sm text-ink-gray-5">Subscriptions</div>
				<div class="mt-1 text-2xl font-semibold text-ink-gray-9">
					{{ data.subscriptions.length }}
				</div>
			</div>
		</div>

		<p class="text-base text-ink-gray-6">
			These bills cover servers, own servers and hot standby. Site credits stay on the other Billing tabs.
		</p>

		<section v-if="data">
			<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Bills</h2>
			<div class="overflow-x-auto rounded-lg border border-outline-gray-2">
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Bill</th>
							<th class="px-3 py-2 font-medium">Period</th>
							<th class="px-3 py-2 font-medium">USD</th>
							<th class="px-3 py-2 font-medium">Status</th>
							<th class="px-3 py-2"></th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!data.bills.length">
							<td colspan="5" class="px-3 py-6 text-center text-ink-gray-5">No bills yet.</td>
						</tr>
						<tr
							v-for="b in data.bills"
							:key="b.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2">
								<div class="font-medium text-ink-gray-9">{{ b.name }}</div>
								<div class="text-sm text-ink-gray-5">
									{{ (b.items || []).map((i) => i.description).join(" · ") }}
								</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ b.period_start }} to {{ b.period_end }}
							</td>
							<td class="px-3 py-2">{{ money(b.total) }}</td>
							<td class="px-3 py-2">
								<Badge :label="b.status" :theme="theme(b.status)" />
								<div v-if="b.status !== 'Paid'" class="mt-1 text-sm text-ink-gray-5">
									due {{ b.due_date }}
								</div>
							</td>
							<td class="px-3 py-2 text-right">
								<Button
									v-if="['Unpaid', 'Overdue'].includes(b.status)"
									variant="solid"
									label="Pay"
									@click="payBill = { bill: b.name, total: b.total, kind: 'bill', title: b.name }"
								/>
								<span v-else class="text-sm text-ink-gray-5">{{ b.receipt || "" }}</span>
							</td>
						</tr>
					</tbody>
				</table>
			</div>
		</section>

		<section v-if="data">
			<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Subscriptions</h2>
			<div
				v-if="!data.subscriptions.length"
				class="rounded-lg border border-outline-gray-2 px-4 py-6 text-center text-base text-ink-gray-5"
			>
				Nothing billed yet.
			</div>
			<div
				v-for="s in data.subscriptions"
				:key="s.name"
				class="flex items-center gap-3 border-b border-outline-gray-1 py-2 text-base"
			>
				<span class="flex-1 truncate font-medium text-ink-gray-9">{{ s.label || s.plan }}</span>
				<span class="text-ink-gray-6">{{ s.service }}</span>
				<span>{{ money(s.price_usd) }} USD / month</span>
			</div>
		</section>

		<PayBillDialog
			v-if="payBill"
			:order="payBill"
			@close="payBill = null"
			@paid="onPaid"
		/>
	</div>
</template>

<script setup>
import { Badge, Button } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { toast } from "vue-sonner";
import PayBillDialog from "./PayBillDialog.vue";
import { call, errorText, money } from "./api";
import { theme } from "./admin/admin";

function kes(usd) {
	const rate = data.value?.kes_per_usd;
	return rate ? `about KES ${Math.ceil(usd * rate).toLocaleString()}` : "";
}

const route = useRoute();
const data = ref(null);
const error = ref("");
const payBill = ref(null);
const paidMessage = ref("");
let stopped = false;

const openBills = computed(() =>
	(data.value?.bills || []).filter((b) => ["Unpaid", "Overdue"].includes(b.status)),
);

async function load() {
	try {
		data.value = await call("service_bills");
		error.value = "";
	} catch (e) {
		error.value = errorText(e);
	}
}

function onPaid() {
	payBill.value = null;
	toast.success("Paid, thank you.");
	load();
}

function watchPayment(topup) {
	paidMessage.value = "Checking your payment…";
	let tries = 0;
	const tick = () => {
		if (stopped) return;
		call("status", { name: topup })
			.then((s) => {
				if (s.status === "Completed") {
					paidMessage.value = "";
					toast.success("Paid, thank you.");
					load();
					return;
				}
				if (["Failed", "Cancelled"].includes(s.status)) {
					paidMessage.value = s.error || "The payment didn't go through.";
					return;
				}
				if (++tries < 40) setTimeout(tick, 4000);
				else
					paidMessage.value =
						"Still waiting for the payment. This page updates when it arrives.";
			})
			.catch((e) => {
				paidMessage.value = errorText(e);
			});
	};
	tick();
}

onMounted(() => {
	load();
});
watch(
	() => route.query.paid,
	(paid) => {
		if (paid) watchPayment(paid);
	},
	{ immediate: true },
);
onBeforeUnmount(() => {
	stopped = true;
});
</script>
