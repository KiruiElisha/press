<template>
	<div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
		<button
			v-for="m in methods"
			:key="m.key"
			type="button"
			@click="$emit('update:modelValue', m.key)"
			:class="[
				modelValue === m.key
					? 'border-outline-gray-5 ring-1 ring-outline-gray-5'
					: 'border-outline-gray-2 hover:bg-surface-gray-1',
				'flex items-start gap-2 rounded-md border bg-surface-white px-3 py-2 text-left',
			]"
		>
			<lucide-credit-card
				v-if="m.card || m.newCard"
				class="mt-0.5 h-4 w-4 shrink-0 text-ink-gray-6"
			/>
			<lucide-smartphone
				v-else-if="m.phone"
				class="mt-0.5 h-4 w-4 shrink-0 text-ink-gray-6"
			/>
			<lucide-wallet v-else class="mt-0.5 h-4 w-4 shrink-0 text-ink-gray-6" />
			<span class="min-w-0">
				<span class="block text-base font-medium text-ink-gray-9">
					{{ m.label }}
				</span>
				<span v-if="m.note" class="mt-0.5 block text-sm text-ink-gray-5">
					{{ m.note }}
				</span>
			</span>
		</button>
	</div>
</template>

<script setup>
// The ways to pay (api.payMethods) as choices: saved cards first.
defineProps({
	methods: { type: Array, required: true },
	modelValue: { type: String, default: null },
});
defineEmits(["update:modelValue"]);
</script>
