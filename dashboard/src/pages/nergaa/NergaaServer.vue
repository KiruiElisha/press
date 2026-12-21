<template>
	<div class="flex h-full flex-col">
		<Header :sticky="true">
			<Breadcrumbs
				:items="[
					{ label: 'Servers', route: '/servers' },
					{ label: 'NERGAA Servers', route: '/nergaa-servers' },
					{ label: name, route: `/nergaa-servers/${name}` },
				]"
			/>
			<div v-if="server" class="flex items-center gap-2">
				<Button
					v-if="server.press_server && server.status === 'Active'"
					label="Open server"
					@click="router.push(`/servers/${server.press_server}`)"
				/>
				<Button
					v-if="server.press_server && server.status === 'Active'"
					variant="solid"
					label="Set up apps"
					@click="router.push(`/servers/${server.press_server}/groups/new`)"
				/>
			</div>
		</Header>

		<div class="mx-auto w-full max-w-3xl space-y-5 p-5">
			<div v-if="!server" class="text-base text-ink-gray-5">
				{{ error || "Loading…" }}
			</div>

			<template v-else>
				<!-- What the server is -->
				<div class="flex flex-wrap items-start justify-between gap-3">
					<div class="min-w-0">
						<div class="flex items-center gap-2">
							<h1 class="text-xl font-semibold text-ink-gray-9">
								{{ server.name }}
							</h1>
							<Badge
								:label="server.status"
								:theme="statusTheme(server.status)"
							/>
						</div>
						<div class="mt-1 text-base text-ink-gray-5">
							{{
								[server.public_ip, roleText, server.os_info]
									.filter(Boolean)
									.join(" · ")
							}}
						</div>
					</div>
					<div v-if="moving" class="text-right">
						<div class="text-base font-medium text-ink-gray-9">
							{{ done }} of {{ server.steps.length }} steps
						</div>
						<div
							class="mt-1.5 h-1 w-40 overflow-hidden rounded bg-surface-gray-3"
						>
							<div
								class="h-full rounded bg-surface-gray-7 transition-all"
								:style="{ width: `${pct}%` }"
							/>
						</div>
					</div>
				</div>

				<!-- Why it stopped, and trying again -->
				<div
					v-if="server.status === 'Failed'"
					class="space-y-3 rounded-md border border-outline-red-2 bg-surface-red-1 px-4 py-3"
				>
					<div class="flex items-start gap-2">
						<lucide-circle-alert
							class="mt-0.5 h-4 w-4 shrink-0 text-ink-red-4"
						/>
						<div class="text-base text-ink-gray-8">
							{{ server.error || "The setup stopped." }}
						</div>
					</div>
					<div class="flex flex-wrap items-end gap-2">
						<FormControl
							v-if="server.needs_password"
							class="w-64"
							type="password"
							:label="`New password for ${server.ssh_user || 'root'}`"
							v-model="password"
							autocomplete="off"
						/>
						<Button
							variant="solid"
							label="Try again"
							:loading="retrying"
							@click="retry"
						/>
					</div>
					<ErrorMessage :message="retryError" />
				</div>

				<!-- Each step -->
				<div class="rounded-md border border-outline-gray-2">
					<div
						v-for="(s, i) in server.steps"
						:key="s.label"
						:class="[
							'flex items-start gap-3 px-4 py-3',
							i && 'border-t border-outline-gray-1',
						]"
					>
						<div class="mt-0.5 shrink-0">
							<lucide-circle-check
								v-if="['done', 'skipped'].includes(s.state)"
								class="h-4 w-4 text-ink-green-3"
							/>
							<lucide-loader-circle
								v-else-if="s.state === 'running'"
								class="h-4 w-4 animate-spin text-ink-blue-3"
							/>
							<lucide-clock
								v-else-if="s.state === 'waiting'"
								class="h-4 w-4 text-ink-amber-3"
							/>
							<lucide-circle-x
								v-else-if="s.state === 'failed'"
								class="h-4 w-4 text-ink-red-4"
							/>
							<lucide-circle v-else class="h-4 w-4 text-ink-gray-4" />
						</div>
						<div class="min-w-0 flex-1">
							<div
								:class="[
									'text-base',
									s.state ? 'text-ink-gray-9' : 'text-ink-gray-5',
									s.state === 'running' && 'font-medium',
								]"
							>
								{{ s.label }}
							</div>
							<div
								v-if="s.note"
								:class="[
									'mt-0.5 break-words text-sm',
									s.state === 'failed' ? 'text-ink-red-4' : 'text-ink-gray-5',
								]"
							>
								{{ s.state === "skipped" ? "Not needed" : s.note }}
							</div>
						</div>
					</div>
				</div>

				<p v-if="moving" class="text-sm text-ink-gray-5">
					This page updates by itself. You can leave it: the setup carries on,
					and NERGAA Servers shows how far it got.
				</p>
			</template>
		</div>
	</div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";
import {
	Badge,
	Breadcrumbs,
	Button,
	ErrorMessage,
	FormControl,
} from "frappe-ui";
import Header from "@/components/Header.vue";
import { call, errorText, loadPage, statusTheme } from "./api";

const props = defineProps({ name: { type: String, required: true } });
const router = useRouter();

const server = ref(null);
const error = ref("");
const password = ref("");
const retrying = ref(false);
const retryError = ref("");
let timer = null;

const moving = computed(() =>
	["Working", "Waiting"].includes(server.value?.status),
);
const done = computed(
	() =>
		server.value?.steps.filter((s) => ["done", "skipped"].includes(s.state))
			.length || 0,
);
const pct = computed(() =>
	server.value?.steps.length
		? Math.round((100 * done.value) / server.value.steps.length)
		: 0,
);
const roleText = computed(() =>
	server.value?.role === "database" ? "Database server" : "App server",
);

function load() {
	return call("own_server_steps", { name: props.name })
		.then((r) => {
			server.value = r;
			error.value = "";
		})
		.catch((e) => (error.value = errorText(e)))
		.finally(schedule);
}
function schedule() {
	clearTimeout(timer);
	// every few seconds while it's being set up; nothing to watch otherwise
	if (!server.value || moving.value)
		timer = setTimeout(load, server.value ? 4000 : 10000);
}
function retry() {
	retrying.value = true;
	retryError.value = "";
	call("own_server_retry", { name: props.name, password: password.value })
		.then(() => {
			password.value = "";
			loadPage();
			return load();
		})
		.catch((e) => (retryError.value = errorText(e)))
		.finally(() => (retrying.value = false));
}

watch(
	() => props.name,
	() => {
		server.value = null;
		load();
	},
);
onMounted(load);
onBeforeUnmount(() => clearTimeout(timer));
</script>
