<template>
	<div>
		<label
			v-if="field.type === 'Check'"
			class="flex items-start gap-2 text-base text-ink-gray-8"
		>
			<input
				type="checkbox"
				class="mt-0.5 rounded border-outline-gray-4"
				:checked="Boolean(Number(modelValue || 0))"
				@change="$emit('update:modelValue', $event.target.checked ? 1 : 0)"
			/>
			{{ field.label }}
		</label>
		<template v-else>
			<label :for="id" class="mb-1.5 block text-xs text-ink-gray-5">
				{{ field.label }}
				<span v-if="field.required" class="text-ink-red-4"> *</span>
				<span v-if="isSet" class="ml-1 text-ink-green-3">saved</span>
			</label>
			<select
				v-if="field.type === 'Select' || field.choices"
				:id="id"
				:class="input"
				:value="modelValue ?? ''"
				@focus="field.choices && find('')"
				@change="$emit('update:modelValue', $event.target.value)"
			>
				<option v-for="o in selectOptions" :key="o.value" :value="o.value">
					{{ o.label || '—' }}
				</option>
			</select>
			<textarea
				v-else-if="['Small Text', 'Text', 'Long Text', 'Code'].includes(field.type)"
				:id="id"
				rows="3"
				:class="input"
				:value="modelValue ?? ''"
				@input="$emit('update:modelValue', $event.target.value)"
			/>
			<input
				v-else
				:id="id"
				:class="input"
				:type="inputType"
				:step="field.type === 'Int' ? 1 : 'any'"
				:list="field.type === 'Link' ? `${id}-list` : undefined"
				:value="modelValue ?? ''"
				:autocomplete="field.type === 'Password' ? 'new-password' : 'off'"
				:placeholder="
					isSet ? 'Leave empty to keep it' : ''
				"
				@focus="field.type === 'Link' && find($event.target.value)"
				@input="typed"
			/>
			<datalist v-if="field.type === 'Link'" :id="`${id}-list`">
				<option v-for="o in found" :key="o.value" :value="o.value">
					{{ o.label }}
				</option>
			</datalist>
		</template>
		<div v-if="helpText" class="mt-1 text-xs text-ink-gray-5">
			{{ helpText }}
		</div>
		<div v-if="problem" class="mt-1 text-xs text-ink-red-4">{{ problem }}</div>
	</div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, useId } from 'vue'
import { call, errorText } from './admin'

const props = defineProps({
	resource: { type: String, required: true },
	field: { type: Object, required: true },
	values: { type: Object, required: true },
	modelValue: { type: [String, Number], default: null },
	isSet: Boolean,
})
const emit = defineEmits(['update:modelValue'])

const id = useId()
const found = ref([])
const problem = ref('')
const input =
	'w-full rounded border border-outline-gray-2 bg-surface-white px-2 py-1.5 text-base text-ink-gray-8 focus:border-outline-gray-4 focus:ring-0'

const inputType = computed(
	() =>
		({
			Password: 'password',
			Date: 'date',
			Int: 'number',
			Float: 'number',
			Currency: 'number',
			Percent: 'number',
		})[props.field.type] || 'text',
)
const helpText = computed(() =>
	String(props.field.help || '').replace(
		/<\/?(a|b|br|code|em|i|p|strong)\b[^>]*>/g,
		'',
	),
)
const selectOptions = computed(() => {
	if (!props.field.choices)
		return String(props.field.options || '')
			.split('\n')
			.map((o) => ({ value: o, label: o }))
	const list = [{ value: '', label: '' }, ...found.value]
	if (
		props.modelValue &&
		!found.value.some((o) => o.value === props.modelValue)
	)
		list.push({ value: props.modelValue, label: props.modelValue })
	return list
})

async function find(txt) {
	try {
		// passwords being typed have no business in a search request
		const { role, cloud_account, region } = props.values
		found.value = await call('admin_options', {
			resource: props.resource,
			field: props.field.name,
			txt,
			values: JSON.stringify({ role, cloud_account, region }),
		})
		problem.value = ''
	} catch (e) {
		problem.value = errorText(e)
	}
}

let timer
function typed(event) {
	emit('update:modelValue', event.target.value)
	if (props.field.type !== 'Link') return
	clearTimeout(timer)
	timer = setTimeout(() => find(event.target.value), 250)
}
onBeforeUnmount(() => clearTimeout(timer))
</script>
