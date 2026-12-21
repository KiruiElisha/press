<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'Servers', route: '/servers' },
					{ label: 'NERGAA Servers', route: '/nergaa-servers' },
				]"
			/>
		</Header>

		<div class="p-5 pb-0 space-y-4">
			<!-- Orders that wait for their first bill to be paid -->
			<div
				v-for="o in page.orders"
				:key="o.name"
				class="flex flex-wrap items-center gap-3 rounded-md border border-outline-gray-2 bg-surface-gray-1 px-4 py-3"
			>
				<lucide-clock class="h-4 w-4 shrink-0 text-ink-blue-3" />
				<div class="min-w-0 flex-1">
					<div class="text-base font-medium text-ink-gray-9">
						New {{ o.role }} server, waiting for payment
					</div>
					<div class="mt-0.5 truncate text-sm text-ink-gray-5">
						{{ o.size_label }}
					</div>
				</div>
				<div class="text-right">
					<div class="text-base font-medium text-ink-gray-9">
						{{ money(o.total) }} USD
					</div>
					<div v-if="kesText(o.total)" class="text-sm text-ink-gray-5">
						{{ kesText(o.total) }}
					</div>
				</div>
				<Button variant="solid" label="Pay" @click="payBill = o" />
				<Button label="Cancel" @click="cancelOrder(o)" />
			</div>

			<div
				v-if="paidMessage"
				class="rounded-md border border-outline-gray-2 px-4 py-3 text-base text-ink-gray-8"
			>
				{{ paidMessage }}
			</div>

			<div
				v-for="p in page.pending"
				:key="p.name"
				class="flex flex-wrap items-center gap-3 rounded-md border border-outline-gray-2 px-4 py-3"
			>
				<lucide-plug class="h-4 w-4 shrink-0 text-ink-gray-5" />
				<div class="min-w-0 flex-1 text-base text-ink-gray-8">
					A connect command for a {{ p.role }} server is waiting until {{ p.expires }}.
				</div>
				<Button label="Cancel" @click="cancelConnect(p)" />
			</div>
			<div
				v-for="f in page.failed"
				:key="f.name"
				class="rounded-md border border-outline-red-2 bg-surface-red-1 px-4 py-3 text-base text-ink-red-4"
			>
				{{ f.public_ip || "A server" }} couldn't connect: {{ f.error }}
			</div>

			<TabButtons
				:buttons="[
					{ label: `Servers (${page.servers.length})`, value: 'servers' },
					{
						label: `Cloud accounts (${page.accounts.length})`,
						value: 'accounts',
					},
				]"
				v-model="tab"
			/>

			<ObjectList v-if="tab === 'servers'" :options="serverList" />
			<ObjectList v-else :options="accountList" />
		</div>

		<PayBillDialog
			v-if="payBill"
			:order="payBill"
			@close="payBill = null"
			@paid="onPaid"
		/>
		<AddCloudAccountDialog
			v-if="addingAccount"
			@close="addingAccount = false"
			@added="loadPage"
		/>
	</div>
</template>

<script setup>
import { Breadcrumbs, Badge, Button, TabButtons } from "frappe-ui";
import { computed, h, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { toast } from "vue-sonner";
import Header from "@/components/Header.vue";
import ObjectList from "@/components/ObjectList.vue";
import { confirmDialog, icon } from "@/utils/components";
import AddCloudAccountDialog from "./AddCloudAccountDialog.vue";
import PayBillDialog from "./PayBillDialog.vue";
import {
	call,
	errorText,
	forgetCache,
	kesText,
	loadPage,
	money,
	page,
	statusOf,
	statusTheme,
} from "./api";

const route = useRoute();
const router = useRouter();
const tab = ref(route.query.tab === "accounts" ? "accounts" : "servers");
const payBill = ref(null);
const addingAccount = ref(false);
const paidMessage = ref("");

watch(tab, (t) =>
	router.replace({
		query: { ...route.query, tab: t === "accounts" ? t : undefined },
	}),
);

// Poll only while something is moving, and stop when the page is left.
let timer = null;
const busy = computed(
	() =>
		page.orders.length > 0 ||
		page.servers.some((s) =>
			["Working", "Waiting", "Removing"].includes(s.status),
		),
);
function schedule() {
	clearTimeout(timer);
	timer = setTimeout(
		() => loadPage().finally(schedule),
		busy.value ? 8000 : 60000,
	);
}
onMounted(() => {
	loadPage().finally(schedule);
	if (route.query.paid) watchPayment(route.query.paid);
});
onBeforeUnmount(() => clearTimeout(timer));

function watchPayment(topup) {
	paidMessage.value = "Checking your payment…";
	let tries = 0;
	const tick = () =>
		call("status", { name: topup })
			.then((s) => {
				if (s.status === "Completed") {
					paidMessage.value = "";
					toast.success("Paid, thank you. Your server is being made.");
					loadPage();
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
			.catch((e) => (paidMessage.value = errorText(e)));
	tick();
}

function onPaid() {
	payBill.value = null;
	toast.success("Paid, thank you. Your server is being made.");
	loadPage();
}

function cancelConnect(p) {
	call("own_server_cancel", { name: p.name }).then(() => {
		toast.success("Connect command cancelled.");
		loadPage();
	});
}

function cancelOrder(o) {
	confirmDialog({
		title: "Cancel this order?",
		message: `The ${o.role} server (${o.size_label}) isn't made, and its bill is cancelled too.`,
		primaryAction: {
			label: "Cancel order",
			theme: "red",
			onClick: ({ hide }) =>
				call("servers_order_cancel", { order: o.name }).then(() => {
					hide();
					loadPage();
				}),
		},
	});
}

function removeServer(s) {
	const keep =
		s.where === "NERGAA server"
			? "The server is deleted and its bills stop."
			: "The machine stays where it is; delete it there if you no longer need it.";
	confirmDialog({
		title: `Remove ${s.name}?`,
		message: `Archive its benches first. ${keep}`,
		fields: [
			{
				label: `Type ${s.name} to confirm`,
				fieldname: "confirm",
				autocomplete: "off",
			},
		],
		primaryAction: {
			label: "Remove server",
			theme: "red",
			onClick: ({ hide, values }) =>
				call("own_server_remove", {
					name: s.name,
					confirm: values.confirm,
				}).then(() => {
					hide();
					toast.success(`${s.name} is being removed.`);
					loadPage();
				}),
		},
	});
}

function removeAccount(a) {
	confirmDialog({
		title: `Remove ${a.label}?`,
		message:
			"Servers in it have to be removed first. Nothing in the account itself changes.",
		primaryAction: {
			label: "Remove account",
			theme: "red",
			onClick: ({ hide }) =>
				call("cloud_account_remove", { account: a.id }).then(() => {
					hide();
					forgetCache();
					loadPage();
				}),
		},
	});
}

const newServer = () => ({
	label: "New Server",
	variant: "solid",
	slots: { prefix: icon("plus") },
	onClick: () => router.push({ name: "New Server" }),
});

const serverList = computed(() => ({
	data: () => page.servers.map((s) => ({ ...s, status_label: statusOf(s) })),
	primaryAction: newServer,
	actions: () => [
		{
			label: "Refresh",
			slots: { prefix: icon("refresh-ccw") },
			loading: page.loading,
			onClick: () => loadPage(),
		},
	],
	onRowClick: (row) => router.push(`/nergaa-servers/${row.name}`),
	columns: [
		{
			label: "Server",
			fieldname: "name",
			width: 1.4,
			type: "Component",
			component: ({ row }) =>
				h("div", { class: "min-w-0" }, [
					h(
						"div",
						{ class: "truncate text-base font-medium text-ink-gray-9" },
						row.name,
					),
					h(
						"div",
						{ class: "truncate text-sm text-ink-gray-5" },
						[row.public_ip, row.os_info].filter(Boolean).join(" · ") || " ",
					),
				]),
		},
		{
			label: "Status",
			fieldname: "status_label",
			width: 1,
			type: "Component",
			component: ({ row }) => statusCell(row),
		},
		{
			label: "Hosting",
			fieldname: "where",
			width: 1.3,
			type: "Component",
			component: ({ row }) =>
				h("div", { class: "min-w-0" }, [
					h(
						"div",
						{ class: "truncate text-base text-ink-gray-8" },
						row.account || row.where,
					),
					h(
						"div",
						{ class: "truncate text-sm text-ink-gray-5" },
						[
							row.account ? row.where : null,
							row.region,
							row.role && `${row.role} server`,
						]
							.filter(Boolean)
							.join(" · "),
					),
				]),
		},
		{
			label: "Monthly",
			fieldname: "monthly_usd",
			width: 0.5,
			align: "right",
			format: (v) => (v ? `$${money(v)}` : "—"),
		},
		{
			label: "",
			fieldname: "actions",
			type: "Component",
			width: 0.9,
			align: "right",
			component: ({ row }) =>
				h("div", { class: "flex justify-end gap-2" }, [
					row.apps_url
						? h(Button, {
								label: "Set up apps",
								onClick: (e) => {
									e.stopPropagation();
									location.href = row.apps_url;
								},
							})
						: null,
					["Active", "Failed"].includes(row.status)
						? h(Button, {
								icon: "trash-2",
								"aria-label": "Remove",
								onClick: (e) => {
									e.stopPropagation();
									removeServer(row);
								},
							})
						: null,
				]),
		},
	],
	emptyState: () =>
		page.loaded
			? h("div", { class: "py-16 text-center" }, [
					h(
						"div",
						{ class: "text-base font-medium text-ink-gray-8" },
						"No servers yet",
					),
					h(
						"div",
						{ class: "mx-auto mt-1 max-w-md text-base text-ink-gray-5" },
						"Rent a NERGAA server, make one in your own cloud account, or connect a server you already have.",
					),
					h(Button, { class: "mt-4", ...newServer() }),
				])
			: h(
					"div",
					{ class: "py-8 text-center text-base text-ink-gray-5" },
					page.error || "Loading…",
				),
}));

function statusCell(row) {
	const status = row.status_label;
	const working = ["Working", "Waiting"].includes(row.status);
	const pct = row.progress?.total
		? Math.round((100 * row.progress.done) / row.progress.total)
		: 0;
	return h("div", { class: "min-w-0 w-full" }, [
		h(Badge, { label: status, theme: statusTheme(status) }),
		working
			? h("div", { class: "mt-1.5 flex items-center gap-2" }, [
					h(
						"div",
						{ class: "h-1 w-20 overflow-hidden rounded bg-surface-gray-3" },
						[
							h("div", {
								class: "h-full rounded bg-surface-gray-7 transition-all",
								style: { width: `${pct}%` },
							}),
						],
					),
					h(
						"span",
						{ class: "truncate text-sm text-ink-gray-5" },
						row.stage || `${pct}%`,
					),
				])
			: null,
		row.suspended
			? h("div", { class: "mt-1 text-sm text-ink-gray-5" }, "A bill is unpaid.")
			: null,
		row.error
			? h(
					"div",
					{ class: "mt-1 truncate text-sm text-ink-red-4", title: row.error },
					row.error,
				)
			: null,
	]);
}

const accountList = computed(() => ({
	data: () => page.accounts.map((a) => ({ ...a, name: a.id })),
	primaryAction: () => ({
		label: "Add cloud account",
		variant: "solid",
		slots: { prefix: icon("plus") },
		onClick: () => (addingAccount.value = true),
	}),
	columns: [
		{ label: "Name", fieldname: "label", width: 1.5 },
		{ label: "Provider", fieldname: "provider", width: 1 },
		{
			label: "Status",
			fieldname: "status",
			type: "Badge",
			width: 1,
			theme: (v) => statusTheme(v),
		},
		{
			label: "",
			fieldname: "actions",
			type: "Component",
			align: "right",
			width: 0.5,
			component: ({ row }) =>
				h(Button, {
					icon: "trash-2",
					"aria-label": "Remove",
					onClick: () => removeAccount(row),
				}),
		},
	],
	emptyState: () =>
		h("div", { class: "py-16 text-center" }, [
			h(
				"div",
				{ class: "text-base font-medium text-ink-gray-8" },
				"No cloud accounts yet",
			),
			h(
				"div",
				{ class: "mx-auto mt-1 max-w-md text-base text-ink-gray-5" },
				"Add your Hetzner, Servercore, DigitalOcean, Vultr or Linode account to make servers in it from here. Your provider bills you for the servers.",
			),
			h(Button, {
				class: "mt-4",
				variant: "solid",
				label: "Add cloud account",
				onClick: () => (addingAccount.value = true),
			}),
		]),
}));
</script>
