<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'Security', route: '/nergaa-admin/security' },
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
			<template v-if="data">
				<StatTiles :tiles="tiles" />

				<section>
					<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">Checks</h2>
					<div class="divide-y rounded-lg border border-outline-gray-2">
						<div v-for="c in sorted" :key="c.key" class="flex gap-3 px-4 py-3">
							<Badge
								class="mt-0.5 shrink-0"
								:label="c.ok === null ? 'Unknown' : c.ok ? 'Good' : 'Fix'"
								:theme="c.ok === null ? 'gray' : c.ok ? 'green' : c.level === 'high' ? 'red' : 'orange'"
							/>
							<div class="min-w-0 text-base">
								<div class="font-medium text-ink-gray-9">{{ c.title }}</div>
								<div class="break-words text-ink-gray-6">{{ c.detail }}</div>
								<div v-if="c.fix" class="mt-1 text-ink-gray-8">{{ c.fix }}</div>
							</div>
						</div>
					</div>
				</section>

				<section>
					<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">
						People who can change everything
					</h2>
					<div class="overflow-x-auto rounded-lg border border-outline-gray-2">
						<table class="w-full text-base">
							<thead
								class="bg-surface-gray-1 text-left text-sm text-ink-gray-5"
							>
								<tr>
									<th class="px-3 py-2 font-medium">Account</th>
									<th class="px-3 py-2 font-medium">Two-factor</th>
									<th class="px-3 py-2 font-medium">Last sign-in</th>
									<th class="px-3 py-2 font-medium">Sessions</th>
									<th class="px-3 py-2 font-medium">API key</th>
									<th></th>
								</tr>
							</thead>
							<tbody>
								<tr
									v-for="u in data.managers"
									:key="u.name"
									class="border-t border-outline-gray-1"
								>
									<td class="px-3 py-2 font-medium text-ink-gray-9">
										{{ u.name }}
									</td>
									<td class="px-3 py-2">
										<Badge
											:label="u.two_factor ? 'On' : 'Off'"
											:theme="u.two_factor ? 'green' : 'red'"
										/>
									</td>
									<td class="px-3 py-2 text-ink-gray-7">
										{{ ago(u.last_login) }}
										<span class="text-ink-gray-5">{{ u.last_ip }}</span>
									</td>
									<td class="px-3 py-2 text-ink-gray-7">{{ u.sessions }}</td>
									<td class="px-3 py-2 text-ink-gray-7">
										{{ u.has_api_key ? "Yes" : "No" }}
									</td>
									<td class="whitespace-nowrap px-3 py-2 text-right">
										<Button
											class="mr-2"
											label="End sessions"
											@click="ask(u.name, 'end_sessions', 'End sessions')"
										/>
										<Button
											v-if="u.has_api_key"
											label="Revoke API key"
											@click="ask(u.name, 'revoke_api_key', 'Revoke API key')"
										/>
									</td>
								</tr>
							</tbody>
						</table>
					</div>
				</section>

				<div class="grid gap-5 lg:grid-cols-2">
					<section>
						<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">
							What administrators changed
						</h2>
						<p v-if="!data.log.length" class="text-base text-ink-gray-5">
							Nothing yet.
						</p>
						<div
							v-for="(l, i) in data.log"
							:key="i"
							class="border-b border-outline-gray-1 py-2 text-base"
						>
							<div class="flex gap-2">
								<span class="min-w-0 flex-1 truncate text-ink-gray-9"
									>{{ l.action }}
									· {{ l.document_type }}
									{{ l.document_name }}</span
								>
								<span class="shrink-0 text-sm text-ink-gray-5"
									>{{ ago(l.creation) }}</span
								>
							</div>
							<div class="break-words text-sm text-ink-gray-6">
								{{ l.user }} {{ l.ip_address }}
								<span v-if="l.details">· {{ l.details }}</span>
							</div>
						</div>
					</section>
					<section>
						<h2 class="mb-2 text-lg font-semibold text-ink-gray-9">
							Failed sign-ins, last 7 days
						</h2>
						<p
							v-if="!data.failed_logins.length"
							class="text-base text-ink-gray-5"
						>
							None.
						</p>
						<div
							v-for="(f, i) in data.failed_logins"
							:key="i"
							class="flex gap-3 border-b border-outline-gray-1 py-2 text-base"
						>
							<span class="min-w-0 flex-1 truncate text-ink-gray-9"
								>{{ f.user }}</span
							>
							<span class="text-ink-gray-6">{{ f.ip_address }}</span>
							<span class="text-sm text-ink-gray-5">{{ ago(f.creation) }}</span>
						</div>
					</section>
				</div>
			</template>
		</div>

		<Dialog
			v-model="open"
			:options="{ title: `${pending?.label} for ${pending?.user}?`, size: 'md' }"
		>
			<template #body-content>
				<div class="space-y-3">
					<FormControl
						v-model="typed"
						:label="`Type ${pending?.user} to confirm`"
					/>
					<ErrorMessage :message="actionError" />
				</div>
			</template>
			<template #actions>
				<Button
					class="w-full"
					variant="solid"
					theme="red"
					:label="pending?.label"
					:disabled="typed.trim() !== pending?.user"
					:loading="busy"
					@click="run"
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
	ErrorMessage,
	FormControl,
} from 'frappe-ui'
import { computed, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'
import Header from '@/components/Header.vue'
import { ago, call, errorText } from './admin'
import StatTiles from './StatTiles.vue'

const data = ref(null)
const loading = ref(false)
const error = ref('')
const open = ref(false)
const pending = ref(null)
const typed = ref('')
const actionError = ref('')
const busy = ref(false)

const rank = (c) => (c.ok === false ? 0 : c.ok === null ? 1 : 2)
const sorted = computed(() =>
	[...data.value.checks].sort((a, b) => rank(a) - rank(b)),
)
const tiles = computed(() => {
	const s = data.value.summary
	return [
		{ label: 'To fix', value: s.open, tone: s.open ? 'red' : 'green' },
		{ label: 'System Managers', value: s.managers },
		{ label: 'With an API key', value: s.api_keys },
		{ label: 'Failed sign-ins', value: s.failed_logins, hint: 'last 7 days' },
	]
})

async function load() {
	loading.value = true
	try {
		data.value = await call('admin_security')
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	} finally {
		loading.value = false
	}
}

function ask(user, action, label) {
	pending.value = { user, action, label }
	typed.value = ''
	actionError.value = ''
	open.value = true
}

async function run() {
	busy.value = true
	try {
		const { message } = await call('admin_security_user', {
			user: pending.value.user,
			action: pending.value.action,
			confirm: typed.value,
		})
		toast.success(message)
		open.value = false
		load()
	} catch (e) {
		actionError.value = errorText(e)
	} finally {
		busy.value = false
	}
}

onMounted(load)
</script>
