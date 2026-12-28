<template>
	<div class="h-full overflow-auto">
		<div class="mx-auto w-full px-5 py-8 sm:py-14" :class="width">
			<router-link
				v-if="back"
				:to="back.route"
				class="inline-flex items-center gap-1 rounded text-base text-ink-gray-6 hover:text-ink-gray-9"
			>
				<lucide-chevron-left class="h-4 w-4" />
				{{ back.label }}
			</router-link>
			<img v-if="logo" :src="logo" alt="" class="mt-6 h-11 w-11 rounded" />
			<h1 class="mt-5 text-2xl font-semibold text-ink-gray-9">{{ title }}</h1>
			<p v-if="subtitle" class="mt-2 break-words text-p-base text-ink-gray-7">
				{{ subtitle }}
			</p>
			<div class="mt-6"><slot /></div>
		</div>
	</div>
</template>

<script setup>
defineProps({
	title: { type: String, required: true },
	subtitle: { type: String, default: '' },
	logo: { type: String, default: '' },
	back: { type: Object, default: null },
	width: { type: String, default: 'max-w-lg' },
})
</script>
