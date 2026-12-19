<template>
	<Dialog v-model="show" :options="{ title: 'Add Credit Balance' }">
		<template #body-content>
			<div
				v-if="showMessage"
				class="mb-5 inline-flex gap-1.5 text-base text-ink-gray-7"
			>
				<FeatherIcon class="h-4" name="info" />
				<span>
					Add credits to your account before changing the payment mode.
				</span>
			</div>
			<!-- NERGAA Cloud: its own top-up (M-PESA, card, PayPal) in place of Stripe and Razorpay -->
			<TopUpForm
				:minimumAmount="minimumAmount"
				@success="
					() => {
						show = false;
						emit('success');
					}
				"
			/>
		</template>
	</Dialog>
</template>
<script setup>
import TopUpForm from '../../pages/nergaa/TopUpForm.vue';
import { Dialog, FeatherIcon } from 'frappe-ui';

const props = defineProps({
	showMessage: {
		type: Boolean,
		default: false,
	},
	minimumAmount: {
		type: Number,
		default: null,
	},
	docName: {
		type: String,
		default: null,
	},
	type: {
		type: String,
		default: 'Prepaid Credits',
	},
});

const emit = defineEmits(['success']);
const show = defineModel();
</script>
