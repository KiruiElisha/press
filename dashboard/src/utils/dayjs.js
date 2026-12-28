import dayjs from 'dayjs/esm'
import duration from 'dayjs/esm/plugin/duration'
import isToday from 'dayjs/esm/plugin/isToday'
import localizedFormat from 'dayjs/esm/plugin/localizedFormat'
import relativeTime from 'dayjs/esm/plugin/relativeTime'
import timezone from 'dayjs/esm/plugin/timezone'
import updateLocale from 'dayjs/esm/plugin/updateLocale'
import utc from 'dayjs/esm/plugin/utc'
import advancedFormat from 'dayjs/plugin/advancedFormat'

dayjs.extend(updateLocale)
dayjs.extend(relativeTime)
dayjs.extend(localizedFormat)
dayjs.extend(isToday)
dayjs.extend(duration)
dayjs.extend(utc)
dayjs.extend(timezone)
dayjs.extend(advancedFormat)

// The server stores datetimes in its own timezone and sends it with the page
export function serverTimezone() {
	return window.system_timezone || 'Asia/Calcutta'
}

export function dayjsLocal(dateTimeString) {
	return dayjs.tz(dateTimeString, serverTimezone()).tz(dayjs.tz.guess())
}

export function dayjsServer(dateTimeString) {
	return dayjs(dateTimeString).tz(serverTimezone())
}

// Times of day (HH:mm) with no date of their own. Anchoring them to today keeps
// the offset right for timezones that observe DST.
export function timeLocal(serverTime) {
	return convertTimeOfDay(serverTime, serverTimezone(), dayjs.tz.guess())
}

export function timeServer(localTime) {
	return convertTimeOfDay(localTime, dayjs.tz.guess(), serverTimezone())
}

function convertTimeOfDay(time, from, to) {
	const today = dayjs().format('YYYY-MM-DD')
	return dayjs.tz(`${today} ${time}`, from).tz(to).format('HH:mm')
}

export function dayjsFloorToMinutes(d, interval) {
	const minutes = d.minute()
	const floored = Math.floor(minutes / interval) * interval

	return d.minute(floored).second(0).millisecond(0)
}

export default dayjs
