<template>
	<div class="space-y-4">
		<div v-if="!o" class="text-base text-ink-gray-5">
			{{ error || "Loading…" }}
		</div>
		<template v-else>
			<FormControl
				:label="`Amount (${o.currency})`"
				type="number"
				:min="min"
				:max="o.max"
				v-model="amount"
			/>
			<div v-if="methods.length">
				<div class="mb-1.5 text-xs text-ink-gray-5">Pay with</div>
				<PayMethodList
					:methods="methods"
					:model-value="how"
					@update:model-value="choose"
				/>
			</div>
			<p v-else class="text-base text-ink-gray-7">
				No way to pay is set up yet. Please contact NERGAA Cloud's support.
			</p>
			<NewCardFields
				v-if="picked?.newCard"
				ref="newCard"
				:client-id="o.paypal_client_id"
				@unavailable="cardOff"
			/>
			<FormControl
				v-if="picked?.phone"
				label="M-PESA phone number"
				type="tel"
				placeholder="07XX XXX XXX"
				v-model="phone"
			/>
			<div
				v-if="charge"
				class="flex items-baseline justify-between rounded-md bg-surface-gray-1 px-3 py-2 text-base"
			>
				<span class="text-ink-gray-7">You pay</span>
				<span class="font-medium text-ink-gray-9">{{ charge }}</span>
			</div>
			<p v-if="message" class="text-base text-ink-gray-7">{{ message }}</p>
			<ErrorMessage :message="error" />
			<PayPalButtons
				v-if="picked?.buttons && !paypalOff && validAmount && !waiting"
				:key="`pp-${amount}`"
				:client-id="o.paypal_client_id"
				currency="USD"
				:create-order="paypalOrder"
				:on-approve="paypalApproved"
				:on-cancel="paypalCancelled"
				@error="paypalError"
				@unavailable="paypalOff = true"
			/>
			<Button
				v-else
				class="w-full"
				variant="solid"
				:label="buttonLabel"
				:loading="paying || waiting"
				:disabled="!picked || !validAmount || (picked.phone && !phone)"
				@click="pay"
			/>
			<RateCredit v-if="charge && /KES/.test(charge)" />
		</template>
	</div>
</template>

<script setup>
import { Button, ErrorMessage, FormControl } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { call, errorText, loadPayOptions, payMethods } from "./api";
import NewCardFields from "./NewCardFields.vue";
import PayMethodList from "./PayMethodList.vue";
import PayPalButtons from "./PayPalButtons.vue";
import RateCredit from "./RateCredit.vue";

// NERGAA Cloud's own top-up in place of Stripe and Razorpay: a saved card in one click, a new card
// (saved for next time), M-PESA, a card once through IntaSend, or PayPal.
const props = defineProps({ minimumAmount: { type: Number, default: null } });
const emit = defineEmits(["success"]);

const o = ref(null);
const cards = ref([]);
const newCardOff = ref(false);
const amount = ref(null);
const how = ref(null);
const phone = ref("");
const paying = ref(false);
const waiting = ref(false);
const message = ref("");
const error = ref("");
const newCard = ref(null);
let stopped = false;

const min = computed(() =>
	Math.max(Number(o.value?.min) || 0, Number(props.minimumAmount) || 0),
);
const validAmount = computed(() => {
	const a = Number(amount.value);
	return a > 0 && a >= min.value && (!o.value?.max || a <= Number(o.value.max));
});
const amountText = computed(() =>
	validAmount.value
		? `${Number(amount.value).toFixed(2)} ${o.value.currency}`
		: "credit",
);
const methods = computed(() =>
	payMethods(o.value, cards.value).filter(
		(m) => !(m.newCard && newCardOff.value),
	),
);
const picked = computed(() => methods.value.find((m) => m.key === how.value));
const buttonLabel = computed(() => {
	if (waiting.value) return "Waiting for the payment…";
	if (picked.value?.card)
		return `Pay ${amountText.value} with ${picked.value.label}`;
	if (picked.value?.newCard) return `Save card and add ${amountText.value}`;
	return `Add ${amountText.value}`;
});
// what the gateway charges, worked out the same way as the server's quote (credits.quote)
const charge = computed(() => {
	if (!validAmount.value || !picked.value) return "";
	const v = o.value;
	const pay = v.quotes?.[picked.value.gateway];
	const a = Number(amount.value);
	const rate = Number(v.kes_per_usd) || 0;
	if (!pay || pay === v.currency) return "";
	if (v.currency === "USD" && pay === "KES" && rate)
		return `KES ${Math.ceil(a * rate).toLocaleString()}`;
	if (v.currency === "KES" && pay === "USD" && rate)
		return `USD ${(Math.ceil((a / rate) * 100) / 100).toFixed(2)}`;
	return "";
});

onMounted(() => {
	loadPayOptions()
		.then((r) => {
			o.value = r.o;
			cards.value = r.cards;
			amount.value =
				Math.max(Number(r.o.min) || 0, Number(props.minimumAmount) || 0) ||
				null;
			how.value = methods.value[0]?.key || null; // a saved card first: one click
		})
		.catch((e) => (error.value = errorText(e)));
});
onBeforeUnmount(() => (stopped = true));

function choose(key) {
	how.value = key;
	error.value = "";
	message.value = "";
}

function cardOff(why) {
	newCardOff.value = true;
	how.value = methods.value[0]?.key || null;
	error.value = why;
}

// PayPal's own buttons: the order is made when the customer presses one, paid in PayPal's window,
// then the server captures it and credits the account. Nothing the browser says is trusted beyond "please check".
let paypalTopup = null;
const paypalOff = ref(false); // its script didn't load: pay on PayPal's page instead

async function paypalOrder() {
	error.value = "";
	message.value = "";
	try {
		const r = await call("start", {
			gateway: "PayPal",
			amount: Number(amount.value),
		});
		paypalTopup = r.name;
		return r.order_id;
	} catch (e) {
		error.value = errorText(e);
		throw e;
	}
}

async function paypalApproved() {
	if (!paypalTopup) return;
	waiting.value = true;
	try {
		const s = await call("confirm", { name: paypalTopup });
		waiting.value = false;
		finish(s);
	} catch (e) {
		waiting.value = false;
		watchTopup(paypalTopup);
	}
}

async function paypalCancelled() {
	const name = paypalTopup;
	paypalTopup = null;
	if (name) await call("cancel", { name }).catch(() => {});
	message.value = "PayPal was closed before paying. Nothing was charged.";
}

function paypalError(why) {
	error.value = why;
}

async function pay() {
	const m = picked.value;
	if (!m || paying.value || waiting.value) return;
	paying.value = true;
	error.value = "";
	message.value = "";
	try {
		if (m.card || m.newCard) {
			let card = m.card;
			if (m.newCard) {
				card = (await newCard.value.submit()).name;
				cards.value = await call("saved_cards").catch(() => cards.value);
				how.value = `saved:${card}`;
			}
			finish(await call("card_pay", { card, amount: Number(amount.value) }));
			return;
		}
		const r = await call("start", {
			gateway: m.gateway,
			amount: Number(amount.value),
			method: m.method || null,
			phone: m.phone ? phone.value : null,
		});
		const to = r.redirect_url || r.checkout_url || r.frame_url;
		if (to) {
			location.href = to;
			return;
		}
		message.value = r.message || "Check your phone and enter your M-PESA PIN.";
		watchTopup(r.name);
	} catch (e) {
		error.value = errorText(e);
	} finally {
		paying.value = false;
	}
}

// A saved card's charge usually finishes before card_pay answers.
function finish(s) {
	if (s.status === "Completed") return emit("success", s);
	if (["Failed", "Cancelled"].includes(s.status)) {
		error.value =
			s.error || "The card was refused. Please try another way to pay.";
		return;
	}
	watchTopup(s.name);
}

function watchTopup(name) {
	waiting.value = true;
	let tries = 0;
	const tick = () => {
		if (stopped) return;
		call("status", { name })
			.then((s) => {
				if (s.status === "Completed") {
					waiting.value = false;
					emit("success", s);
					return;
				}
				if (["Failed", "Cancelled"].includes(s.status)) {
					waiting.value = false;
					error.value = s.error || "The payment didn't go through.";
					return;
				}
				if (++tries < 45) setTimeout(tick, 4000);
				else {
					waiting.value = false;
					message.value =
						"Still waiting for the payment. Your balance updates when it arrives.";
				}
			})
			.catch((e) => {
				waiting.value = false;
				error.value = errorText(e);
			});
	};
	tick();
}
</script>
