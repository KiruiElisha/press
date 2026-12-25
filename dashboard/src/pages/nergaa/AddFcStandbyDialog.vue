<template>
	<Dialog
		:options="{ title: 'Keep a site on Frappe Cloud and here', size: 'lg' }"
		v-model="open"
	>
		<template #body-content>
			<div class="space-y-4">
				<p class="text-base text-ink-gray-7">
					One site is the main one; the other is a copy made from a fresh backup
					every few hours. People use one address. If the main site stops
					answering, the address moves to the copy and you get an email. Both
					sites need the same apps. The copy's own data is replaced each time.
				</p>
				<div>
					<div class="mb-1.5 text-xs text-ink-gray-5">Main site on</div>
					<div class="grid grid-cols-2 gap-2">
						<button
							v-for="p in ['Frappe Cloud', 'Nergaa Cloud']"
							:key="p"
							@click="form.primary = p"
							:class="[
								form.primary === p
									? 'border-outline-gray-5 ring-1 ring-outline-gray-5'
									: 'border-outline-gray-2 hover:bg-surface-gray-1',
								'rounded-md border bg-surface-white px-3 py-2 text-left text-base font-medium text-ink-gray-9',
							]"
						>
							{{ p }}
							<div class="text-sm font-normal text-ink-gray-5">
								copy on
								{{ p === "Frappe Cloud" ? "Nergaa Cloud" : "Frappe Cloud" }}
							</div>
						</button>
					</div>
				</div>
				<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
					<FormControl
						label="Address people use"
						v-model="form.subdomain"
						placeholder="acme"
						:description="`${form.subdomain || 'acme'}.${root}`"
					/>
					<FormControl
						label="Your site on Nergaa Cloud"
						type="select"
						:options="sites"
						v-model="form.nergaa_site"
					/>
					<FormControl
						label="Site on Frappe Cloud"
						v-model="form.frappe_cloud_site"
						placeholder="acme.frappe.cloud"
					/>
					<FormControl
						label="Team on Frappe Cloud (optional)"
						v-model="form.frappe_cloud_team"
					/>
					<FormControl
						label="Frappe Cloud API key"
						v-model="form.api_key"
						autocomplete="off"
					/>
					<FormControl
						label="API secret"
						type="password"
						v-model="form.api_secret"
						autocomplete="new-password"
					/>
					<FormControl
						label="Login on the Frappe Cloud site"
						v-model="form.fc_login"
						autocomplete="off"
					/>
					<FormControl
						label="Its password"
						type="password"
						v-model="form.fc_password"
						autocomplete="new-password"
					/>
					<FormControl
						label="Copy every"
						type="select"
						:options="intervals"
						v-model="form.interval_hours"
					/>
				</div>
				<p class="text-sm text-ink-gray-5">
					The API key comes from Frappe Cloud → Settings → Developer. The login
					is a System Manager of the site itself (Administrator works), so its
					backups can be downloaded. Both are checked, kept encrypted and never
					shown again.
				</p>
				<ErrorMessage :message="error" />
			</div>
		</template>
		<template #actions>
			<Button
				class="w-full"
				variant="solid"
				:label="saving ? 'Checking…' : 'Check and start'"
				:loading="saving"
				:disabled="!ready"
				@click="save"
			/>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog, ErrorMessage, FormControl } from 'frappe-ui'
import { computed, reactive, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import { call, errorText } from './api'

const props = defineProps({
	sites: { type: Array, default: () => [] },
	root: { type: String, default: '' },
})
const emit = defineEmits(['close', 'added'])
const open = ref(true)
const intervals = [
	{ label: 'hour', value: 1 },
	{ label: '3 hours', value: 3 },
	{ label: '6 hours', value: 6 },
	{ label: '12 hours', value: 12 },
	{ label: 'day', value: 24 },
]
const form = reactive({
	primary: 'Frappe Cloud',
	subdomain: '',
	nergaa_site: props.sites[0] || '',
	frappe_cloud_site: '',
	frappe_cloud_team: '',
	api_key: '',
	api_secret: '',
	fc_login: 'Administrator',
	fc_password: '',
	interval_hours: 6,
})
const saving = ref(false)
const error = ref('')

const ready = computed(
	() =>
		form.subdomain &&
		form.nergaa_site &&
		form.frappe_cloud_site &&
		form.api_key &&
		form.api_secret &&
		form.fc_password,
)

watch(open, (v) => {
	if (!v) setTimeout(() => emit('close'), 200)
})

async function save() {
	saving.value = true
	error.value = ''
	try {
		await call('fc_standby_add', { ...form })
		toast.success('Started. The first copy is on its way.')
		emit('added')
		open.value = false
	} catch (e) {
		error.value = errorText(e)
	} finally {
		saving.value = false
	}
}
</script>
