<template>
	<Dialog
		:options="{ title: `Pay ${money(order.total)} USD`, size: 'md' }"
		v-model="open"
	>
		<template #body-content>
			<div class="space-y-4">
				<p class="text-base text-ink-gray-7">
					<template v-if="order.kind === 'bill'">
						Pay {{ order.title || order.bill }}.
					</template>
					<template v-else>
						The first bill for your {{ order.role }} server ({{
							order.size_label
						}}). The server is made as soon as the payment arrives.
					</template>
					<span v-if="kesLabel">
						With M-PESA it's {{ kesLabel }}.
					</span>
				</p>
				<RateCredit v-if="kesLabel" />
				<div v-if="loadingMethods" class="text-base text-ink-gray-5">
					Loading…
				</div>
				<template v-else-if="methods.length">
					<PayMethodList
						:methods="methods"
						:model-value="how"
						@update:model-value="choose"
					/>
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
				</template>
				<p v-else class="text-base text-ink-gray-7">
					No way to pay is set up yet. Ask NERGAA Cloud's support.
				</p>
				<p v-if="message" class="text-base text-ink-gray-7">{{ message }}</p>
				<ErrorMessage :message="error" />
			</div>
		</template>
		<template #actions>
			<PayPalButtons
				v-if="picked?.buttons && !paypalOff && !waiting"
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
				:disabled="!picked || (picked.phone && !phone)"
				@click="pay"
			/>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog, ErrorMessage, FormControl } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import {
	call,
	errorText,
	loadPayOptions,
	money,
	payMethods,
} from "./api";
import NewCardFields from "./NewCardFields.vue";
import PayMethodList from "./PayMethodList.vue";
import PayPalButtons from "./PayPalButtons.vue";
import RateCredit from "./RateCredit.vue";

const props = defineProps({ order: { type: Object, required: true } });
const emit = defineEmits(["close", "paid"]);

const open = ref(true);
const o = ref(null);
const cards = ref([]);
const newCardOff = ref(false);
const loadingMethods = ref(true);
const how = ref(null);
const phone = ref("");
const paying = ref(false);
const waiting = ref(false);
const message = ref("");
const error = ref("");
const newCard = ref(null);
let stopped = false;

const methods = computed(() =>
	payMethods(o.value, cards.value).filter(
		(m) => !(m.newCard && newCardOff.value),
	),
);
const kesLabel = computed(() => {
	const rate = o.value?.kes_per_usd;
	const usd = props.order.total;
	return rate ? `about KES ${Math.ceil(usd * rate).toLocaleString()}` : "";
});
const picked = computed(() => methods.value.find((m) => m.key === how.value));
const buttonLabel = computed(() => {
	if (waiting.value) return "Waiting for the payment…";
	if (picked.value?.card) return `Pay with ${picked.value.label}`;
	if (picked.value?.newCard) return "Save card and pay";
	return "Pay now";
});

onMounted(() => {
	loadPayOptions()
		.then((r) => {
			o.value = r.o;
			cards.value = r.cards;
			how.value = methods.value[0]?.key || null; // a saved card first: one click
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (loadingMethods.value = false));
});
onBeforeUnmount(() => (stopped = true));
watch(open, (v) => {
	if (!v) setTimeout(() => emit("close"), 200);
});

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
		const r = await call("pay_bill", {
			bill: props.order.bill,
			gateway: "PayPal",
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
		done(s);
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
			done(await call("card_pay", { card, bill: props.order.bill }));
			return;
		}
		const r = await call("pay_bill", {
			bill: props.order.bill,
			gateway: m.gateway,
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

function done(s) {
	if (s.status === "Completed") {
		open.value = false;
		emit("paid");
		return;
	}
	if (["Failed", "Cancelled"].includes(s.status)) {
		error.value =
			s.error || "The card was refused. Please try another way to pay.";
		return;
	}
	watchTopup(s.name);
}

function watchTopup(topup) {
	waiting.value = true;
	let tries = 0;
	const tick = () => {
		if (stopped) return;
		call("status", { name: topup })
			.then((s) => {
				if (s.status === "Completed") {
					waiting.value = false;
					open.value = false;
					emit("paid");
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
						"Still waiting for the payment. This page updates when it arrives.";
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
