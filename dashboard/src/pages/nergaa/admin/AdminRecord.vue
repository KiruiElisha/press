<template>
	<div class="space-y-5">
		<ErrorMessage :message="error" />
		<template v-if="fields">
			<!-- a standby server: how good its copy is, and a takeover on its way -->
			<div
				v-if="data?.standby"
				class="rounded-lg border px-4 py-3 text-base"
				:class="
					data.standby.problems?.length || data.takeover.error
						? 'border-outline-red-2 bg-surface-red-1'
						: 'border-outline-gray-2'
				"
			>
				<div class="font-medium text-ink-gray-9">{{ standbyTitle }}</div>
				<div v-if="data.takeover.error" class="mt-1 text-ink-red-4">
					{{ data.takeover.error }}
				</div>
				<ul v-if="data.standby.problems?.length" class="mt-1 list-disc pl-5">
					<li v-for="p in data.standby.problems" :key="p">{{ p }}</li>
				</ul>
				<div class="mt-1 text-sm text-ink-gray-6">
					Database {{ lagText(data.standby.lag_seconds) }} behind · disk
					{{ data.standby.disk_used_percent || 0 }}% used · checked
					{{ ago(data.standby.checked) }}
				</div>
			</div>

			<dl
				v-if="data?.show.length"
				class="grid grid-cols-2 gap-x-6 gap-y-2 text-base sm:grid-cols-3"
			>
				<div v-for="s in data.show" :key="s.label" class="min-w-0">
					<dt class="text-xs text-ink-gray-5">{{ s.label }}</dt>
					<dd class="break-words text-ink-gray-8">{{ show(s.value) }}</dd>
				</div>
			</dl>

			<div v-if="actions.length" class="flex flex-wrap gap-2">
				<Button
					v-for="a in actions"
					:key="a.key"
					:label="a.label"
					:theme="a.danger ? 'red' : 'gray'"
					variant="subtle"
					:loading="busy === a.key"
					@click="a.confirm || a.danger ? ask(a) : run(a)"
				/>
			</div>

			<!-- typing the name is the confirmation for what can't be undone -->
			<div
				v-if="asking"
				class="space-y-3 rounded-lg border border-outline-red-2 p-4"
			>
				<div class="text-base text-ink-gray-8">
					<b>{{ asking.label }}?</b> {{ asking.danger }}
				</div>
				<FormControl
					v-if="asking.confirm"
					v-model="typed"
					:label="`Type ${asking.confirm} to confirm`"
				/>
				<div class="flex gap-2">
					<Button
						variant="solid"
						theme="red"
						:label="asking.label"
						:disabled="Boolean(asking.confirm) && typed.trim() !== asking.confirm"
						:loading="busy === asking.key"
						@click="run(asking)"
					/>
					<Button label="Keep as it is" @click="asking = null" />
				</div>
			</div>

			<div
				v-if="once"
				class="rounded-lg border border-outline-amber-2 bg-surface-amber-1 p-4"
			>
				<div class="mb-2 text-base font-medium text-ink-gray-9">
					Copy this now. It isn't shown again.
				</div>
				<div v-for="(v, k) in once" :key="k" class="mb-2">
					<div class="text-xs text-ink-gray-5">{{ k }}</div>
					<div
						class="font-mono select-all whitespace-pre-wrap break-all text-sm text-ink-gray-9"
					>
						{{ v }}
					</div>
				</div>
			</div>

			<form v-if="fields.length" class="space-y-5" @submit.prevent="save">
				<section v-for="s in sections" :key="s.name">
					<h3
						v-if="s.name"
						class="mb-2 text-base font-semibold text-ink-gray-9"
					>
						{{ s.name }}
					</h3>
					<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
						<AdminField
							v-for="f in s.fields"
							:key="f.name"
							v-model="values[f.name]"
							:resource="resource"
							:field="f"
							:values="values"
							:is-set="data?.secrets_set.includes(f.name)"
						/>
					</div>
				</section>
				<Button
					type="submit"
					variant="solid"
					:label="create ? 'Add' : 'Save changes'"
					:loading="busy === 'save'"
					:disabled="!create && !Object.keys(changes).length"
				/>
			</form>
		</template>
	</div>
</template>

<script setup>
import { Button, ErrorMessage, FormControl } from 'frappe-ui'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'
import AdminField from './AdminField.vue'
import { ago, call, errorText, lagText, show, visible } from './admin'

const props = defineProps({
	resource: { type: String, required: true },
	name: { type: String, default: null },
	create: { type: Array, default: null },
})
const emit = defineEmits(['changed', 'saved', 'gone'])

const data = ref(null)
const values = ref({})
const before = ref({})
const error = ref('')
const busy = ref('')
const asking = ref(null)
const typed = ref('')
const once = ref(null)

const fields = computed(() => props.create || data.value?.fields)
const shown = computed(() =>
	fields.value.filter((f) => visible(f.when, values.value)),
)
const sections = computed(() => {
	const out = []
	for (const f of shown.value) {
		let s = out.find((x) => x.name === f.section)
		if (!s) out.push((s = { name: f.section, fields: [] }))
		s.fields.push(f)
	}
	return out
})
const changes = computed(() => {
	const out = {}
	for (const f of shown.value) {
		const v = values.value[f.name]
		if (String(v ?? '') !== String(before.value[f.name] ?? '')) out[f.name] = v
	}
	return out
})

const actions = computed(() => [
	...(data.value?.actions || []),
	...(data.value?.delete
		? [
				{
					key: '__delete',
					label: 'Delete',
					confirm: data.value.name,
					danger: "This can't be undone.",
				},
			]
		: []),
])

const STATES = {
	stopping: "Taking over: stopping the main server's benches",
	promoting: 'Taking over: starting the sites here',
	switching: 'Taking over: moving visitors here',
	live: 'Visitors are on this standby',
	returning: 'Sending visitors back to the main server',
	returned:
		'Visitors are back on the main server. This copy no longer follows it: remove this standby and add a new one.',
	failed: 'The takeover stopped',
}
const PHASES = {
	new: 'Waiting for the first copy',
	seeding: 'Making the first copy',
	following: 'Ready to take over',
	promoting: 'Taking over',
	promoted: 'Running the sites',
}
const standbyTitle = computed(
	() =>
		STATES[data.value.takeover.state] ||
		PHASES[data.value.standby.phase] ||
		'Not checked yet',
)

async function load(keepForm = false) {
	try {
		const got = await call('admin_record', {
			resource: props.resource,
			name: props.name || undefined,
		})
		data.value = got
		if (!keepForm) {
			values.value = { ...got.values }
			before.value = { ...got.values }
		}
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	}
}

async function save() {
	busy.value = 'save'
	error.value = ''
	try {
		const sent = props.create
			? Object.fromEntries(
					shown.value
						.map((f) => [f.name, values.value[f.name]])
						.filter(([, v]) => v !== undefined && v !== null && v !== ''),
				)
			: changes.value
		const { name } = await call('admin_save', {
			resource: props.resource,
			name: props.name || undefined,
			values: JSON.stringify(sent),
		})
		toast.success('Saved')
		if (props.create) emit('saved', name)
		else {
			emit('changed')
			await load()
		}
	} catch (e) {
		error.value = errorText(e)
	} finally {
		busy.value = ''
	}
}

function ask(a) {
	asking.value = a
	typed.value = ''
}

async function run(a) {
	busy.value = a.key
	error.value = ''
	try {
		const got = await call(
			a.key === '__delete' ? 'admin_delete' : 'admin_action',
			{
				resource: props.resource,
				name: props.name || undefined,
				...(a.key === '__delete' ? {} : { action: a.key }),
				confirm: typed.value || undefined,
			},
		)
		asking.value = null
		once.value = got.shown_once || null
		if (got.message) toast.success(got.message)
		if (a.key === '__delete') return emit('gone')
		emit('changed')
		await load(true)
	} catch (e) {
		error.value = errorText(e)
	} finally {
		busy.value = ''
	}
}

// A takeover moves along by itself; follow it without touching what is being typed.
let timer
onMounted(async () => {
	if (props.create) {
		for (const f of props.create)
			if (f.default) values.value[f.name] = f.default
			else if (f.type === 'Select')
				values.value[f.name] = String(f.options || '').split('\n')[0]
		return
	}
	await load()
	if (data.value?.standby)
		timer = setInterval(
			() => !document.hidden && !busy.value && load(true),
			10000,
		)
})
onBeforeUnmount(() => clearInterval(timer))
</script>
