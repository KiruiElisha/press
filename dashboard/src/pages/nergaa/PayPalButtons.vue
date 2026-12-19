<template>
	<div>
		<div v-if="state === 'loading'" class="text-base text-ink-gray-5">
			Loading PayPal…
		</div>
		<div v-show="state === 'ready'" ref="holder" />
	</div>
</template>

<script setup>
import { onMounted, ref } from "vue";

// PayPal's own buttons, inside the dashboard: the customer pays in PayPal's popup and never leaves the page.
// createOrder starts the payment on the server and returns PayPal's order id; onApprove asks the server to
// capture and credit it. The same flow as the /topup page (payments/api.py).
const props = defineProps({
	clientId: { type: String, required: true },
	currency: { type: String, default: "USD" },
	createOrder: { type: Function, required: true },
	onApprove: { type: Function, required: true },
	onCancel: { type: Function, default: () => {} },
});
const emit = defineEmits(["error", "unavailable"]);

const state = ref("loading");
const holder = ref(null);

function sdk(clientId, currency) {
	// its own namespace, so the card fields' SDK (window.paypalCards) and this one don't clash
	const key = `${clientId}|${currency}`;
	if (window.paypalButtons && window.__nergaaPayPalKey === key)
		return Promise.resolve(window.paypalButtons);
	return new Promise((ok, fail) => {
		document.querySelector("script[data-nergaa-paypal-buttons]")?.remove();
		const s = document.createElement("script");
		s.src =
			"https://www.paypal.com/sdk/js?" +
			new URLSearchParams({
				"client-id": clientId,
				currency,
				intent: "capture",
				components: "buttons",
				"disable-funding": "paylater,venmo,credit",
			}).toString();
		s.setAttribute("data-namespace", "paypalButtons");
		s.setAttribute("data-nergaa-paypal-buttons", "1");
		s.onload = () => {
			window.__nergaaPayPalKey = key;
			ok(window.paypalButtons);
		};
		s.onerror = () =>
			fail(
				new Error(
					"PayPal couldn't be loaded. Check your connection or try another way to pay.",
				),
			);
		document.head.appendChild(s);
	});
}

onMounted(async () => {
	try {
		const paypal = await sdk(props.clientId, props.currency);
		await paypal
			.Buttons({
				style: { layout: "vertical", shape: "rect", label: "pay", height: 40 },
				createOrder: () => props.createOrder(),
				onApprove: () => props.onApprove(),
				onCancel: () => props.onCancel(),
				onError: (err) =>
					emit(
						"error",
						err?.message && !/Expected an order id/i.test(err.message)
							? err.message
							: "PayPal couldn't take the payment. Try again or choose another way.",
					),
			})
			.render(holder.value);
		state.value = "ready";
	} catch (e) {
		// the script didn't load (blocked, offline): the parent falls back to PayPal's own page
		state.value = "off";
		emit("unavailable", e.message);
	}
});
</script>
