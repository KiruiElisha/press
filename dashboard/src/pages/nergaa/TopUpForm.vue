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
				<div class="grid grid-cols-1 gap-2 sm:grid-cols-3">
					<button
						v-for="m in methods"
						:key="m.key"
						@click="how = m.key"
						:class="[
							how === m.key
								? 'border-outline-gray-5 ring-1 ring-outline-gray-5'
								: 'border-outline-gray-2 hover:bg-surface-gray-1',
							'rounded-md border bg-surface-white px-3 py-2 text-left',
						]"
					>
						<div class="text-base font-medium text-ink-gray-9">
							{{ m.label }}
						</div>
						<div class="mt-0.5 text-sm text-ink-gray-5">{{ m.note }}</div>
					</button>
				</div>
			</div>
			<p v-else class="text-base text-ink-gray-7">
				No way to pay is set up yet. Please contact NERGAA Cloud's support.
			</p>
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
			<Button
				class="w-full"
				variant="solid"
				:label="waiting ? 'Waiting for the payment…' : `Add ${amountText}`"
				:loading="paying || waiting"
				:disabled="!picked || !validAmount || (picked.phone && !phone)"
				@click="pay"
			/>
		</template>
	</div>
</template>

<script setup>
import { Button, ErrorMessage, FormControl } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { call, errorText } from "./api";

// NERGAA Cloud's own top-up (M-PESA, card through IntaSend, PayPal) in place of Stripe and Razorpay.
const props = defineProps({ minimumAmount: { type: Number, default: null } });
const emit = defineEmits(["success"]);

const o = ref(null);
const amount = ref(null);
const how = ref(null);
const phone = ref("");
const paying = ref(false);
const waiting = ref(false);
const message = ref("");
const error = ref("");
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
const methods = computed(() => {
	const v = o.value;
	if (!v) return [];
	const g = v.gateways || [];
	const list = [];
	if (g.includes("M-PESA"))
		list.push({
			key: "mpesa",
			gateway: "M-PESA",
			label: "M-PESA",
			note: "A prompt on your phone",
			phone: true,
		});
	else if (v.intasend_mpesa)
		list.push({
			key: "mpesa",
			gateway: "IntaSend",
			method: "mpesa",
			label: "M-PESA",
			note: "A prompt on your phone",
			phone: true,
		});
	if (g.includes("IntaSend"))
		list.push({
			key: "card",
			gateway: "IntaSend",
			label: "Card",
			note: "Visa or Mastercard",
		});
	if (g.includes("PayPal"))
		list.push({
			key: "paypal",
			gateway: "PayPal",
			label: "PayPal",
			note: "PayPal account or card",
		});
	return list;
});
const picked = computed(() => methods.value.find((m) => m.key === how.value));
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
	call("options")
		.then((r) => {
			o.value = r;
			amount.value =
				Math.max(Number(r.min) || 0, Number(props.minimumAmount) || 0) || null;
			how.value = methods.value[0]?.key || null;
		})
		.catch((e) => (error.value = errorText(e)));
});
onBeforeUnmount(() => (stopped = true));

function pay() {
	const m = picked.value;
	if (!m) return;
	paying.value = true;
	error.value = "";
	message.value = "";
	call("start", {
		gateway: m.gateway,
		amount: Number(amount.value),
		method: m.method || null,
		phone: m.phone ? phone.value : null,
	})
		.then((r) => {
			const to = r.redirect_url || r.checkout_url || r.frame_url;
			if (to) {
				location.href = to;
				return;
			}
			message.value =
				r.message || "Check your phone and enter your M-PESA PIN.";
			watchTopup(r.name);
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (paying.value = false));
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
