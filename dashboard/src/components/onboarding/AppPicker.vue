<template>
	<div>
		<FormControl
			v-if="!limit"
			v-model="search"
			type="text"
			placeholder="Search apps"
			aria-label="Search apps"
			class="mb-3"
		>
			<template #prefix>
				<lucide-search class="h-4 w-4 text-ink-gray-5" />
			</template>
		</FormControl>

		<div v-if="apps.loading" class="grid gap-3 sm:grid-cols-2">
			<div
				v-for="i in limit || 8"
				:key="i"
				class="h-[4.5rem] animate-pulse rounded-md bg-surface-gray-2"
			/>
		</div>
		<div v-else-if="apps.error" class="text-p-base text-ink-gray-7">
			The list of apps didn't load.
			<Button class="ml-2" label="Try again" @click="apps.reload()" />
		</div>
		<p v-else-if="!shown.length" class="py-6 text-p-base text-ink-gray-6">
			{{ search ? `No app matches “${search}”.` : 'No apps are on offer yet.' }}
		</p>
		<ul v-else class="grid gap-3 sm:grid-cols-2">
			<li
				v-for="(app, index) in shown"
				:key="app.name"
				:class="limit && index >= 4 ? 'hidden sm:block' : ''"
			>
				<button
					type="button"
					class="flex h-full w-full items-center gap-3 rounded-md border border-outline-gray-2 p-3 text-left transition-colors hover:border-outline-gray-4 hover:bg-surface-gray-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-4 disabled:opacity-60"
					:disabled="Boolean(starting)"
					@click="start(app)"
				>
					<img :src="app.image" alt="" class="h-10 w-10 shrink-0 rounded" />
					<span class="min-w-0 flex-1">
						<span class="block text-base font-medium text-ink-gray-9">
							{{ app.title }}
						</span>
						<span class="mt-0.5 line-clamp-2 text-p-sm text-ink-gray-6">
							{{ app.description }}
						</span>
					</span>
					<LoadingIndicator
						v-if="starting === app.name"
						class="h-4 w-4 shrink-0 text-ink-gray-6"
					/>
				</button>
			</li>
		</ul>

		<Button
			v-if="hiddenCount"
			class="mt-3"
			variant="ghost"
			:label="`See all ${apps.data.length} apps`"
			:route="{ name: 'SignupAppSelector' }"
		/>
	</div>
</template>

<script setup>
import { createResource, FormControl, LoadingIndicator } from 'frappe-ui'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import { getToastErrorMessage } from '@/utils/toast'

// With a limit, only the most installed apps show, with a link to the rest
const props = defineProps({ limit: { type: Number, default: 0 } })

const router = useRouter()
const search = ref('')
const starting = ref('')

const apps = createResource({
	url: 'press.api.marketplace.get_marketplace_apps_for_onboarding',
	cache: 'onboarding-apps',
	auto: true,
})
const accountRequest = createResource({
	url: 'press.api.product_trial.get_account_request_for_product_signup',
})

const matching = computed(() => {
	const text = search.value.trim().toLowerCase()
	return (apps.data || []).filter((app) =>
		`${app.title} ${app.description}`.toLowerCase().includes(text),
	)
})
const shown = computed(() =>
	props.limit ? matching.value.slice(0, props.limit) : matching.value,
)
const hiddenCount = computed(() => matching.value.length - shown.value.length)

async function start(app) {
	starting.value = app.name
	try {
		await router.push({
			name: 'SignupSetup',
			params: { productId: app.name },
			query: { account_request: await accountRequest.submit() },
		})
	} catch (error) {
		toast.error(getToastErrorMessage(error))
	} finally {
		starting.value = ''
	}
}
</script>
