<template>
	<div class="sticky top-0 z-10 shrink-0">
		<Header>
			<Breadcrumbs
				:items="[
					{ label: 'Servers', route: '/servers' },
					{ label: 'NERGAA Servers', route: '/nergaa-servers' },
					{ label: 'New Server', route: '/servers/new' },
				]"
			/>
		</Header>
	</div>

	<div class="flex w-full justify-center px-4 sm:px-5">
		<div
			class="flex w-full max-w-8xl flex-col gap-8 pb-[30vh] pt-4 sm:pt-8 lg:flex-row lg:justify-center lg:gap-[60px]"
		>
			<div class="w-full space-y-8 lg:min-w-[42rem] lg:max-w-[42rem]">
				<!-- How -->
				<section>
					<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
						Choose how
					</h2>
					<div class="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-3">
						<button
							v-for="k in kinds"
							:key="k.value"
							@click="setKind(k.value)"
							:class="[card(kind === k.value), 'flex flex-col p-3']"
						>
							<div class="flex w-full items-center gap-2">
								<component :is="k.icon" class="h-4 w-4 text-ink-gray-6" />
								<span class="text-base font-medium text-ink-gray-9"
									>{{ k.title }}</span
								>
							</div>
							<span class="mt-1 text-sm leading-snug text-ink-gray-5">
								{{ k.description }}
							</span>
						</button>
					</div>
				</section>

				<!-- Connect any server -->
				<template v-if="kind === 'connect'">
					<section>
						<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
							Role
						</h2>
						<div class="mt-2 grid grid-cols-2 gap-3">
							<button
								v-for="r in roles"
								:key="r.value"
								@click="role = r.value"
								:class="[card(role === r.value), 'p-3']"
							>
								<div class="text-base font-medium text-ink-gray-9">
									{{ r.title }}
								</div>
								<div class="mt-0.5 text-sm text-ink-gray-5">
									{{ r.description }}
								</div>
							</button>
						</div>
					</section>
					<section>
						<div class="flex items-center justify-between">
							<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
								How to connect
							</h2>
							<TabButtons
								:buttons="[
									{ label: 'Sign in', value: 'signin' },
									{ label: 'Run a command', value: 'command' },
								]"
								v-model="connectHow"
							/>
						</div>

						<div v-if="connectHow === 'signin'" class="mt-3 space-y-4">
							<div class="grid grid-cols-1 gap-4 sm:grid-cols-[1fr_7rem]">
								<FormControl
									label="Server address"
									placeholder="203.0.113.20"
									v-model="login.public_ip"
									autocomplete="off"
								/>
								<FormControl
									label="SSH port"
									type="number"
									v-model="login.ssh_port"
								/>
							</div>
							<div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
								<FormControl
									label="User"
									placeholder="root"
									v-model="login.ssh_user"
									autocomplete="off"
								/>
								<FormControl
									label="Password"
									type="password"
									v-model="login.password"
									autocomplete="new-password"
								/>
							</div>
							<p class="text-sm text-ink-gray-5">
								NERGAA Cloud signs in once to install its keys, then deletes the
								password. A user other than root needs sudo. Then it checks the
								server, hardens it and installs what Press needs, and you can
								watch each step. The server needs Ubuntu 22.04 with at least 2
								vCPUs and 4 GB of memory.
							</p>
						</div>

						<div v-else class="mt-3 space-y-2">
							<template v-if="command">
								<div
									class="flex items-start gap-2 rounded-md border border-outline-gray-2 bg-surface-gray-1 p-3"
								>
									<code
										class="flex-1 break-all font-mono text-sm text-ink-gray-8"
										>{{ command.command }}</code
									>
									<Button
										:icon="copied ? 'check' : 'copy'"
										aria-label="Copy"
										@click="copy"
									/>
								</div>
								<p class="text-sm text-ink-gray-5">
									Run it on the server as root. It works for
									{{ command.hours }}
									hours. The server shows on NERGAA Servers with its progress
									once it connects.
								</p>
							</template>
							<p v-else class="text-sm text-ink-gray-5">
								For a server you'd rather not share a password for: run one
								command on it, and it connects itself.
							</p>
						</div>
					</section>
				</template>

				<div v-else-if="!page.options" class="text-base text-ink-gray-5">
					{{ page.error || "Loading…" }}
				</div>

				<!-- Order a server -->
				<template v-else>
					<section>
						<div class="flex items-center justify-between">
							<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
								{{ kind === "nergaa" ? "Provider" : "Cloud account" }}
							</h2>
							<Button
								v-if="kind === 'own'"
								variant="ghost"
								size="sm"
								label="Add cloud account"
								@click="addingAccount = true"
							>
								<template #prefix><lucide-plus class="h-4 w-4" /></template>
							</Button>
						</div>
						<div
							v-if="accounts.length"
							class="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-2"
						>
							<button
								v-for="a in accounts"
								:key="a.id"
								@click="setAccount(a.id)"
								:class="[
									card(account === a.id),
									'flex items-center justify-between p-3',
								]"
							>
								<span class="truncate text-base font-medium text-ink-gray-9"
									>{{ a.label }}</span
								>
								<span class="ml-2 shrink-0 text-sm text-ink-gray-5"
									>{{ a.provider }}</span
								>
							</button>
						</div>
						<div
							v-else
							class="mt-2 rounded-md border border-dashed border-outline-gray-3 p-4 text-base text-ink-gray-6"
						>
							<template v-if="kind === 'nergaa'">
								NERGAA servers aren't on offer yet. Use your own cloud account,
								or connect a server you already have.
							</template>
							<template v-else>
								Add your Hetzner, Servercore, DigitalOcean, Vultr or Linode
								account first.
								<Button
									class="ml-1"
									size="sm"
									label="Add cloud account"
									@click="addingAccount = true"
								/>
							</template>
						</div>
					</section>

					<template v-if="account">
						<section>
							<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
								Role
							</h2>
							<div class="mt-2 grid grid-cols-2 gap-3">
								<button
									v-for="r in roles"
									:key="r.value"
									@click="setRole(r.value)"
									:class="[card(role === r.value), 'p-3']"
								>
									<div class="text-base font-medium text-ink-gray-9">
										{{ r.title }}
									</div>
									<div class="mt-0.5 text-sm text-ink-gray-5">
										{{ r.description }}
									</div>
								</button>
							</div>
						</section>

						<section>
							<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
								Region
							</h2>
							<div
								v-if="regionsLoading"
								class="mt-2 grid grid-cols-2 gap-3 sm:grid-cols-3"
							>
								<div
									v-for="i in 3"
									:key="i"
									class="h-10 animate-pulse rounded-md bg-surface-gray-2"
								/>
							</div>
							<div v-else class="mt-2 grid grid-cols-1 gap-3 sm:grid-cols-3">
								<button
									v-for="r in regions"
									:key="r.id"
									@click="setRegion(r.id)"
									:class="[
										card(region === r.id),
										'flex items-center gap-2 p-2.5',
									]"
								>
									<lucide-map-pin class="h-4 w-4 shrink-0 text-ink-gray-5" />
									<span class="truncate text-base text-ink-gray-9"
										>{{ r.label }}</span
									>
								</button>
							</div>
						</section>

						<section v-if="region">
							<div class="flex items-baseline justify-between">
								<h2 class="text-base font-semibold leading-6 text-ink-gray-9">
									Size
								</h2>
								<span v-if="minimum" class="text-sm text-ink-gray-5">
									{{ role === "database" ? "A database" : "An app" }}
									server needs at least {{ minimum.vcpu }} vCPUs and
									{{ minimum.ram_gb }}
									GB of memory
								</span>
							</div>
							<div v-if="sizesLoading" class="mt-2 space-y-2">
								<div
									v-for="i in 4"
									:key="i"
									class="h-12 animate-pulse rounded-md bg-surface-gray-2"
								/>
							</div>
							<div
								v-else-if="!sizes.length"
								class="mt-2 rounded-md border border-dashed border-outline-gray-3 p-4 text-base text-ink-gray-6"
							>
								No sizes with a price in this region yet. Try another region.
							</div>
							<div v-else class="mt-2 space-y-2">
								<button
									v-for="s in visibleSizes"
									:key="s.id"
									@click="size = s.id"
									:class="[
										card(size === s.id),
										'flex items-center justify-between p-3',
										s.enough ? '' : 'opacity-60',
									]"
								>
									<div class="flex min-w-0 items-center gap-2">
										<span
											class="truncate text-base font-medium text-ink-gray-9"
										>
											{{ s.vcpu }}
											vCPU · {{ s.ram_gb }} GB · {{ s.disk_gb }} GB disk
										</span>
										<Badge
											v-if="s.id === suggested"
											label="Recommended"
											theme="green"
										/>
										<Badge
											v-else-if="!s.enough"
											label="Too small"
											theme="orange"
										/>
									</div>
									<div class="ml-3 shrink-0 text-right">
										<span class="text-base font-medium text-ink-gray-9"
											>{{ kind === "own" && s.provider_usd ? "about " : "" }}${{ money(
													s.price_usd +
														(kind === "own" ? s.provider_usd || 0 : 0),
												) }}</span
										>
										<span class="text-sm text-ink-gray-5">/mo</span>
										<div
											v-if="kind === 'own' && !s.provider_usd"
											class="text-sm text-ink-gray-5"
										>
											management only
										</div>
									</div>
								</button>
								<Button
									v-if="hiddenSizes"
									variant="ghost"
									:label="`Show ${hiddenSizes} smaller sizes`"
									@click="showSmall = true"
								/>
							</div>
						</section>
					</template>
				</template>
				<ErrorMessage :message="error" />
			</div>

			<!-- Summary -->
			<div
				v-if="kind === 'connect' || picked"
				class="h-fit w-full space-y-4 rounded border border-outline-gray-3 bg-surface-white p-6 text-ink-gray-9 lg:sticky lg:top-[4.5rem] lg:w-[25rem]"
			>
				<h2 class="text-md font-semibold">Summary</h2>
				<template v-if="kind === 'connect'">
					<Row label="Server" value="One you already have" />
					<Row label="Role" :value="roleTitle" />
					<Row
						label="NERGAA Cloud bills"
						value="Its management fee, each month"
					/>
					<Row
						label="Connects"
						:value="
							connectHow === 'signin'
								? 'By signing in once'
								: 'With a command you run'
						"
					/>
					<Button
						v-if="connectHow === 'signin'"
						class="w-full"
						variant="solid"
						label="Connect and set up"
						:loading="working"
						:disabled="!login.public_ip || !login.password"
						@click="signIn"
					/>
					<Button
						v-else
						class="w-full"
						variant="solid"
						:label="command ? 'Make a new command' : 'Get the command'"
						:loading="working"
						@click="connect"
					/>
				</template>
				<template v-else>
					<Row
						:label="kind === 'nergaa' ? 'Provider' : 'Cloud account'"
						:value="accountLabel"
					/>
					<Row label="Role" :value="roleTitle" />
					<Row label="Region" :value="regionLabel" />
					<Row
						label="Size"
						:value="`${picked.vcpu} vCPU · ${picked.ram_gb} GB memory · ${picked.disk_gb} GB disk`"
					/>
					<div class="space-y-1 border-t border-outline-gray-2 pt-4">
						<div class="flex justify-between text-base text-ink-gray-7">
							<span
								>{{ kind === "own" ? `Server, billed by ${providerName}` : "Server" }}</span
							>
							<span v-if="kind !== 'own'"
								>${{ money(picked.hosting_usd) }}</span
							>
							<span v-else-if="picked.provider_usd"
								>about ${{ money(picked.provider_usd) }}</span
							>
							<span v-else>see {{ providerName }}</span>
						</div>
						<div
							v-if="kind === 'own' && picked.provider_price"
							class="text-right text-sm text-ink-gray-5"
						>
							{{ providerPriceText }}
							a month at {{ providerName }}'s rates
						</div>
						<div class="flex justify-between text-base text-ink-gray-7">
							<span
								>{{ kind === "own"
									? "Management, billed by NERGAA Cloud"
									: "Management" }}</span
							><span>${{ money(picked.management_usd) }}</span>
						</div>
						<div
							class="flex justify-between pt-1 text-base font-semibold text-ink-gray-9"
						>
							<span>Total per month</span
							><span
								>{{ kind === "own" ? "about " : "" }}${{ money(totalUsd) }}</span
							>
						</div>
						<div
							v-if="kesText(totalUsd)"
							class="text-right text-sm text-ink-gray-5"
						>
							{{ kesText(totalUsd) }}
						</div>
						<div v-if="kesText(totalUsd)" class="flex justify-end">
							<RateCredit />
						</div>
					</div>
					<p class="text-sm leading-snug text-ink-gray-5">
						<template v-if="kind === 'own'">
							{{ providerName }}
							bills you for the server directly, and NERGAA Cloud bills ${{ money(picked.management_usd) }}
							for managing it.
						</template>
						<template v-else>
							One bill from NERGAA Cloud covers the server and its management.
						</template>
						{{ billingNote }}
					</p>
					<Button
						class="w-full"
						variant="solid"
						:label="
							page.options.billing_enabled ? 'Order and pay' : 'Create server'
						"
						:loading="working"
						@click="order"
					/>
				</template>
			</div>
		</div>
	</div>

	<PayBillDialog v-if="payBill" :order="payBill" @close="done" @paid="done" />
	<AddCloudAccountDialog
		v-if="addingAccount"
		@close="addingAccount = false"
		@added="onAccountAdded"
	/>
</template>

<script setup>
import {
	Badge,
	Breadcrumbs,
	Button,
	ErrorMessage,
	FormControl,
	TabButtons,
} from 'frappe-ui'
import { computed, h, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import Header from '@/components/Header.vue'
import LucideCloud from '~icons/lucide/cloud'
import LucidePlug from '~icons/lucide/plug'
import LucideServer from '~icons/lucide/server'
import AddCloudAccountDialog from './AddCloudAccountDialog.vue'
import { cached, call, errorText, kesText, loadPage, money, page } from './api'
import PayBillDialog from './PayBillDialog.vue'
import RateCredit from './RateCredit.vue'

const Row = (props) =>
	h('div', { class: 'flex flex-col space-y-1' }, [
		h('div', { class: 'text-base text-ink-gray-7' }, props.label),
		h('div', { class: 'text-base font-medium' }, props.value || '—'),
	])
Row.props = ['label', 'value']

const router = useRouter()
const card = (on) => [
	on
		? 'border-outline-gray-5 ring-1 ring-outline-gray-5 bg-surface-white'
		: 'border-outline-gray-3 bg-surface-white hover:bg-surface-gray-1',
	'w-full rounded-md border text-left transition-colors',
]

const kinds = [
	{
		value: 'nergaa',
		title: 'NERGAA server',
		description: 'We rent it for you. One bill, no provider account needed.',
		icon: LucideServer,
	},
	{
		value: 'own',
		title: 'Your cloud account',
		description: 'Made in your Hetzner, Servercore or other account.',
		icon: LucideCloud,
	},
	{
		value: 'connect',
		title: 'Any other server',
		description:
			'A machine you already have: sign in to it, or run one command.',
		icon: LucidePlug,
	},
]
const roles = [
	{
		value: 'app',
		title: 'Application',
		description: 'Runs your benches and sites',
	},
	{
		value: 'database',
		title: 'Database',
		description: 'Runs MariaDB for an app server',
	},
]

// a link can open the page on one way of adding a server
const asked = kinds.find((k) => k.value === useRoute().query.how)?.value
const kind = ref(asked || 'nergaa')
const account = ref(null)
const role = ref('app')
const regions = ref([])
const regionsLoading = ref(false)
const region = ref(null)
const sizes = ref([])
const sizesLoading = ref(false)
const size = ref(null)
const suggested = ref(null)
const minimum = ref(null)
const firstMonthNote = ref('')
const showSmall = ref(false)
const working = ref(false)
const error = ref('')
const payBill = ref(null)
const addingAccount = ref(false)
const command = ref(null)
const copied = ref(false)
const connectHow = ref('signin')
const login = ref({
	public_ip: '',
	ssh_port: 22,
	ssh_user: 'root',
	password: '',
})

const accounts = computed(() => {
	const o = page.options
	if (!o) return []
	return kind.value === 'nergaa' ? o.nergaa : o.own.filter((a) => a.enabled)
})
const picked = computed(() => sizes.value.find((s) => s.id === size.value))
const visibleSizes = computed(() =>
	showSmall.value ? sizes.value : sizes.value.filter((s) => s.enough),
)
const hiddenSizes = computed(
	() => sizes.value.length - visibleSizes.value.length,
)
const roleTitle = computed(
	() => roles.find((r) => r.value === role.value)?.title,
)
const accountLabel = computed(
	() => accounts.value.find((a) => a.id === account.value)?.label,
)
const providerName = computed(
	() =>
		accounts.value.find((a) => a.id === account.value)?.provider ||
		'your provider',
)
// on your own cloud account the provider bills the server; NERGAA Cloud bills the management
const totalUsd = computed(() =>
	picked.value
		? picked.value.price_usd +
			(kind.value === 'own' ? picked.value.provider_usd || 0 : 0)
		: 0,
)
const providerPriceText = computed(() => {
	const p = picked.value
	if (!p?.provider_price) return ''
	const n = Number(p.provider_price).toLocaleString(undefined, {
		maximumFractionDigits: 2,
	})
	return `${p.provider_currency} ${n}`
})
const regionLabel = computed(
	() => regions.value.find((r) => r.id === region.value)?.label,
)
const billingNote = computed(() => {
	const o = page.options
	if (!o?.billing_enabled) return ''
	return o.billing_mode === 'In advance'
		? `Billed at the start of each month. ${firstMonthNote.value}`
		: 'Billed each month for the days used.'
})

onMounted(() => {
	const ready = page.options ? Promise.resolve() : loadPage()
	ready.then(() => {
		if (!page.options) return
		if (!asked && !page.options.nergaa.length)
			kind.value = page.options.own.some((a) => a.enabled) ? 'own' : 'connect'
		pickFirstAccount()
	})
})

function setKind(k) {
	if (kind.value === k) return
	kind.value = k
	error.value = ''
	resetFrom('account')
	if (k !== 'connect') pickFirstAccount()
}
function pickFirstAccount() {
	if (accounts.value.length) setAccount(accounts.value[0].id)
}
function resetFrom(step) {
	if (step === 'account') account.value = null
	if (['account'].includes(step)) {
		regions.value = []
		region.value = null
	}
	sizes.value = []
	size.value = null
	showSmall.value = false
}
function setAccount(id) {
	if (account.value === id) return
	resetFrom('account')
	account.value = id
	regionsLoading.value = true
	cached(`regions:${id}`, () => call('servers_regions', { account: id }))
		.then((list) => {
			if (account.value !== id) return
			regions.value = list
			const want = accounts.value.find((a) => a.id === id)?.region
			const first =
				list.find((r) => r.id === want) || (list.length === 1 ? list[0] : null)
			if (first) setRegion(first.id)
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (regionsLoading.value = false))
}
function setRole(r) {
	role.value = r
	if (region.value) loadSizes()
}
function setRegion(id) {
	region.value = id
	loadSizes()
}
function loadSizes() {
	const key = `sizes:${account.value}:${region.value}:${role.value}`
	const want = key
	sizesLoading.value = true
	size.value = null
	showSmall.value = false
	cached(key, () =>
		call('servers_sizes', {
			account: account.value,
			region: region.value,
			role: role.value,
		}),
	)
		.then((d) => {
			if (want !== `sizes:${account.value}:${region.value}:${role.value}`)
				return
			sizes.value = d.sizes
			suggested.value = d.suggested
			minimum.value = d.minimum
			firstMonthNote.value = d.first_month_note || ''
			size.value = d.suggested || null
			if (!d.sizes.some((s) => s.enough)) showSmall.value = true
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (sizesLoading.value = false))
}

function order() {
	if (!picked.value) return
	working.value = true
	error.value = ''
	call('servers_order', {
		account: account.value,
		region: region.value,
		size: picked.value.id,
		role: role.value,
	})
		.then((r) => {
			loadPage()
			if (r.started) {
				toast.success('Your server is being made.')
				router.push({ name: 'NERGAA Servers' })
				return
			}
			payBill.value = {
				bill: r.bill,
				total: r.total,
				role: role.value,
				size_label: `${picked.value.vcpu} vCPU, ${picked.value.ram_gb} GB`,
			}
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (working.value = false))
}

function done() {
	payBill.value = null
	loadPage()
	router.push({ name: 'NERGAA Servers' })
}

function connect() {
	working.value = true
	error.value = ''
	call('own_server_connect', { role: role.value })
		.then((r) => {
			command.value = r
			copied.value = false
			loadPage()
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (working.value = false))
}
function signIn() {
	working.value = true
	error.value = ''
	call('own_server_add', { ...login.value, role: role.value })
		.then((r) => {
			login.value.password = ''
			loadPage()
			router.push({ name: 'NERGAA Server', params: { name: r.server } })
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (working.value = false))
}
function copy() {
	navigator.clipboard
		.writeText(command.value.command)
		.then(() => (copied.value = true))
}

function onAccountAdded(r) {
	loadPage().then(() => {
		kind.value = 'own'
		setAccount(r.id)
	})
}
</script>
