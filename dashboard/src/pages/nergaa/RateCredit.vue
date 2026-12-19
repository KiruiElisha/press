<template>
	<p class="text-xs text-ink-gray-5">
		<a
			:href="RATE_CREDIT.url"
			target="_blank"
			rel="noopener"
			class="underline hover:text-ink-gray-7"
			>{{ RATE_CREDIT.text }}</a
		>
	</p>
</template>

<script setup>
import { RATE_CREDIT } from "./api";
</script>
