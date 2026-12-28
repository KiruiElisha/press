<template>
	<SetupLayout
		:title="product ? `Name your ${product.title} site` : 'Name your site'"
		subtitle="This is the address you and your team will open. You can use your own domain later."
		:logo="product?.logo"
		:back="{ label: 'Choose another app', route: { name: 'SignupAppSelector' } }"
	>
		<form @submit.prevent="createSite">
			<label for="subdomain" class="block text-base text-ink-gray-7">
				Site address
			</label>
			<div
				class="mt-1.5 flex h-10 w-full overflow-hidden rounded border border-outline-gray-2 bg-surface-white focus-within:border-outline-gray-4 focus-within:ring-2 focus-within:ring-outline-gray-3"
			>
				<input
					id="subdomain"
					ref="subdomainInput"
					v-model="subdomain"
					class="min-w-0 flex-1 border-0 bg-transparent px-3 text-base text-ink-gray-9 placeholder-ink-gray-4 focus:ring-0 dark:[color-scheme:dark]"
					placeholder="your-company"
					autocomplete="off"
					autocapitalize="none"
					spellcheck="false"
					maxlength="32"
					aria-describedby="subdomain-status"
					data-record="true"
					@input="onInput"
				/>
				<span
					class="flex max-w-[55%] items-center truncate bg-surface-gray-2 px-3 text-base text-ink-gray-7"
					>.{{ domain }}</span
				>
			</div>
			<p
				id="subdomain-status"
				role="status"
				class="mt-2 flex min-h-5 items-center gap-1.5 text-p-sm"
				:class="status.tone"
			>
				<component :is="status.icon" v-if="status.icon" class="h-4 w-4" />
				{{ status.text }}
			</p>

			<ErrorMessage class="mt-3" :message="$resources.createSite.error" />
			<Button
				class="mt-5 w-full sm:w-auto"
				size="md"
				type="submit"
				variant="solid"
				label="Create site"
				:disabled="!canCreate"
				:loading="$resources.createSite.loading"
				loadingText="Creating site"
			/>
			<p v-if="product?.trial_days" class="mt-4 text-p-base text-ink-gray-6">
				Free for {{ product.trial_days }} days. No payment details needed to
				start.
			</p>
		</form>
	</SetupLayout>
</template>

<script>
import { debounce } from 'frappe-ui'
import { toast } from 'vue-sonner'
import LucideCheck from '~icons/lucide/check'
import LucideX from '~icons/lucide/x'
import SetupLayout from '../../components/onboarding/SetupLayout.vue'
import { validateSubdomain } from '../../utils/site'

const RULES = '5 to 32 lowercase letters, numbers and hyphens.'

export default {
	name: 'SignupSetup',
	props: ['productId'],
	components: { SetupLayout },
	data() {
		return { subdomain: '', checked: '' }
	},
	created() {
		this.checkAvailability = debounce(() => {
			if (this.subdomain && !this.formatError)
				this.$resources.available.submit()
		}, 400)
	},
	resources: {
		siteRequest() {
			return {
				url: 'press.api.product_trial.get_request',
				params: {
					product: this.productId,
					account_request: this.$team.doc.account_request,
				},
				auto: !!this.product,
				initialData: {},
				onSuccess: (data) => {
					if (data?.status !== 'Pending') return this.showProgress(data.name)
					if (data.prefilled_subdomain && !this.subdomain) {
						this.subdomain = data.prefilled_subdomain
					}
					this.checkAvailability()
				},
				onError(error) {
					toast.error(error.messages.join('\n'))
				},
			}
		},
		product() {
			return {
				type: 'document',
				doctype: 'Product Trial',
				name: this.productId,
				auto: true,
			}
		},
		available() {
			return {
				url: 'press.api.site.exists',
				makeParams: () => ({ subdomain: this.subdomain, domain: this.domain }),
				transform: (exists) => !exists,
				onSuccess() {
					this.checked = this.$resources.available.params?.subdomain
				},
			}
		},
		createSite() {
			return {
				url: 'press.api.client.run_doc_method',
				makeParams: () => ({
					dt: 'Product Trial Request',
					dn: this.requestName,
					method: 'create_site',
					args: { subdomain: this.subdomain, domain: this.domain },
				}),
				onSuccess: () => this.showProgress(this.requestName),
			}
		},
	},
	computed: {
		product() {
			return this.$resources.product?.doc
		},
		requestName() {
			return this.$resources.siteRequest.data?.name
		},
		domain() {
			return this.$resources.siteRequest.data?.domain || this.product?.domain
		},
		formatError() {
			return validateSubdomain(this.subdomain)
		},
		isChecked() {
			return this.checked === this.subdomain
		},
		isAvailable() {
			return this.isChecked && this.$resources.available.data
		},
		canCreate() {
			// A failed check doesn't block: the server checks the name again
			const allowed = this.isAvailable || this.$resources.available.error
			return Boolean(this.requestName && !this.formatError && allowed)
		},
		status() {
			const quiet = 'text-ink-gray-6'
			if (!this.subdomain) return { text: RULES, tone: quiet }
			if (this.formatError) return { text: this.formatError, tone: quiet }
			if (this.$resources.available.error)
				return { text: "Couldn't check this name yet.", tone: quiet }
			if (!this.isChecked) return { text: 'Checking the name…', tone: quiet }
			if (!this.isAvailable)
				return {
					text: 'This name is taken. Try another.',
					tone: 'text-ink-red-4',
					icon: LucideX,
				}
			return {
				text: `${this.subdomain}.${this.domain} is free`,
				tone: 'text-ink-green-3',
				icon: LucideCheck,
			}
		},
	},
	mounted() {
		this.$nextTick(() => this.$refs.subdomainInput?.focus())
		this.$pulse?.capture('trial_setup_viewed', { product: this.productId })
	},
	methods: {
		onInput() {
			this.subdomain = this.subdomain.toLowerCase().replace(/[\s_.]+/g, '-')
			this.$resources.available.error = null
			this.checkAvailability()
		},
		createSite() {
			if (!this.canCreate) return
			this.$pulse?.capture('trial_create_site_clicked', {
				product: this.productId,
			})
			this.$resources.createSite.submit()
		},
		showProgress(request) {
			this.$router.push({
				name: 'SignupLoginToSite',
				params: { productId: this.productId },
				query: { product_trial_request: request },
			})
		},
	},
}
</script>
