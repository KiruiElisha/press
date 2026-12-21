// NERGAA Cloud's own server API (the nergaa_cloud app), published by Press as press.api.nergaa.<name>.
import { frappeRequest } from "frappe-ui";
import { reactive } from "vue";

export function call(method, params = {}) {
	return frappeRequest({ url: `press.api.nergaa.${method}`, params });
}

export function errorText(
	e,
	fallback = "Something went wrong. Please try again.",
) {
	const text =
		(e?.messages?.length ? e.messages.join(" ") : e?.message) || fallback;
	return String(text).replace(/<[^>]+>/g, "");
}

export const money = (n) =>
	Number(n || 0).toLocaleString(undefined, {
		minimumFractionDigits: 2,
		maximumFractionDigits: 2,
	});

// One request for the whole page; kept between visits so going back to the list is instant.
export const page = reactive({
	loaded: false,
	loading: false,
	error: null,
	servers: [],
	orders: [],
	accounts: [],
	pending: [],
	failed: [],
	options: null,
});

let inflight = null;
export function loadPage() {
	if (inflight) return inflight;
	page.loading = true;
	inflight = call("servers_page")
		.then((d) => {
			Object.assign(page, {
				servers: d.servers || [],
				orders: d.orders || [],
				accounts: d.accounts || [],
				pending: d.pending || [],
				failed: d.failed || [],
				options: d.options || page.options,
				loaded: true,
				error: null,
			});
		})
		.catch((e) => {
			page.error = errorText(e);
		})
		.finally(() => {
			page.loading = false;
			inflight = null;
		});
	return inflight;
}

// Regions and sizes change rarely: ask once per account (and region) per visit to the dashboard.
const cache = new Map();
export function cached(key, fn) {
	if (!cache.has(key)) {
		const p = fn().catch((e) => {
			cache.delete(key);
			throw e;
		});
		cache.set(key, p);
	}
	return cache.get(key);
}
export function forgetCache() {
	cache.clear();
}

export const kesText = (usd) => {
	const kes = page.options?.kes_per_usd;
	return kes ? `about KES ${Math.ceil(usd * kes).toLocaleString()}` : "";
};

export const HELP = {
	Hetzner:
		"Hetzner Console → your project → Security → API tokens → Generate API token (Read & Write).",
	Servercore:
		"Servercore control panel → Access → Service users → add a user with the member role in your project. The account ID is at the top right. Nairobi is region ke-1.",
	DigitalOcean:
		"DigitalOcean → API → Tokens → Generate New Token with read and write access.",
	Vultr:
		"Vultr → Account → API → Enable API and copy the key. If you limited API access by IP, allow Nergaa Cloud's.",
	Linode:
		"Akamai Cloud Manager → My Profile → API Tokens → Create a token with Linodes read and write.",
};

export function statusOf(s) {
	if (s.suspended) return "Suspended";
	return s.status;
}

export function statusTheme(status) {
	if (["Active", "Connected"].includes(status)) return "green";
	if (["Failed", "Suspended"].includes(status)) return "red";
	if (["Working", "Waiting", "Awaiting Payment"].includes(status))
		return "blue";
	return "gray";
}

// The ways to pay, in order: saved cards (one click), a new card (saved for next time), M-PESA, card once
// through IntaSend, PayPal (its own buttons, in the page), Paystack (its checkout page). `o` is call("options"), `cards` is call("saved_cards").
export function payMethods(o, cards = []) {
	if (!o) return [];
	const g = o.gateways || [];
	const list = [];
	if (g.includes("PayPal")) {
		for (const c of cards)
			list.push({
				key: `saved:${c.name}`,
				gateway: "PayPal",
				card: c.name,
				label: c.label,
				note:
					[
						c.expiry && `Expires ${c.expiry}`,
						c.automatic && "pays automatically",
					]
						.filter(Boolean)
						.join(" · ") || "Saved card",
			});
		if (o.paypal_client_id)
			list.push({
				key: "newcard",
				gateway: "PayPal",
				newCard: true,
				label: "New card",
				note: "Saved for one-click payments",
			});
	}
	if (g.includes("M-PESA"))
		list.push({
			key: "mpesa",
			gateway: "M-PESA",
			label: "M-PESA",
			note: "A prompt on your phone",
			phone: true,
		});
	else if (o.intasend_mpesa)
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
			label: "Card, once",
			note: "Visa or Mastercard, not saved",
		});
	if (g.includes("PayPal"))
		list.push({
			key: "paypal",
			gateway: "PayPal",
			label: "PayPal",
			note: "Pay in PayPal's window",
			buttons: !!o.paypal_client_id,
		});
	if (g.includes("Paystack"))
		list.push({
			key: "paystack",
			gateway: "Paystack",
			label: "Paystack",
			note: "Card, M-PESA or bank",
		});
	return list;
}

// The top-up options and the team's saved cards, in one go.
export function loadPayOptions() {
	return call("options").then((o) =>
		(o.gateways || []).includes("PayPal")
			? call("saved_cards")
					.then((cards) => ({ o, cards }))
					.catch(() => ({ o, cards: [] }))
			: { o, cards: [] },
	);
}

// Shilling amounts use ExchangeRate-API's open rates (Billing Settings → Update exchange rates daily), whose
// free terms ask for this credit wherever the rates show.
export const RATE_CREDIT = {
	text: "Rates by Exchange Rate API",
	url: "https://www.exchangerate-api.com",
};
