# Copyright (c) 2026, Frappe and Contributors
# See license.txt
from __future__ import annotations

from typing import TYPE_CHECKING
from unittest.mock import Mock, patch

import frappe
from frappe.tests.utils import FrappeTestCase

from press.agent import Agent
from press.api import client
from press.press.doctype.agent_job.agent_job import AgentJob
from press.press.doctype.app.test_app import create_test_app
from press.press.doctype.app_release.test_app_release import create_test_app_release
from press.press.doctype.deploy_candidate_build.build_ahead import (
	MAX_PATCH_BUILDS_IN_A_ROW,
	build_updates_ahead,
	should_patch,
)
from press.press.doctype.deploy_candidate_build.deploy_candidate_build import (
	DeployCandidateBuild,
	fail_or_retry_stuck_builds,
	run_scheduled_builds,
)
from press.press.doctype.release_group.test_release_group import create_test_release_group
from press.press.doctype.server.test_server import create_test_server
from press.press.doctype.site.test_site import create_test_bench
from press.press.doctype.team.test_team import create_test_press_admin_team

if TYPE_CHECKING:
	from press.press.doctype.release_group.release_group import ReleaseGroup


@patch("frappe.db.commit", new=Mock())
@patch("frappe.db.rollback", new=Mock())
@patch.object(AgentJob, "enqueue_http_request", new=Mock())
@patch.object(Agent, "pull_docker_images")
@patch.object(DeployCandidateBuild, "run_patch_build", autospec=True)
@patch.object(DeployCandidateBuild, "pre_build", autospec=True)
class TestBuildAhead(FrappeTestCase):
	def setUp(self):
		super().setUp()
		frappe.db.set_value("Release Group", {"build_updates_ahead": 1}, "build_updates_ahead", 0)
		frappe.db.set_single_value("Press Settings", "allow_patch_builds", 0)
		create_test_server(platform="x86_64", use_for_build=True)
		self.server = create_test_server(platform="x86_64").name
		self.group = create_test_release_group([create_test_app()], servers=[self.server])
		self.group.db_set("build_updates_ahead", 1)
		self.bench = create_test_bench(group=self.group, server=self.server)
		frappe.db.set_value("Deploy Candidate", self.bench.candidate, "intel_build", self.bench.build)
		self.source = frappe.get_doc("App Source", self.group.apps[0].source)
		self.push_commit()

	def tearDown(self):
		# `rollback` is mocked for the code under test only
		frappe.local.db.sql("ROLLBACK")
		frappe.set_user("Administrator")

	def push_commit(self):
		release = create_test_app_release(self.source)
		release.db_set("creation", frappe.utils.now_datetime())
		return release

	def reload_group(self) -> ReleaseGroup:
		return frappe.get_doc("Release Group", self.group.name)

	def builds_ahead(self) -> list[DeployCandidateBuild]:
		names = frappe.get_all(
			"Deploy Candidate Build",
			{"group": self.group.name, "build_ahead": 1},
			pluck="name",
			order_by="creation asc",
		)
		return [frappe.get_doc("Deploy Candidate Build", name) for name in names]

	def build_ahead(self, status: str = "Success") -> DeployCandidateBuild:
		build_updates_ahead()
		build = self.builds_ahead()[-1]
		build.update({"status": status, "platform": "x86_64", "docker_image": "registry/bench:ahead"})
		build.save()
		return build

	def deploy(self, **kwargs) -> DeployCandidateBuild:
		candidate = self.reload_group().create_deploy_candidate(validate_pre_candidate_checks=False)
		return candidate.create_build(deploy_after_build=1, **kwargs).insert()

	def get_deploys(self, build: DeployCandidateBuild) -> list:
		return frappe.get_all("Deploy", {"candidate": build.deploy_candidate})

	def test_pushed_commit_is_built_once_and_not_deployed(self, pre_build, patch_build, pull):
		build_updates_ahead()
		build_updates_ahead()

		builds = self.builds_ahead()
		self.assertEqual(len(builds), 1)
		self.assertFalse(builds[0].deploy_after_build)
		pre_build.assert_called_once()

	def test_group_that_did_not_opt_in_is_not_built(self, pre_build, patch_build, pull):
		self.group.db_set("build_updates_ahead", 0)
		build_updates_ahead()
		self.assertEqual(self.builds_ahead(), [])

	def test_failed_build_ahead_is_not_repeated_until_the_next_push(self, pre_build, patch_build, pull):
		self.build_ahead("Failure")
		build_updates_ahead()
		self.assertEqual(len(self.builds_ahead()), 1)

		self.push_commit()
		build_updates_ahead()
		self.assertEqual(len(self.builds_ahead()), 2)

	def test_running_build_ahead_does_not_block_a_deploy(self, pre_build, patch_build, pull):
		self.build_ahead("Running")
		self.assertFalse(self.reload_group().deploy_in_progress)

	def test_finished_image_is_downloaded_on_the_servers_of_the_group(self, pre_build, patch_build, pull):
		build = self.build_ahead()
		pull.assert_called_once_with(
			["registry/bench:ahead"], reference_doctype=build.doctype, reference_name=build.name
		)

	def test_dashboard_says_updates_are_built_only_until_the_next_push(self, pre_build, patch_build, pull):
		self.assertFalse(self.reload_group().are_updates_built_ahead())
		self.build_ahead()
		self.assertTrue(self.reload_group().are_updates_built_ahead())

		self.push_commit()
		self.assertFalse(self.reload_group().are_updates_built_ahead())

	def test_deploy_of_the_same_updates_takes_the_image_without_building(self, pre_build, patch_build, pull):
		self.build_ahead()
		pre_build.reset_mock()

		build = self.deploy()

		pre_build.assert_not_called()
		self.assertEqual((build.status, build.docker_image), ("Success", "registry/bench:ahead"))
		self.assertEqual(
			frappe.db.get_value("Deploy Candidate", build.deploy_candidate, "intel_build"), build.name
		)
		self.assertEqual(len(self.get_deploys(build)), 1)

	def test_deploy_after_a_newer_commit_builds_as_before(self, pre_build, patch_build, pull):
		self.build_ahead()
		pre_build.reset_mock()
		self.push_commit()

		build = self.deploy()

		pre_build.assert_called_once()
		self.assertNotEqual(build.status, "Success")

	def test_deploy_after_an_environment_variable_changed_builds_as_before(
		self, pre_build, patch_build, pull
	):
		self.build_ahead()
		pre_build.reset_mock()
		group = self.reload_group()
		group.append("environment_variables", {"key": "MODE", "value": "new"})
		group.save()

		self.deploy()
		pre_build.assert_called_once()

	def test_deploy_without_cache_never_takes_the_image(self, pre_build, patch_build, pull):
		self.build_ahead()
		pre_build.reset_mock()
		self.deploy(no_cache=1)
		pre_build.assert_called_once()

	def test_deploy_waits_for_a_running_build_ahead_and_then_takes_its_image(
		self, pre_build, patch_build, pull
	):
		ahead = self.build_ahead("Running")
		pre_build.reset_mock()
		build = self.deploy()
		self.assertEqual(build.status, "Scheduled")

		run_scheduled_builds()
		self.assertEqual(build.reload().status, "Scheduled")

		ahead.reload().update({"status": "Success"}).save()
		run_scheduled_builds()

		pre_build.assert_not_called()
		self.assertEqual(build.reload().status, "Success")
		self.assertEqual(len(self.get_deploys(build)), 1)

	def test_waiting_deploy_builds_when_the_build_ahead_fails(self, pre_build, patch_build, pull):
		ahead = self.build_ahead("Running")
		self.deploy()
		pre_build.reset_mock()

		ahead.reload().update({"status": "Failure"}).save()
		run_scheduled_builds()
		pre_build.assert_called_once()

	def test_deploy_does_not_wait_for_a_build_ahead_that_hangs(self, pre_build, patch_build, pull):
		ahead = self.build_ahead("Running")
		ahead.db_set("creation", frappe.utils.add_to_date(None, hours=-2))
		pre_build.reset_mock()
		self.deploy()
		pre_build.assert_called_once()

	def test_stuck_build_ahead_is_never_retried_as_a_deploy(self, pre_build, patch_build, pull):
		ahead = self.build_ahead("Running")
		now = frappe.utils.now_datetime()
		ahead.db_set({"build_start": now, "modified": frappe.utils.add_to_date(now, hours=-3)})
		count = frappe.db.count("Deploy Candidate Build", {"group": self.group.name})

		with patch.object(DeployCandidateBuild, "_stop_and_fail"):
			fail_or_retry_stuck_builds()

		self.assertEqual(frappe.db.count("Deploy Candidate Build", {"group": self.group.name}), count)

	def test_failed_build_ahead_sends_no_notification(self, pre_build, patch_build, pull):
		ahead = self.build_ahead("Running")
		with patch(
			"press.press.doctype.deploy_candidate_build.deploy_candidate_build.create_build_failed_notification"
		) as notify:
			ahead._set_output_parsers()
			ahead.handle_build_failure()
		notify.assert_not_called()
		self.assertEqual(ahead.status, "Failure")

	def test_patch_build_is_used_when_the_group_allows_it(self, pre_build, patch_build, pull):
		frappe.db.set_single_value("Press Settings", "allow_patch_builds", 1)
		build_updates_ahead()
		patch_build.assert_called_once()
		pre_build.assert_not_called()

	def test_full_build_follows_many_patch_builds(self, pre_build, patch_build, pull):
		frappe.db.set_single_value("Press Settings", "allow_patch_builds", 1)
		self.assertTrue(should_patch(self.group.name))
		for _ in range(MAX_PATCH_BUILDS_IN_A_ROW):
			frappe.get_doc(
				{
					"doctype": "Deploy Candidate Build",
					"deploy_candidate": self.bench.candidate,
					"group": self.group.name,
					"run_build": 0,
				}
			).insert().db_set({"status": "Success", "patch_build": 1})
		self.assertFalse(should_patch(self.group.name))

	def test_only_staff_can_turn_it_on_from_the_dashboard(self, pre_build, patch_build, pull):
		self.group.db_set("build_updates_ahead", 0)
		frappe.local.request = frappe._dict(method="POST", headers={})
		self.addCleanup(delattr, frappe.local, "request")
		frappe.local.response = frappe._dict(docs=[])
		arguments = {"enabled": True}
		client.run_doc_method("Release Group", self.group.name, "set_build_updates_ahead", arguments)
		self.assertTrue(self.reload_group().build_updates_ahead)

		frappe.set_user(create_test_press_admin_team().user)
		with self.assertRaisesRegex(frappe.PermissionError, "Only staff can change how updates are built"):
			self.reload_group().set_build_updates_ahead(False)
