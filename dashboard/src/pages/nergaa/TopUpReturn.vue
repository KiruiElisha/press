<template>
	<!-- Back from paying a top-up by card or PayPal (NERGAA Cloud sends people to /dashboard/billing?topup=…) -->
	<div
		v-if="text"
		class="flex items-start gap-2 rounded-md border border-outline-gray-2 px-4 py-3 text-base text-ink-gray-8"
	>
		<lucide-loader-circle
			v-if="state === 'waiting'"
			class="mt-0.5 h-4 w-4 shrink-0 animate-spin text-ink-blue-3"
		/>
		<lucide-circle-check
			v-else-if="state === 'done'"
			class="mt-0.5 h-4 w-4 shrink-0 text-ink-green-3"
		/>
		<lucide-circle-alert
			v-else
			class="mt-0.5 h-4 w-4 shrink-0 text-ink-red-4"
		/>
		<span>{{ text }}</span>
	</div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { call, errorText } from "./api";

const emit = defineEmits(["paid"]);
const route = useRoute();
const router = useRouter();
const text = ref("");
const state = ref("");
let stopped = false;

onMounted(() => {
	const name = route.query.topup;
	if (!name) return;
	state.value = "waiting";
	text.value = "Checking your payment…";
	let tries = 0;
	const tick = () => {
		if (stopped) return;
		call("status", { name })
			.then((s) => {
				if (s.status === "Completed") {
					state.value = "done";
					text.value = `${s.credit_amount} ${s.credit_currency} added to your balance.`;
					emit("paid");
					router.replace({ query: {} });
				} else if (["Failed", "Cancelled"].includes(s.status)) {
					state.value = "failed";
					text.value =
						s.error || "The payment didn't go through, so nothing was added.";
				} else if (++tries < 20) setTimeout(tick, 3000);
				else
					text.value =
						"The payment is still being confirmed. Your balance updates when it arrives.";
			})
			.catch((e) => {
				state.value = "failed";
				text.value = errorText(e);
			});
	};
	tick();
});
onBeforeUnmount(() => (stopped = true));
</script>
