<template>
	<div class="mx-auto max-w-3xl">
		<h1 class="text-2xl font-semibold text-ink-gray-9">{{ heading }}</h1>
		<p class="mt-2 text-p-base text-ink-gray-7">{{ subheading }}</p>

		<OnboardingProgress
			v-if="pendingSiteRequest || trialSite"
			class="mt-6"
			:request="pendingSiteRequest"
			:site="trialSite"
			:billingReady="isBillingSetupComplete"
		/>

		<section v-if="!trialSite" class="mt-8">
			<h2 class="text-lg font-semibold text-ink-gray-9">
				{{ pendingSiteRequest ? 'Start a different site' : 'Start a site' }}
			</h2>
			<p class="mt-1 text-p-base text-ink-gray-6">
				Pick what you need first. You can add more apps to the same site later.
			</p>
			<AppPicker class="mt-4" :limit="6" />
		</section>

		<section class="mt-10">
			<h2 class="text-lg font-semibold text-ink-gray-9">
				Use a server, or bring a site you have
			</h2>
			<ul
				class="mt-3 divide-y divide-outline-gray-1 border-y border-outline-gray-1"
			>
				<li v-for="option in options" :key="option.title">
					<router-link
						:to="option.route"
						class="flex items-center gap-4 rounded px-1 py-4 hover:bg-surface-gray-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-outline-gray-4"
					>
						<component
							:is="option.icon"
							class="h-5 w-5 shrink-0 text-ink-gray-6"
						/>
						<span class="min-w-0 flex-1">
							<span class="block text-base font-medium text-ink-gray-9">
								{{ option.title }}
							</span>
							<span class="mt-1 block text-p-sm text-ink-gray-6">
								{{ option.description }}
							</span>
						</span>
						<lucide-chevron-right class="h-4 w-4 shrink-0 text-ink-gray-5" />
					</router-link>
				</li>
			</ul>
		</section>

		<p class="mt-6 text-p-base text-ink-gray-6">
			Not ready yet?
			<router-link class="text-ink-gray-9 underline" :to="{ name: 'Site List' }"
				>Look around the dashboard</router-link
			>
			and come back to this page any time.
		</p>
	</div>
</template>

<script>
import LucideCloud from '~icons/lucide/cloud'
import LucideCopy from '~icons/lucide/copy-check'
import LucidePlug from '~icons/lucide/plug'
import LucideServer from '~icons/lucide/server'
import AppPicker from './onboarding/AppPicker.vue'
import OnboardingProgress from './onboarding/OnboardingProgress.vue'

const OPTIONS = [
	{
		title: 'Rent a new server',
		description: 'Your own machine, set up and looked after for you. One bill.',
		icon: LucideServer,
		route: { name: 'New NERGAA Server', query: { how: 'nergaa' } },
	},
	{
		title: 'Create a server in your cloud account',
		description: 'Hetzner, Servercore, DigitalOcean, Vultr or Linode.',
		icon: LucideCloud,
		route: { name: 'New NERGAA Server', query: { how: 'own' } },
	},
	{
		title: 'Connect a server you already have',
		description: 'Sign in to it once, or run one command on it.',
		icon: LucidePlug,
		route: { name: 'New NERGAA Server', query: { how: 'connect' } },
	},
	{
		title: 'Keep a copy of a Frappe Cloud site here',
		description:
			'If the main site stops answering, your address moves to the copy.',
		icon: LucideCopy,
		route: { path: '/nergaa-standby', query: { add: 'frappe-cloud' } },
	},
]

export default {
	name: 'Onboarding',
	components: { AppPicker, OnboardingProgress },
	created() {
		this.options = OPTIONS
	},
	computed: {
		pendingSiteRequest() {
			return this.$team.doc.pending_site_request
		},
		trialSite() {
			return this.$team.doc.trial_sites?.[0]
		},
		isBillingSetupComplete() {
			const team = this.$team.doc
			return Boolean(team.billing_details?.name && team.payment_mode)
		},
		heading() {
			if (this.pendingSiteRequest) return 'Finish setting up your site'
			if (this.trialSite) return 'Your site is ready'
			return 'What would you like to set up?'
		},
		subheading() {
			return this.pendingSiteRequest || this.trialSite
				? 'Pick up where you left off, or add something else.'
				: 'Your account is ready. A trial site needs no payment details.'
		},
	},
}
</script>
