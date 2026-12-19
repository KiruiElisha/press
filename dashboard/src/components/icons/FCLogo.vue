<template>
	<!-- NERGAA Cloud's mark (the cloud and its nodes); the same drawing as nergaa_cloud's nergaa-cloud-icon.svg -->
	<svg
		viewBox="101 84 330 330"
		width="118"
		height="118"
		fill="none"
		xmlns="http://www.w3.org/2000/svg"
		role="img"
		aria-label="NERGAA Cloud"
	>
		<defs>
			<linearGradient
				:id="gid"
				gradientUnits="userSpaceOnUse"
				x1="10"
				y1="20"
				x2="110"
				y2="100"
			>
				<stop offset="0" stop-color="#6366F1" />
				<stop offset="1" stop-color="#06B6D4" />
			</linearGradient>
		</defs>
		<g transform="translate(76 76) scale(3)">
			<g transform="translate(60 60) scale(1.12) translate(-58 -56)">
				<g opacity="0.35" transform="translate(4 -10)" :fill="`url(#${gid})`">
					<circle cx="44" cy="66" r="18" />
					<circle cx="66" cy="54" r="24" />
					<circle cx="88" cy="68" r="16" />
					<rect x="44" y="60" width="44" height="24" />
				</g>
				<g transform="translate(-12 4)" :fill="`url(#${gid})`">
					<circle cx="44" cy="66" r="18" />
					<circle cx="66" cy="54" r="24" />
					<circle cx="88" cy="68" r="16" />
					<rect x="44" y="60" width="44" height="24" />
				</g>
				<g stroke="#FFFFFF" stroke-width="3.5" stroke-linecap="round">
					<line x1="53" y1="70" x2="35" y2="78" />
					<line x1="53" y1="70" x2="71" y2="78" />
					<line x1="53" y1="70" x2="53" y2="52" />
				</g>
				<g fill="#FFFFFF">
					<circle cx="35" cy="78" r="5" />
					<circle cx="71" cy="78" r="5" />
					<circle cx="53" cy="52" r="5" />
					<circle cx="53" cy="70" r="7" />
				</g>
			</g>
		</g>
	</svg>
</template>

<script setup>
import { useId } from 'vue'

// one gradient per copy: the sidebar draws two (one hidden on wide screens), and a gradient inside a
// hidden copy draws nothing
const gid = `nergaa-cloud-mark-${useId()}`
</script>
