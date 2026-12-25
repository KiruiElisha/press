<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { canUseTroubleshoot } from '@/components/troubleshoot/availability'
import { unreadNotificationsCount } from '@/data/notifications'
import { session } from '@/data/session'
import { getTeam } from '@/data/team'
import { searchModalOpen } from '@/data/ui'
import { isMac } from '@/utils/device'
import NotificationPanel from './Notifications.vue'
import { useRealtimeNotifs } from './useRealtimeNotifs'

const $route = useRoute()
const $team = getTeam()
const $session = session

const list = computed(() => {
	if (!$team?.doc) return []

	const routeName = String($route?.name || '')
	const onboardingComplete = $team.doc.onboarding.complete
	const activePartner = Boolean(
		$team.doc.erpnext_partner && $team.doc.partner_status === 'Active',
	)
	const isSaasUser = $team.doc.is_saas_user

	const enforce2FA = Boolean(
		!$team.doc.is_desk_user &&
			$team.doc.enforce_2fa &&
			!$team.doc.user_info?.is_2fa_enabled,
	)

	return [
		{
			name: 'Welcome',
			icon: LucideDoorOpen,
			route: '/welcome',
			isActive: routeName === 'Welcome',
			condition: !onboardingComplete,
		},

		{
			icon: LucideSearch,
			name: 'Search',
			is: 'BUTTON',
			condition: onboardingComplete,
			suffix: isMac() ? '⌘ K' : 'Ctrl+k',
			onClick: () => (searchModalOpen.value = true),
		},

		{
			name: 'Notifications',
			condition: onboardingComplete && !isSaasUser,
			customComponent: NotificationPanel,
			disabled: enforce2FA,
		},

		{
			name: 'Sites',
			icon: LucidePanelTopInactive,
			route: '/sites',
			class: 'mt-1.5',
			isActive:
				['Site List', 'Site Detail', 'New Site'].includes(routeName) ||
				routeName.startsWith('Site Detail'),
			disabled: enforce2FA,
		},

		{
			name: 'Benches',
			icon: LucideBoxes,
			route: onboardingComplete ? '/groups' : '/enable-bench-groups',
			isActive:
				[
					'Release Group List',
					'Release Group Detail',
					'New Release Group',
					'Release Group New Site',
					'Deploy Candidate',
				].includes(routeName) ||
				routeName.startsWith('Release Group Detail') ||
				routeName === 'Enable Benches',
			disabled: enforce2FA,
		},

		{
			name: 'Servers',
			icon: LucideServer,
			route: onboardingComplete ? '/servers' : '/enable-servers',
			isActive:
				[
					'New Server',
					'New NERGAA Server',
					'NERGAA Servers',
					'NERGAA Server',
				].includes(routeName) ||
				routeName.startsWith('Server') ||
				routeName === 'Enable Servers',
			disabled: enforce2FA,
			children: onboardingComplete
				? [
						{
							name: 'All servers',
							icon: LucideServer,
							route: '/servers',
							isActive:
								routeName.startsWith('Server') ||
								routeName === 'Enable Servers',
						},
						{
							name: 'NERGAA Servers',
							icon: LucideCloud,
							route: '/nergaa-servers',
							isActive: [
								'NERGAA Servers',
								'New NERGAA Server',
								'NERGAA Server',
								'New Server',
							].includes(routeName),
						},
					]
				: undefined,
		},

		{
			name: 'Hot standby',
			icon: LucideCopy,
			route: '/nergaa-standby',
			isActive: routeName === 'NERGAA Standby',
			condition: onboardingComplete,
			disabled: enforce2FA,
		},

		{
			name: 'Business Intelligence',
			icon: LucideBarChart3,
			is: 'BUTTON',
			condition: onboardingComplete,
			disabled: enforce2FA,
			onClick: () => {
				window.location.href = '/api/method/press.api.nergaa.bi_open'
			},
		},

		{
			// NERGAA's own operations, for System Managers (the server refuses everyone else too)
			name: 'NERGAA Admin',
			icon: LucideShieldCheck,
			route: '/nergaa-admin/standby',
			condition: Boolean($team.doc?.is_desk_user),
			children: [
				{
					name: 'Hot standby',
					icon: LucideCopy,
					route: '/nergaa-admin/standby',
					isActive: routeName === 'NERGAA Hot Standby',
				},
				{
					name: 'Bills and top-ups',
					icon: LucideReceipt,
					route: '/nergaa-admin/bills',
					isActive: routeName === 'NERGAA Bills',
				},
				{
					name: 'BI streaming',
					icon: LucideActivity,
					route: '/nergaa-admin/bi',
					isActive: routeName === 'NERGAA BI Streams',
				},
				{
					name: 'Fleet',
					icon: LucideServer,
					route: '/nergaa-admin/fleet',
					isActive: routeName === 'NERGAA Fleet',
				},
				{
					name: 'WhatsApp',
					icon: LucideMessageCircle,
					route: '/nergaa-admin/whatsapp',
					isActive: routeName === 'NERGAA WhatsApp',
				},
				{
					name: 'Private sites',
					icon: LucideGlobe,
					route: '/nergaa-admin/private-sites',
					isActive: routeName === 'NERGAA Private Sites',
				},
				{
					name: 'Controls',
					icon: LucideSettings2,
					route: '/nergaa-admin/controls',
					isActive: routeName === 'NERGAA Controls',
				},
				{
					name: 'Security',
					icon: LucideLock,
					route: '/nergaa-admin/security',
					isActive: routeName === 'NERGAA Security',
				},
			],
		},

		{
			name: 'Troubleshoot',
			icon: LucideSparkles,
			route: '/troubleshoot',
			badge: 'Beta',
			isActive: routeName === 'Troubleshoot',
			// The team's flag is the only switch: a team still onboarding may need help most
			condition: canUseTroubleshoot(),
			disabled: enforce2FA,
		},

		{
			name: 'Dev Tools',
			icon: LucideCode,
			route: '/devtools',
			condition: onboardingComplete && !isSaasUser,
			disabled: enforce2FA,
			children: [
				{
					name: 'Log Browser',
					icon: LucideScrollText,
					route: '/log-browser',
					isActive: routeName === 'Log Browser',
				},
				{
					name: 'DB Analyzer',
					icon: LucideActivity,
					route: '/database-analyzer',
					isActive: routeName === 'DB Analyzer',
				},
				{
					name: 'SQL Playground',
					icon: LucideDatabaseZap,
					route: '/sql-playground',
					isActive: routeName === 'SQL Playground',
				},
				{
					name: 'Binlog Browser',
					icon: LucideFileSearch,
					route: '/binlog-browser',
					isActive: routeName === 'Binlog Browser',
					condition: $team.doc.is_binlog_indexer_enabled ?? false,
				},
			].filter((item) => item.condition ?? true),

			isActive: [
				'SQL Playground',
				'DB Analyzer',
				'Log Browser',
				'Binlog Browser',
			].includes(routeName),
		},

		{
			name: 'Marketplace',
			icon: LucideLayoutGrid,
			route: '/apps',
			isActive: routeName.startsWith('Marketplace'),
			css: '-mt-1',
			condition:
				$team.doc?.is_desk_user ||
				(!!$team.doc.is_developer && $session.hasAppsAccess),
			disabled: enforce2FA,
		},

		{
			name: 'Billing',
			icon: LucideWalletCards,
			route: '/billing',
			isActive: routeName.startsWith('Billing'),
			condition: $team.doc?.is_desk_user || $session.hasBillingAccess,
			disabled: enforce2FA,
		},

		{
			name: 'Partnership',
			icon: LucideGlobe,
			route: activePartner ? '/partners' : '/partner-onboarding',
			isActive:
				$route.path.startsWith('/partners') ||
				routeName === 'Partner Onboarding',
			condition:
				(activePartner || Boolean($team.doc.has_partner_onboarding)) &&
				$session.hasPartnerAccess,
			disabled: enforce2FA,
		},

		{
			name: 'Settings',
			icon: LucideSettings,
			route: '/settings',
			isActive: routeName.startsWith('Settings'),
			disabled: enforce2FA,
		},

		{
			name: 'Status',
			icon: LucideActivity,
			route: '/status',
			isActive: routeName === 'Status',
			disabled: enforce2FA,
		},
	].filter((item) => item.condition ?? true)
})

useRealtimeNotifs((data) => {
	if (data.team === $team.doc.name) {
		unreadNotificationsCount.setData((data: number) => data + 1)
	}
})
</script>

<template>
	<slot :list />
</template>
