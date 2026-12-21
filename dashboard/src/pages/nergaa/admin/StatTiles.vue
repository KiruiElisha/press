<template>
	<div class="grid grid-cols-2 gap-3 md:grid-cols-4">
		<div
			v-for="t in tiles"
			:key="t.label"
			class="rounded-lg border border-outline-gray-2 bg-surface-white px-4 py-3"
			:class="t.tone === 'red' && t.value ? 'border-outline-red-2 bg-surface-red-1' : ''"
		>
			<div class="text-sm text-ink-gray-5">{{ t.label }}</div>
			<div
				class="mt-1 text-2xl font-semibold"
				:class="{
					'text-ink-green-3': t.tone === 'green',
					'text-ink-red-4': t.tone === 'red' && t.value,
					'text-ink-gray-9': !t.tone || (t.tone === 'red' && !t.value),
				}"
			>
				{{ t.value }}
			</div>
			<div v-if="t.hint" class="mt-0.5 truncate text-sm text-ink-gray-5">
				{{ t.hint }}
			</div>
		</div>
	</div>
</template>

<script setup>
defineProps({ tiles: { type: Array, required: true } })
</script>
