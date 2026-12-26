// Shared bits for the NERGAA Admin pages (System Managers only; the server checks the role on every call).
import { dayjsLocal } from '@/utils/dayjs'

export { call, errorText, money } from '../api'

export function ago(dt) {
	return dt ? dayjsLocal(dt).fromNow() : 'never'
}

export function day(d) {
	return d ? dayjsLocal(d).format('D MMM YYYY') : ''
}

// Badge themes by status, so the same word has the same colour on every page.
const THEMES = {
	green: ['Replicating', 'Online', 'Paid', 'Completed', 'On', 'Active', 'Done'],
	orange: [
		'Seeding',
		'Onboarding',
		'Paused',
		'Unpaid',
		'Pending',
		'Starting',
		'Catching up',
		'Queued',
		'Running',
		'Retrying',
		'Warning',
		'Adding',
	],
	red: [
		'Degraded',
		'Failing Over',
		'Failed Over',
		'Offline',
		'Overdue',
		'Failed',
		'Error',
		'Critical',
	],
}
export function theme(status) {
	for (const [t, list] of Object.entries(THEMES))
		if (list.includes(status)) return t
	return 'gray'
}

export function lagText(seconds) {
	const s = Number(seconds || 0)
	if (s < 60) return `${s}s`
	if (s < 3600) return `${Math.round(s / 60)} min`
	return `${(s / 3600).toFixed(1)} h`
}

// A record's value as people read it.
export function show(value, type) {
	if (type === 'Check') return Number(value) ? 'Yes' : 'No'
	if (value === null || value === undefined || value === '') return '—'
	if (type === 'Datetime') return ago(value)
	return String(value)
}

// Whether a field applies, from the conditions the server sends as data (admin_control.conditions).
export function visible(when, values) {
	return (when || []).every((c) => {
		const v = values[c.field]
		const met = c.in ? c.in.includes(String(v ?? '')) : Boolean(v) && v !== '0'
		return c.not ? !met : met
	})
}
