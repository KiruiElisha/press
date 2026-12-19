<template>
	<Dialog
		:options="{ title: 'Add a cloud account', size: 'lg' }"
		v-model="open"
	>
		<template #body-content>
			<div class="space-y-4">
				<p class="text-base text-ink-gray-7">
					Make servers in your own account from here; your provider bills you
					for them. The key is checked, kept encrypted and never shown again.
					Nergaa Cloud only creates, powers and deletes the servers you order
					here.
				</p>
				<div>
					<div class="mb-1.5 text-xs text-ink-gray-5">Provider</div>
					<div class="grid grid-cols-2 gap-2 sm:grid-cols-3">
						<button
							v-for="p in providers"
							:key="p"
							@click="provider = p"
							:class="[
								provider === p
									? 'border-outline-gray-5 ring-1 ring-outline-gray-5'
									: 'border-outline-gray-2 hover:bg-surface-gray-1',
								'rounded-md border bg-surface-white px-3 py-2 text-left text-base font-medium text-ink-gray-9',
							]"
						>
							{{ p }}
						</button>
					</div>
				</div>
				<FormControl
					label="Name"
					:placeholder="`My ${provider}`"
					v-model="form.label"
				/>
				<template v-if="provider === 'Servercore'">
					<div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
						<FormControl label="Account ID" v-model="form.account_id" />
						<FormControl label="Project name" v-model="form.project" />
						<FormControl
							label="Service user"
							v-model="form.username"
							autocomplete="off"
						/>
						<FormControl
							label="Service user password"
							type="password"
							v-model="form.password"
							autocomplete="new-password"
						/>
					</div>
				</template>
				<FormControl
					v-else
					label="API token"
					type="password"
					v-model="form.token"
					autocomplete="off"
				/>
				<p class="text-sm text-ink-gray-5">{{ HELP[provider] }}</p>
				<ErrorMessage :message="error" />
			</div>
		</template>
		<template #actions>
			<Button
				class="w-full"
				variant="solid"
				:label="saving ? 'Checking the account…' : 'Check and add'"
				:loading="saving"
				:disabled="!ready"
				@click="save"
			/>
		</template>
	</Dialog>
</template>

<script setup>
import { Button, Dialog, ErrorMessage, FormControl } from "frappe-ui";
import { computed, reactive, ref, watch } from "vue";
import { toast } from "vue-sonner";
import { HELP, call, errorText, forgetCache, page } from "./api";

const emit = defineEmits(["close", "added"]);
const open = ref(true);
const providers = computed(
	() =>
		page.options?.providers || [
			"Hetzner",
			"Servercore",
			"DigitalOcean",
			"Vultr",
			"Linode",
		],
);
const provider = ref(providers.value[0]);
const form = reactive({
	label: "",
	token: "",
	username: "",
	password: "",
	account_id: "",
	project: "",
});
const saving = ref(false);
const error = ref("");

const ready = computed(() =>
	provider.value === "Servercore"
		? form.username && form.password && form.account_id && form.project
		: form.token,
);

watch(open, (v) => {
	if (!v) setTimeout(() => emit("close"), 200);
});

function save() {
	saving.value = true;
	error.value = "";
	call("cloud_account_add", { provider: provider.value, ...form })
		.then((r) => {
			forgetCache();
			toast.success(`${r.label} is connected.`);
			emit("added", r);
			open.value = false;
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(() => (saving.value = false));
}
</script>
