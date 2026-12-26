<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'NERGAA Admin', route: '/nergaa-admin/standby' },
					{ label: 'Controls', route: '/nergaa-admin/controls' },
					...(current
						? [
								{
									label: current.title,
									route: `/nergaa-admin/controls/${current.key}`,
								},
							]
						: []),
				]"
			/>
			<template #actions>
				<Button
					v-if="table?.create"
					variant="solid"
					label="Add"
					@click="openForm(null)"
				/>
			</template>
		</Header>

		<div class="flex flex-1 flex-col gap-5 p-5 md:flex-row">
			<nav class="shrink-0 md:w-48" aria-label="Controls">
				<div v-for="g in groups" :key="g.name" class="mb-4">
					<div class="mb-1 px-2 text-sm text-ink-gray-5">{{ g.name }}</div>
					<router-link
						v-for="r in g.items"
						:key="r.key"
						:to="`/nergaa-admin/controls/${r.key}`"
						class="block rounded px-2 py-1.5 text-base text-ink-gray-8 hover:bg-surface-gray-2"
						:class="r.key === resource && 'bg-surface-gray-3 font-medium'"
					>
						{{ r.title }}
					</router-link>
				</div>
			</nav>

			<main class="min-w-0 flex-1 space-y-4">
				<div
					v-if="error"
					class="rounded-md border border-outline-red-2 bg-surface-red-1 px-4 py-3 text-base text-ink-red-4"
				>
					{{ error }}
				</div>
				<p v-if="current" class="text-base text-ink-gray-6">
					{{ current.about }}
				</p>

				<div
					v-if="table"
					class="overflow-x-auto rounded-lg border border-outline-gray-2"
				>
					<table class="w-full text-base">
						<thead class="bg-surface-gray-1 text-left text-sm text-ink-gray-5">
							<tr>
								<th class="px-3 py-2 font-medium">Name</th>
								<th
									v-for="c in table.columns"
									:key="c.name"
									class="px-3 py-2 font-medium"
								>
									{{ c.label }}
								</th>
							</tr>
						</thead>
						<tbody>
							<tr v-if="!table.rows.length">
								<td
									:colspan="table.columns.length + 1"
									class="px-3 py-6 text-center text-ink-gray-5"
								>
									None yet.
								</td>
							</tr>
							<tr
								v-for="row in table.rows"
								:key="row.name"
								class="cursor-pointer border-t border-outline-gray-1 align-top hover:bg-surface-gray-1"
								@click="openForm(row.name)"
							>
								<td class="px-3 py-2">
									<button class="text-left font-medium text-ink-gray-9">
										{{ row.name }}
									</button>
								</td>
								<td
									v-for="c in table.columns"
									:key="c.name"
									class="max-w-64 truncate px-3 py-2 text-ink-gray-7"
								>
									<Badge
										v-if="c.name === 'status' && row.status"
										:label="row.status"
										:theme="theme(row.status)"
									/>
									<template v-else>{{ show(row[c.name], c.type) }}</template>
								</td>
							</tr>
						</tbody>
					</table>
				</div>

				<AdminRecord
					v-if="current?.single"
					:key="resource"
					:resource="resource"
				/>
			</main>
		</div>

		<Dialog
			v-model="formOpen"
			:options="{ title: formName || `Add to ${current?.title}`, size: '2xl' }"
		>
			<template #body-content>
				<AdminRecord
					v-if="formOpen"
					:key="formName || 'new'"
					:resource="resource"
					:name="formName"
					:create="formName ? null : table.create"
					@changed="load"
					@saved="saved"
					@gone="closeForm"
				/>
			</template>
		</Dialog>
	</div>
</template>

<script setup>
import { Badge, Breadcrumbs, Button, Dialog } from 'frappe-ui'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Header from '@/components/Header.vue'
import AdminRecord from './AdminRecord.vue'
import { call, errorText, show, theme } from './admin'

const route = useRoute()
const router = useRouter()
const list = ref([])
const table = ref(null)
const error = ref('')
const formOpen = ref(false)
const formName = ref(null)

const resource = computed(() => route.params.resource || '')
const current = computed(() => list.value.find((r) => r.key === resource.value))
const groups = computed(() => {
	const out = []
	for (const r of list.value) {
		let g = out.find((x) => x.name === r.group)
		if (!g) out.push((g = { name: r.group, items: [] }))
		g.items.push(r)
	}
	return out
})

async function load() {
	const key = resource.value
	if (!current.value || current.value.single) return
	try {
		const got = await call('admin_records', { resource: key })
		if (key === resource.value) table.value = got
		error.value = ''
	} catch (e) {
		error.value = errorText(e)
	}
}

function openForm(name) {
	formName.value = name
	formOpen.value = true
}
function closeForm() {
	formOpen.value = false
	load()
}
function saved(name) {
	formName.value = name
	load()
}

watch(resource, () => {
	table.value = null
	formOpen.value = false
	load()
})
onMounted(async () => {
	try {
		list.value = await call('admin_resources')
		if (!resource.value && list.value.length)
			router.replace(`/nergaa-admin/controls/${list.value[0].key}`)
		else load()
	} catch (e) {
		error.value = errorText(e)
	}
})
</script>
