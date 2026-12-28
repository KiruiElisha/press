<template>
	<div class="rounded-md border border-outline-gray-2 p-4 sm:p-5">
		<template v-if="request">
			<h2 class="text-base font-medium text-ink-gray-9">
				{{ failed ? `${request.title} wasn't created` : request.title }}
			</h2>
			<p class="mt-1 text-p-base text-ink-gray-6">
				{{ failed
						? 'Something went wrong on our side. Try again, or write to support.'
						: 'Choose an address and your site is created.' }}
			</p>
			<div class="mt-4 flex flex-wrap gap-2">
				<Button
					variant="solid"
					:label="failed ? 'Try again' : 'Continue'"
					:route="setupRoute"
				/>
				<Button v-if="failed" label="Write to support" :link="supportLink" />
			</div>
		</template>

		<template v-else>
			<a
				class="break-all text-base font-medium text-ink-gray-9 underline"
				:href="`https://${address}`"
				target="_blank"
				rel="noopener"
				>{{ address }}</a
			>
			<p class="mt-1 text-p-base text-ink-gray-6">
				The trial ends on {{ $format.date(site.trial_end_date, 'LL') }}.
				{{ billingReady
						? 'Billing is set up, so the site carries on after that.'
						: "Add billing details before then to keep the site. You aren't charged until the trial ends." }}
			</p>
			<div class="mt-4 flex flex-wrap gap-2">
				<Button
					v-if="!billingReady"
					variant="solid"
					label="Set up billing"
					route="/billing"
				/>
				<Button
					label="Manage site"
					:route="{ name: 'Site Detail', params: { name: site.name } }"
				/>
			</div>
		</template>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { supportLink } from '@/utils/support'

const props = defineProps({
	request: { type: Object, default: null },
	site: { type: Object, default: null },
	billingReady: Boolean,
})

const failed = computed(() => props.request?.status === 'Error')
const address = computed(() => props.site?.host_name || props.site?.name)
const setupRoute = computed(() => ({
	name: 'SignupSetup',
	params: { productId: props.request.product_trial },
	query: { account_request: props.request.account_request },
}))
</script>
