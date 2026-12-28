<template>
	<SetupLayout
		v-if="siteRequestDoc?.status === 'Error'"
		title="Your site wasn't created"
		subtitle="Something went wrong on our side. Nothing was charged."
		:logo="saasProduct?.logo"
	>
		<div class="flex flex-wrap gap-2">
			<Button
				variant="solid"
				label="Try again"
				:route="{ name: 'SignupSetup', params: { productId } }"
			/>
			<Button label="Write to support" :link="supportLink" />
		</div>
	</SetupLayout>
	<SetupLayout
		v-else
		title="Creating your site"
		:subtitle="siteRequestDoc?.domain || siteRequestDoc?.site"
		:logo="saasProduct?.logo"
	>
		<Progress size="lg" :value="progressCount" />
		<ol class="mt-6 space-y-3" aria-live="polite">
			<li
				v-for="(step, index) in steps"
				:key="step"
				class="flex items-center gap-3 text-base"
				:class="index > currentStep ? 'text-ink-gray-5' : 'text-ink-gray-9'"
			>
				<lucide-check
					v-if="index < currentStep"
					class="h-4 w-4 text-ink-green-3"
				/>
				<LoadingIndicator v-else-if="index === currentStep" class="h-4 w-4" />
				<lucide-circle v-else class="h-4 w-4 text-ink-gray-4" />
				{{ step }}
			</li>
		</ol>
		<p class="mt-8 text-p-base text-ink-gray-6">
			The site opens by itself when it's ready. You can close this page and come
			back: the work carries on.
		</p>
	</SetupLayout>
</template>
<script>
import { LoadingIndicator, Progress } from 'frappe-ui'
import SetupLayout from '../../components/onboarding/SetupLayout.vue'
import { supportLink } from '../../utils/support'

const STEPS = [
	'Creating the site',
	'Installing the app',
	'Setting it up',
	'Opening your site',
]

export default {
	name: 'SignupLoginToSite',
	props: ['productId'],
	components: {
		LoadingIndicator,
		Progress,
		SetupLayout,
	},
	created() {
		this.steps = STEPS
		this.supportLink = supportLink
	},
	data() {
		return {
			product_trial_request: this.$route.query.product_trial_request,
			progressCount: 0,
			currentStep: 0,
			currentBuildStep: 'Configuring your setup',
		}
	},
	resources: {
		saasProduct() {
			return {
				type: 'document',
				doctype: 'Product Trial',
				name: this.productId,
				auto: true,
			}
		},
		siteRequest() {
			return {
				type: 'document',
				doctype: 'Product Trial Request',
				name: this.product_trial_request,
				realtime: true,
				auto: true,
				onSuccess(doc) {
					if (doc.status === 'Site Created') {
						this.showCompleteProgress()
						setTimeout(() => {
							this.loginToSite()
						}, 500)
					} else if (this.isSiteProvisioning(doc.status)) {
						this.$resources.siteRequest.getProgress.reload()
					}
				},
				whitelistedMethods: {
					getProgress: {
						method: 'get_progress',
						makeParams() {
							return {
								current_progress: this.progressCount,
							}
						},
						onSuccess: (data) => {
							if (data.current_step === 'Site Created') {
								this.showCompleteProgress()
								setTimeout(() => {
									this.loginToSite()
								}, 500)
								return
							}

							const currentStepMap = {
								'Wait for Site': 'Creating your site',
								'New Site': 'Creating your site',
								'Prefilling Setup Wizard': 'Configuring your site',
								'Adding Domain': 'Configuring your site',
								'Site Created': 'Almost there',
							}

							this.currentBuildStep =
								currentStepMap[data.current_step] ||
								data.current_step ||
								this.currentBuildStep
							const nextProgress = Number(data.progress || 0)

							if (
								!(
									this.$resources.siteRequest.getProgress.error &&
									this.progressCount <= 10
								)
							) {
								const visibleProgress = Math.min(
									Math.max(nextProgress, this.progressCount + 0.2),
									95,
								)
								this.progressCount = Math.round(visibleProgress * 10) / 10
								setTimeout(() => {
									if (
										['Site Created', 'Error'].includes(
											this.$resources.siteRequest.doc.status,
										)
									)
										return

									this.$resources.siteRequest.getProgress.reload()
								}, 2000)
							}
						},
					},
					isSiteReachable: {
						method: 'is_site_reachable',
						onError() {},
					},
					getLoginSid: {
						method: 'get_login_sid',
						onSuccess(loginURL) {
							window.open(loginURL, '_self')
						},
					},
				},
			}
		},
	},
	computed: {
		saasProduct() {
			return this.$resources.saasProduct.doc
		},
		siteRequestDoc() {
			return this.$resources?.siteRequest?.doc
		},
	},
	watch: {
		// Never moves back, as some of the server's steps have names we don't show
		currentBuildStep(step) {
			this.currentStep = Math.max(this.currentStep, this.stepIndex(step))
		},
	},
	methods: {
		stepIndex(step) {
			if (/^(Configuring your site|Finalizing|Almost)/.test(step)) return 2
			return step === 'Installing apps' ? 1 : 0
		},
		showCompleteProgress() {
			this.progressCount = 100
			this.currentStep = STEPS.length - 1
		},
		isSiteProvisioning(status) {
			return [
				'Wait for Site',
				'Prefilling Setup Wizard',
				'Adding Domain',
			].includes(status)
		},
		async loginToSite() {
			this.$pulse?.capture('trial_redirected_to_site', {
				product: this.productId,
				site: this.siteRequestDoc?.site,
			})
			for (let attempt = 0; attempt < 30; attempt++) {
				const reachable = await this.$resources.siteRequest.isSiteReachable
					.submit()
					.catch(() => false)
				if (reachable) break
				await new Promise((resolve) => setTimeout(resolve, 3000))
			}
			this.$resources.siteRequest.getLoginSid.submit()
		},
	},
}
</script>
