<template>
	<div class="space-y-2">
		<div v-if="state === 'loading'" class="text-base text-ink-gray-5">
			Loading the secure card form…
		</div>
		<div v-show="state === 'ready'" class="space-y-2">
			<div ref="nameEl" class="nergaa-card-field" />
			<div ref="numberEl" class="nergaa-card-field" />
			<div class="grid grid-cols-2 gap-2">
				<div ref="expiryEl" class="nergaa-card-field" />
				<div ref="cvvEl" class="nergaa-card-field" />
			</div>
			<p class="text-sm text-ink-gray-5">
				PayPal keeps the card. NERGAA Cloud never sees its number. It's saved
				for one-click payments next time.
			</p>
		</div>
	</div>
</template>

<script setup>
import { onMounted, ref } from "vue";
import { call } from "./api";

// PayPal's card fields, in the dashboard itself: the card is saved (PayPal Vault) and comes back as a
// saved card that card_pay charges. Same flow as the /topup page (card.py).
const props = defineProps({ clientId: { type: String, required: true } });
const emit = defineEmits(["unavailable"]);

const state = ref("loading");
const nameEl = ref(null);
const numberEl = ref(null);
const expiryEl = ref(null);
const cvvEl = ref(null);
let fields = null;
let started = null;
let waiting = null;

function sdk(clientId) {
	// its own namespace, so other PayPal buttons on the page (window.paypal) keep working
	if (window.paypalCards) return Promise.resolve(window.paypalCards);
	return new Promise((ok, fail) => {
		const s = document.createElement("script");
		s.src = `https://www.paypal.com/sdk/js?client-id=${encodeURIComponent(clientId)}&components=card-fields`;
		s.setAttribute("data-namespace", "paypalCards");
		s.onload = () => ok(window.paypalCards);
		s.onerror = () =>
			fail(
				new Error("PayPal didn't load. Check your connection and try again."),
			);
		document.head.appendChild(s);
	});
}

onMounted(async () => {
	try {
		const paypal = await sdk(props.clientId);
		fields = paypal.CardFields({
			createVaultSetupToken: async () =>
				(started = await call("card_start")).setup_token,
			onApprove: async (data) => {
				try {
					const saved = await call("card_saved", {
						method: started.name,
						setup_token: data.vaultSetupToken,
					});
					waiting?.ok(saved);
				} catch (e) {
					waiting?.fail(e);
				}
			},
			onError: (e) =>
				waiting?.fail(
					new Error(
						(e && e.message) ||
							"The card couldn't be saved. Please check it and try again.",
					),
				),
		});
		if (!fields.isEligible()) {
			fields = null;
			state.value = "off";
			emit(
				"unavailable",
				"Saving cards isn't switched on for NERGAA Cloud's PayPal account yet. Please pick another way to pay.",
			);
			return;
		}
		fields.NameField().render(nameEl.value);
		fields.NumberField().render(numberEl.value);
		fields.ExpiryField().render(expiryEl.value);
		fields.CVVField().render(cvvEl.value);
		state.value = "ready";
	} catch (e) {
		state.value = "off";
		emit("unavailable", e.message);
	}
});

// Saves the card typed in the fields; resolves with the saved card ({ name, label }).
function submit() {
	if (!fields)
		return Promise.reject(new Error("The card form isn't ready yet."));
	return new Promise((ok, fail) => {
		waiting = { ok, fail };
		fields
			.submit()
			.catch((e) =>
				fail(
					new Error(
						(e && e.message) || "Please check the card details and try again.",
					),
				),
			);
	}).finally(() => (waiting = null));
}

defineExpose({ submit, ready: () => state.value === "ready" });
</script>

<style scoped>
.nergaa-card-field {
	min-height: 2.75rem;
}
</style>
