# Copyright (c) 2026, Frappe and contributors
# For license information, please see license.txt
"""Builds the updates of a Release Group before anyone deploys them.

A deploy that asks for exactly the same contents takes the finished image instead of building one.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

import frappe

from press.agent import Agent
from press.press.doctype.deploy_candidate.utils import is_suspended
from press.press.doctype.release_group.release_group import can_run_patch_build
from press.utils import log_error
from press.utils.user import as_administrator

if TYPE_CHECKING:
	from press.press.doctype.deploy_candidate.deploy_candidate import DeployCandidate
	from press.press.doctype.deploy_candidate_build.deploy_candidate_build import DeployCandidateBuild
	from press.press.doctype.release_group.release_group import ReleaseGroup

RUNNING = ("Pending", "Preparing", "Running")
# Each patch adds layers to the image, so a full build has to start over from time to time
MAX_PATCH_BUILDS_IN_A_ROW = 10
# A build that takes longer is likely stuck, and the deploy should not wait for it
LONGEST_WAIT = timedelta(hours=1)
IMAGE_FIELDS = (
	"docker_image",
	"docker_image_id",
	"docker_image_repository",
	"docker_image_tag",
	"build_server",
	"platform",
	"patch_build",
)
CONFIG_FIELDS = (
	"gunicorn_threads_per_worker",
	"is_redisearch_enabled",
	"merge_all_rq_queues",
	"merge_default_and_short_rq_queues",
	"redis_cache_size",
	"use_rq_workerpool",
)


def build_updates_ahead():
	"""Start a build for each opted-in Release Group that has updates without an image"""
	if is_suspended():
		return
	for group in frappe.get_all("Release Group", {"enabled": 1, "build_updates_ahead": 1}, pluck="name"):
		try:
			build_group_ahead(frappe.get_doc("Release Group", group))
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			log_error("Build Ahead Error", reference_doctype="Release Group", reference_name=group)


def build_group_ahead(group: ReleaseGroup) -> DeployCandidateBuild | None:
	if not can_build_ahead(group) or get_build_of_all_updates(group):
		return None
	candidate = group.create_deploy_candidate(validate_pre_candidate_checks=False, ignore_permissions=True)
	build = candidate.create_build(build_ahead=1, patch_build=should_patch(group.name))
	return build.insert(ignore_permissions=True)


def can_build_ahead(group: ReleaseGroup) -> bool:
	if group.deploy_in_progress or group.has_running_release_pipeline:
		return False
	if frappe.db.exists("Deploy Candidate Build", {"group": group.name, "status": ("in", RUNNING)}):
		return False
	# One image can't serve both arm and intel servers
	if all(group.required_build_platforms()) or has_stopped_deployments(group):
		return False
	is_deployed = frappe.db.exists("Bench", {"group": group.name, "status": "Active"})
	return bool(is_deployed) and group.deploy_information().update_available


def has_stopped_deployments(group: ReleaseGroup) -> bool:
	servers = [row.server for row in group.servers]
	return bool(frappe.db.exists("Server", {"name": ("in", servers), "stop_deployments": 1}))


def should_patch(group: str) -> bool:
	recent = frappe.get_all(
		"Deploy Candidate Build",
		{"group": group, "status": "Success", "build_ahead": 0},
		pluck="patch_build",
		order_by="creation desc",
		limit=MAX_PATCH_BUILDS_IN_A_ROW,
	)
	return can_run_patch_build(group) and sum(recent) < MAX_PATCH_BUILDS_IN_A_ROW


def get_build_of_all_updates(group: ReleaseGroup) -> DeployCandidateBuild | None:
	"""The build ahead that a deploy of every available update would use, whatever its status"""
	wanted = frappe._dict(group.as_dict(), apps=group.get_apps_to_update(None))
	return find_build_ahead(group.name, get_contents(wanted))


def find_build_ahead(group: str, contents: dict) -> DeployCandidateBuild | None:
	builds = frappe.get_all(
		"Deploy Candidate Build",
		{"group": group, "build_ahead": 1},
		["name", "deploy_candidate"],
		order_by="creation desc",
		limit=10,
	)
	for build in builds:
		if get_contents(frappe.get_doc("Deploy Candidate", build.deploy_candidate)) == contents:
			return frappe.get_doc("Deploy Candidate Build", build.name)
	return None


def get_contents(source: DeployCandidate | frappe._dict) -> dict:
	"""Everything that decides what is inside the image"""

	def rows(table: str, *fields: str) -> list[tuple]:
		return [tuple(row.get(field) or "" for field in fields) for row in source.get(table) or []]

	return {
		# A delta build keeps the old release in `release` and the wanted one in `pullable_release`
		"apps": [
			(app.get("app"), app.get("source"), app.get("pullable_release") or app.get("release"))
			for app in source.get("apps")
		],
		"dependencies": sorted(rows("dependencies", "dependency", "version")),
		"packages": rows("packages", "package_manager", "package", "package_prerequisites", "after_install"),
		"environment_variables": sorted(rows("environment_variables", "key", "value")),
		"config": [int(source.get(field) or 0) for field in CONFIG_FIELDS],
	}


def use_build_ahead(build: DeployCandidateBuild) -> bool:
	"""Deploy the image built ahead for the same contents, or wait for it. False when there is none."""
	if build.build_ahead or build.no_cache or build.no_build or not build.deploy_after_build:
		return False
	ahead = find_build_ahead(build.group, get_contents(build.candidate))
	if not ahead or ahead.status not in ("Success", *RUNNING):
		return False
	if ahead.status == "Success":
		take_image(build, ahead)
		return True
	return wait_for(build, ahead)


def take_image(build: DeployCandidateBuild, ahead: DeployCandidateBuild) -> None:
	for field in IMAGE_FIELDS:
		build.set(field, ahead.get(field))
	with as_administrator():
		build.build_start = build.build_end = frappe.utils.now_datetime()
		build.status = "Success"
		build.save(ignore_version=True)
		build.update_deploy_candidate_with_build()
		build.create_deploy()


def wait_for(build: DeployCandidateBuild, ahead: DeployCandidateBuild) -> bool:
	"""`run_scheduled_builds` looks again every minute, and `after_build_ahead` as soon as it is done"""
	now = frappe.utils.now_datetime()
	if now - ahead.creation > LONGEST_WAIT:
		return False
	build.status = "Scheduled"
	build.scheduled_time = now
	build.save(ignore_version=True, ignore_permissions=True)
	return True


def after_build_ahead(build: DeployCandidateBuild) -> None:
	if build.status == "Success":
		download_image_on_servers(build)
	frappe.enqueue(
		"press.press.doctype.deploy_candidate_build.deploy_candidate_build.run_scheduled_builds",
		enqueue_after_commit=True,
	)


def download_image_on_servers(build: DeployCandidateBuild) -> None:
	"""So that the deploy doesn't have to wait for the download"""
	servers = frappe.get_all("Release Group Server", {"parent": build.group}, pluck="server")
	for server in servers:
		Agent(server).pull_docker_images(
			[build.docker_image], reference_doctype=build.doctype, reference_name=build.name
		)
