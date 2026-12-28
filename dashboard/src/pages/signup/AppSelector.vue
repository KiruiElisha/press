<template>
	<SetupLayout
		title="Choose an app"
		subtitle="Your site starts with this app. You can add more later."
		width="max-w-3xl"
		:back="{ label: 'Back', route: { name: 'Welcome' } }"
	>
		<AppPicker />
	</SetupLayout>
</template>

<script>
import AppPicker from '../../components/onboarding/AppPicker.vue'
import SetupLayout from '../../components/onboarding/SetupLayout.vue'
import { getTeam } from '../../data/team'

export default {
	name: 'SignupAppSelector',
	components: { AppPicker, SetupLayout },
	beforeRouteEnter(to, from, next) {
		const team = getTeam()
		window.$team = team
		const { complete, site_created } = team.doc.onboarding
		const settled = site_created && (complete || to.query.is_redirect)
		next(settled ? { name: 'Site List' } : undefined)
	},
}
</script>
