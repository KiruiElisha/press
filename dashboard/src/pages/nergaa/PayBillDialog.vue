<template>
	<Dialog
		:options="{ title: `Pay ${money(order.total)} USD`, size: 'md' }"
		v-model="open"
	>
		<template #body-content>
			<div class="space-y-4">
				<p class="text-base text-ink-gray-7">
					The first bill for your {{ order.role }} server ({{
						order.size_label
					}}). The server is made as soon as the payment arrives.
					<span v-if="kesText(order.total)">
						With M-PESA it's {{ kesText(order.total) }}.
					</span>
				</p>
				<div v-if="loadingMethods" class="text-base text-ink-gray-5">
					Loading…
				</div>
				<template v-else-if="methods.length">
					<div class="grid grid-cols-1 gap-2 sm:grid-cols-3">
						<button
							v-for="m in methods"
							:key="m.key"
							@click="how = m.key"
							:class="[
								how === m.key
									? 'border-outline-gray-5 ring-1 ring-outline-gray-5'
									: 'border-outline-gray-2 hover:bg-surface-gray-1',
								'rounded-md border bg-surface-white px-3 py-2 text-left text-base font-medium text-ink-gray-9',
							]"
						>
							{{ m.label }}
						</button>
					</div>
					<FormControl
						v-if="picked?.phone"
						label="M-PESA phone number"
						type="tel"
						placeholder="07XX XXX XXX"
						v-model="phone"
					/>
				</template>
				<p v-else class="text-base text-ink-gray-7">
					No way to pay is set up yet. Ask Nergaa Cloud's support.
				</p>
				<p v-if="message" class="text-base text-ink-gray-7">{{ message }}</p>
				<ErrorMessage :message="error" />
			</div>
		</template>
		<template #actions>
			<Button
				class="w-full"
				variant="solid"
				:label="waiting ? 'Waiting for the payment…' : 'Pay now'"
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
import { call, errorText, kesText, money } from "./api";

const props = defineProps({ order: { type: Object, required: true } });
const emit = defineEmits(["close", "paid"]);

const open = ref(true);
const methods = ref([]);
const loadingMethods = ref(true);
const how = ref(null);
const phone = ref("");
const paying = ref(false);
const waiting = ref(false);
const message = ref("");
const error = ref("");
let stopped = false;

const picked = computed(() => methods.value.find((m) => m.key === how.value));

onMounted(() => {
	call("options")
		.then((o) => {
			const g = o.gateways || [];
			const list = [];
			if (g.includes("M-PESA"))
				list.push({
					key: "mpesa",
					gateway: "M-PESA",
					label: "M-PESA",
					phone: true,
				});
			else if (o.intasend_mpesa)
				list.push({
					key: "mpesa",
					gateway: "IntaSend",
					method: "mpesa",
					label: "M-PESA",
					phone: true,
				});
			if (g.includes("IntaSend"))
				list.push({ key: "card", gateway: "IntaSend", label: "Card" });
			if (g.includes("PayPal"))
				list.push({ key: "paypal", gateway: "PayPal", label: "PayPal" });
			methods.value = list;
			how.value = list[0]?.key || null;
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (loadingMethods.value = false));
});
onBeforeUnmount(() => (stopped = true));
watch(open, (v) => {
	if (!v) setTimeout(() => emit("close"), 200);
});

function pay() {
	const m = picked.value;
	if (!m) return;
	paying.value = true;
	error.value = "";
	call("pay_bill", {
		bill: props.order.bill,
		gateway: m.gateway,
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
						"Still waiting for the payment. The servers page updates when it arrives.";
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
