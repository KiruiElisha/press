<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'Bills and top-ups', route: '/nergaa-admin/bills' },
				]"
			/>
			<template #actions>
				<div class="flex gap-2">
					<Button
						label="Make this month's bills"
						:loading="making"
						@click="makeBills"
					>
						<template #prefix><lucide-file-plus class="h-4 w-4" /></template>
					</Button>
					<Button label="Refresh" :loading="loading" @click="load">
						<template #prefix><lucide-refresh-cw class="h-4 w-4" /></template>
					</Button>
				</div>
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

			<div v-if="data" class="flex flex-wrap items-center gap-3">
				<TabButtons
					:buttons="[
						{ label: `Bills (${data.bills.length})`, value: 'bills' },
						{ label: `Subscriptions (${data.subscriptions.length})`, value: 'subs' },
						{ label: `Top-ups (${data.topups.length})`, value: 'topups' },
						{ label: `Plans (${data.plans.length})`, value: 'plans' },
					]"
					v-model="tab"
				/>
				<div class="flex-1" />
				<FormControl
					v-if="tab === 'bills'"
					type="select"
					class="w-40"
					:options="['', 'Unpaid', 'Overdue', 'Paid'].map((v) => ({ label: v || 'All open and paid', value: v }))"
					v-model="status"
					@update:model-value="load"
				/>
				<FormControl
					class="w-56"
					placeholder="Search team or bill"
					v-model="search"
				>
					<template #prefix
						><lucide-search class="h-4 w-4 text-ink-gray-5" /></template
					>
				</FormControl>
			</div>

			<!-- Bills -->
			<div
				v-if="data && tab === 'bills'"
				class="overflow-x-auto rounded-lg border border-outline-gray-2"
			>
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Bill</th>
							<th class="px-3 py-2 font-medium">Team</th>
							<th class="px-3 py-2 font-medium">Period</th>
							<th class="px-3 py-2 font-medium">Due</th>
							<th class="px-3 py-2 text-right font-medium">Total (USD)</th>
							<th class="px-3 py-2 font-medium">Status</th>
							<th class="px-3 py-2"></th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!bills.length">
							<td colspan="7" class="px-3 py-6 text-center text-ink-gray-5">
								No bills.
							</td>
						</tr>
						<tr
							v-for="b in bills"
							:key="b.name"
							class="cursor-pointer border-t border-outline-gray-1 hover:bg-surface-gray-1"
							@click="openBill(b)"
						>
							<td class="px-3 py-2 font-medium text-ink-gray-9">
								{{ b.name }}
							</td>
							<td class="px-3 py-2 text-ink-gray-8">{{ b.team_title }}</td>
							<td class="px-3 py-2 text-ink-gray-6">
								{{ day(b.period_start) }}
								– {{ day(b.period_end) }}
							</td>
							<td class="px-3 py-2 text-ink-gray-6">{{ day(b.due_date) }}</td>
							<td
								class="px-3 py-2 text-right font-medium tabular-nums text-ink-gray-9"
							>
								{{ money(b.total) }}
							</td>
							<td class="px-3 py-2">
								<Badge :label="b.status" :theme="theme(b.status)" />
								<div
									v-if="b.status === 'Paid' && b.paid_on"
									class="mt-0.5 text-sm text-ink-gray-5"
								>
									{{ day(b.paid_on) }}
								</div>
							</td>
							<td class="px-3 py-2 text-right" @click.stop>
								<Button
									v-if="['Unpaid', 'Overdue'].includes(b.status)"
									label="Remind"
									size="sm"
									@click="remind(b)"
								/>
							</td>
						</tr>
					</tbody>
				</table>
			</div>

			<!-- Subscriptions -->
			<div
				v-if="data && tab === 'subs'"
				class="overflow-x-auto rounded-lg border border-outline-gray-2"
			>
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">Team</th>
							<th class="px-3 py-2 font-medium">What</th>
							<th class="px-3 py-2 font-medium">Plan</th>
							<th class="px-3 py-2 font-medium">Since</th>
							<th class="px-3 py-2 font-medium">Billed until</th>
							<th class="px-3 py-2 text-right font-medium">USD / month</th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!subs.length">
							<td colspan="6" class="px-3 py-6 text-center text-ink-gray-5">
								No active subscriptions.
							</td>
						</tr>
						<tr
							v-for="s in subs"
							:key="s.name"
							class="border-t border-outline-gray-1"
						>
							<td class="px-3 py-2 text-ink-gray-9">{{ s.team_title }}</td>
							<td class="px-3 py-2 text-ink-gray-8">
								{{ s.label }}
								<div class="text-sm text-ink-gray-5">{{ s.service }}</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">{{ s.plan }}</td>
							<td class="px-3 py-2 text-ink-gray-6">{{ day(s.start_date) }}</td>
							<td class="px-3 py-2 text-ink-gray-6">
								{{ day(s.billed_until) || "—" }}
							</td>
							<td class="px-3 py-2 text-right font-medium tabular-nums">
								{{ money(s.price_usd) }}
							</td>
						</tr>
					</tbody>
				</table>
			</div>

			<!-- Top-ups -->
			<div
				v-if="data && tab === 'topups'"
				class="overflow-x-auto rounded-lg border border-outline-gray-2"
			>
				<table class="w-full text-base">
					<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
						<tr>
							<th class="px-3 py-2 font-medium">When</th>
							<th class="px-3 py-2 font-medium">Team</th>
							<th class="px-3 py-2 font-medium">Via</th>
							<th class="px-3 py-2 text-right font-medium">Charged</th>
							<th class="px-3 py-2 text-right font-medium">Credit</th>
							<th class="px-3 py-2 font-medium">Status</th>
						</tr>
					</thead>
					<tbody>
						<tr v-if="!topups.length">
							<td colspan="6" class="px-3 py-6 text-center text-ink-gray-5">
								No top-ups.
							</td>
						</tr>
						<tr
							v-for="t in topups"
							:key="t.name"
							class="border-t border-outline-gray-1 align-top"
						>
							<td class="px-3 py-2 text-ink-gray-6">{{ ago(t.creation) }}</td>
							<td class="px-3 py-2 text-ink-gray-9">
								{{ t.team_title }}
								<div v-if="t.for_bill" class="text-sm text-ink-gray-5">
									for {{ t.for_bill }}
								</div>
							</td>
							<td class="px-3 py-2 text-ink-gray-7">
								{{ t.gateway }}
								<span v-if="t.automatic" class="text-sm text-ink-gray-5"
									>· automatic</span
								>
								<div v-if="t.receipt" class="text-sm text-ink-gray-5">
									{{ t.receipt }}
								</div>
							</td>
							<td class="px-3 py-2 text-right tabular-nums">
								{{ money(t.charge_amount) }} {{ t.charge_currency }}
							</td>
							<td class="px-3 py-2 text-right tabular-nums">
								{{ money(t.credit_amount) }} {{ t.credit_currency }}
							</td>
							<td class="px-3 py-2">
								<Badge :label="t.status" :theme="theme(t.status)" />
								<div
									v-if="t.error"
									class="mt-0.5 max-w-xs text-sm text-ink-red-4"
								>
									{{ t.error }}
								</div>
							</td>
						</tr>
					</tbody>
				</table>
			</div>

			<!-- Plans -->
			<div
				v-if="data && tab === 'plans'"
				class="grid gap-3 md:grid-cols-2 xl:grid-cols-3"
			>
				<div
					v-for="p in data.plans"
					:key="p.name"
					class="rounded-lg border border-outline-gray-2 px-4 py-3"
				>
					<div class="flex items-center gap-2">
						<span class="flex-1 font-medium text-ink-gray-9"
							>{{ p.plan_name || p.name }}</span
						>
						<Badge v-if="p.is_default" label="Default" theme="blue" />
					</div>
					<div class="mt-1 text-sm text-ink-gray-5">{{ p.service }}</div>
					<div class="mt-2 text-xl font-semibold text-ink-gray-9">
						{{ money(p.price_usd) }}
						<span class="text-sm font-normal text-ink-gray-5">USD / month</span>
					</div>
				</div>
			</div>
		</div>

		<Dialog
			v-if="bill"
			v-model="billOpen"
			:options="{ title: bill.name, size: 'lg' }"
		>
			<template #body-content>
				<div class="space-y-3 text-base">
					<div class="flex flex-wrap items-center gap-2 text-ink-gray-7">
						<span class="font-medium text-ink-gray-9"
							>{{ bill.team_title }}</span
						>
						<Badge :label="bill.status" :theme="theme(bill.status)" />
						<span
							>{{ day(bill.period_start) }}
							– {{ day(bill.period_end) }}</span
						>
						<span>· due {{ day(bill.due_date) }}</span>
					</div>
					<table class="w-full">
						<thead class="text-left text-sm text-ink-gray-5">
							<tr>
								<th class="py-1 font-medium">Item</th>
								<th class="py-1 text-right font-medium">Days</th>
								<th class="py-1 text-right font-medium">Rate</th>
								<th class="py-1 text-right font-medium">Amount</th>
							</tr>
						</thead>
						<tbody>
							<tr
								v-for="(i, n) in bill.items || []"
								:key="n"
								class="border-t border-outline-gray-1"
							>
								<td class="py-1.5 text-ink-gray-8">{{ i.description }}</td>
								<td class="py-1.5 text-right tabular-nums">{{ i.days }}</td>
								<td class="py-1.5 text-right tabular-nums">
									{{ money(i.rate) }}
								</td>
								<td class="py-1.5 text-right tabular-nums">
									{{ money(i.amount) }}
								</td>
							</tr>
							<tr class="border-t border-outline-gray-3 font-semibold">
								<td class="py-1.5" colspan="3">Total (USD)</td>
								<td class="py-1.5 text-right tabular-nums">
									{{ money(bill.total) }}
								</td>
							</tr>
						</tbody>
					</table>
					<div v-if="bill.receipt" class="text-ink-gray-6">
						Receipt {{ bill.receipt }}
					</div>
					<div v-if="bill.last_reminder" class="text-ink-gray-6">
						Last reminder {{ day(bill.last_reminder) }}
					</div>
					<div v-if="bill.notes" class="text-ink-gray-6">{{ bill.notes }}</div>
				</div>
			</template>
			<template #actions>
				<div class="flex justify-end gap-2">
					<Button label="Open in desk" @click="openDesk(bill.name)" />
					<Button
						v-if="['Unpaid', 'Overdue'].includes(bill.status)"
						variant="solid"
						label="Send reminder"
						@click="remind(bill)"
					/>
				</div>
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
	FormControl,
	TabButtons,
} from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'
import Header from '@/components/Header.vue'
import { confirmDialog } from '@/utils/components'
import { ago, call, day, errorText, money, theme } from './admin'
import StatTiles from './StatTiles.vue'

const data = ref(null)
const loading = ref(false)
const making = ref(false)
const error = ref('')
const tab = ref('bills')
const status = ref('')
const search = ref('')
const bill = ref(null)
const billOpen = ref(false)

function matches(row, ...fields) {
	const q = search.value.trim().toLowerCase()
	return (
		!q ||
		fields.some((f) =>
			String(row[f] || '')
				.toLowerCase()
				.includes(q),
		)
	)
}
const bills = computed(() =>
	data.value.bills.filter((b) => matches(b, 'name', 'team', 'team_title')),
)
const subs = computed(() =>
	data.value.subscriptions.filter((s) =>
		matches(s, 'team', 'team_title', 'label'),
	),
)
const topups = computed(() =>
	data.value.topups.filter((t) => matches(t, 'team', 'team_title', 'receipt')),
)

const kes = (usd) =>
	data.value.kes_per_usd
		? `about KES ${Math.round(usd * data.value.kes_per_usd).toLocaleString()}`
		: ''

const tiles = computed(() => {
	const s = data.value.summary
	return [
		{
			label: 'Unpaid (USD)',
			value: money(s.unpaid),
			hint: `${s.unpaid_count} bills · ${kes(s.unpaid)}`,
		},
		{ label: 'Overdue bills', value: s.overdue_count, tone: 'red' },
		{
			label: 'Paid this month (USD)',
			value: money(s.paid_this_month),
			tone: 'green',
			hint: kes(s.paid_this_month),
		},
		{
			label: 'Recurring (USD / month)',
			value: money(s.monthly_recurring),
			hint: `${s.topups_this_month} top-ups this month · ${s.failed_topups_week} failed this week`,
		},
	]
})

async function load() {
	loading.value = true
	try {
		data.value = await call('admin_billing', { status: status.value || null })
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	} finally {
		loading.value = false
	}
}

async function openBill(b) {
	try {
		bill.value = await call('admin_bill', { name: b.name })
		billOpen.value = true
	} catch (e) {
		toast.error(errorText(e))
	}
}

async function remind(b) {
	try {
		toast.success(await call('admin_bill_remind', { name: b.name }))
		billOpen.value = false
		load()
	} catch (e) {
		toast.error(errorText(e))
	}
}

function makeBills() {
	confirmDialog({
		title: "Make this month's bills now?",
		message:
			"Bills every active subscription that hasn't been billed for this month yet and emails the teams. Already billed months are skipped.",
		primaryAction: {
			label: 'Make bills',
			variant: 'solid',
			onClick: async ({ hide }) => {
				making.value = true
				try {
					const made = await call('admin_bills_make')
					toast.success(`${(made || []).length} bill(s) made`)
					hide()
					load()
				} catch (e) {
					toast.error(errorText(e))
				} finally {
					making.value = false
				}
			},
		},
	})
}

function openDesk(name) {
	window.open(`/app/nergaa-bill/${name}`, '_blank')
}

onMounted(load)
</script>
