import tempfile
import unittest
import json
import hashlib
import os
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

from rainmapper_core import mushroom_worker_jobs
from rainmapper_core.mushroom_predictor_precompute import ArtifactIdentity, RuntimeVersionIdentity


class MushroomWorkerJobsTests(unittest.TestCase):
    def precompute_identity(self, runtime: str = "sha256:" + "a" * 64) -> ArtifactIdentity:
        return ArtifactIdentity.create(
            runtime_fingerprint=runtime,
            issue_date="2026-08-30",
            trained_species_ids=["boletus"],
            installed_versions=[
                RuntimeVersionIdentity.create(
                    version_id="biology_v4",
                    generation_id="generation-v4",
                    profile_ids=["extended_weather"],
                )
            ],
            expected_counts={"species": 1, "areas": 1, "days": 7, "versions": 1, "members": 7},
        )

    def predictor_manifest(self, runtime: str = "sha256:" + "a" * 64) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "kind": "rainmapper_mushroom_predictor_runtime",
            "fingerprint": runtime,
            "files": [
                {"path": "models/model.joblib", "sha256": "sha256:" + "b" * 64, "size_bytes": 0}
            ],
        }

    def test_rebuild_and_training_share_background_with_precompute_not_predictor(self):
        for kind in ("rebuild", "train", "operational", "benchmark"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "jobs.json"
                job_id = "worker_job_heavy1234"
                common = dict(worker_id="worker_aaaaaaaa", worker_display_name="Worker A", job_id=job_id)
                if kind == "rebuild":
                    mushroom_worker_jobs.create_candidate_rebuild(path, **common, input_bundle={
                        "job_id": job_id, "job_spec_id": "sha256:" + "a" * 64,
                        "snapshot_id": "sha256:" + "b" * 64,
                        "input_file_count": 7, "input_size_bytes": 1234,
                    })
                elif kind == "train":
                    mushroom_worker_jobs.create_ml_train_job(path, **common, input_bundle={
                        "job_id": job_id, "features_digest": "sha256:" + "c" * 64,
                        "job_spec_id": "sha256:" + "d" * 64,
                    }, triggered_by_job_id="worker_job_previous123")
                else:
                    mushroom_worker_jobs.create_ml_multiversion_job(path, **common, input_bundle={
                        "job_id": job_id, "bundle_digest": "sha256:" + "a" * 64,
                        "files": [{"path": "job_spec.json", "size_bytes": 1, "sha256": "b" * 64}],
                    }, profile_keys=["biology_v3/core"], job_purpose=kind,
                        triggered_by_job_id="worker_job_previous123" if kind == "operational" else "")
                self.assertIsNone(mushroom_worker_jobs.claim_next(path, worker_id="worker_aaaaaaaa"))
                claimed = mushroom_worker_jobs.claim_next(path, worker_id="worker_aaaaaaaa", lane="background")
                self.assertEqual(claimed["job_id"], job_id)
                self.assertEqual(claimed["lane"], "background")
                mushroom_worker_jobs.start_job(path, job_id=job_id, worker_id="worker_aaaaaaaa", claim_token=claimed["claim_token"])
                online = mushroom_worker_jobs.create_predictor_job(
                    path, worker_id="worker_aaaaaaaa", worker_display_name="Worker A",
                    request=self.predictor_request(), runtime_manifest=self.predictor_manifest(),
                    job_id="worker_job_online123",
                )
                online_claim = mushroom_worker_jobs.claim_next(path, worker_id="worker_aaaaaaaa", lane="foreground")
                self.assertEqual(online["job_id"], online_claim["job_id"])
                self.assertEqual("running", mushroom_worker_jobs.get_job(path, job_id=job_id)["status"])
                precompute = mushroom_worker_jobs.create_predictor_precompute_job(
                    path, worker_id="worker_aaaaaaaa", worker_display_name="Worker A",
                    identity=self.precompute_identity().as_dict(), runtime_manifest=self.predictor_manifest(),
                    operational_selections=[], desired_revision=1, job_id="worker_job_week1234",
                )
                self.assertEqual("queued", precompute["status"])
                self.assertIsNone(mushroom_worker_jobs.claim_next(path, worker_id="worker_aaaaaaaa", lane="foreground"))
                # A failed chain step releases background without moving weekly work online.
                mushroom_worker_jobs.finish_job(path, job_id=job_id, worker_id="worker_aaaaaaaa",
                    claim_token=claimed["claim_token"], status="failed", error="fixture failure")
                next_background = mushroom_worker_jobs.claim_next(path, worker_id="worker_aaaaaaaa", lane="background")
                self.assertEqual(precompute["job_id"], next_background["job_id"])

    def test_precompute_latest_wins_and_lanes_are_independent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            old_identity = self.precompute_identity()
            old = mushroom_worker_jobs.create_predictor_precompute_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                identity=old_identity.as_dict(),
                runtime_manifest=self.predictor_manifest(),
                operational_selections=[],
                desired_revision=1,
                job_id="worker_job_precompute_old",
            )
            foreground = mushroom_worker_jobs.create_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                request=self.predictor_request(),
                runtime_manifest=self.predictor_manifest(),
                job_id="worker_job_foreground",
            )
            self.assertEqual("background", old["lane"])
            self.assertEqual(
                mushroom_worker_jobs.predictor_precompute_operational_selections_ref([]),
                old["operational_selections_ref"],
            )
            foreground_claim = mushroom_worker_jobs.claim_next(
                path, worker_id="worker_aaaaaaaa", lane="foreground", claim_token="foreground-token"
            )
            background_claim = mushroom_worker_jobs.claim_next(
                path, worker_id="worker_aaaaaaaa", lane="background", claim_token="background-token"
            )
            self.assertEqual(foreground["job_id"], foreground_claim["job_id"])
            self.assertEqual(old["job_id"], background_claim["job_id"])
            mushroom_worker_jobs.start_job(
                path,
                job_id=old["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="background-token",
            )
            newer_runtime = "sha256:" + "c" * 64
            newer = mushroom_worker_jobs.create_predictor_precompute_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                identity=self.precompute_identity(newer_runtime).as_dict(),
                runtime_manifest=self.predictor_manifest(newer_runtime),
                operational_selections=[],
                desired_revision=2,
                job_id="worker_job_precompute_new",
            )
            jobs = {row["job_id"]: row for row in mushroom_worker_jobs.load_queue(path)["jobs"]}
            self.assertEqual("cancel_requested", jobs[old["job_id"]]["status"])
            self.assertEqual("queued", jobs[newer["job_id"]]["status"])
            mushroom_worker_jobs.start_job(
                path,
                job_id=foreground["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="foreground-token",
            )
            finished = mushroom_worker_jobs.finish_job(
                path,
                job_id=foreground["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="foreground-token",
                status="complete",
                result={"response": self.predictor_response(), "cold": False},
            )
            self.assertEqual("complete", finished["status"])

    def test_precompute_area_contract_stays_small_and_has_no_selection_payload(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            area_ids = {
                f"species-{species}": [
                    f"area-{species}-{area}" for area in range(9)
                ]
                for species in range(8)
            }
            job = mushroom_worker_jobs.create_predictor_precompute_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                identity=self.precompute_identity().as_dict(),
                runtime_manifest=self.predictor_manifest(),
                area_ids_by_species=area_ids,
                desired_revision=1,
                job_id="worker_job_precompute_compact",
            )

            self.assertEqual(area_ids, job["area_ids_by_species"])
            self.assertNotIn("operational_selections", job)
            self.assertNotIn("operational_selections_ref", job)
            self.assertLess(path.stat().st_size, 64 * 1024)

    def test_precompute_timings_are_persisted_across_worker_and_ha_milestones(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            identity = self.precompute_identity()
            job = mushroom_worker_jobs.create_predictor_precompute_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                identity=identity.as_dict(),
                runtime_manifest=self.predictor_manifest(),
                operational_selections=[],
                desired_revision=1,
                job_id="worker_job_precompute_timing",
            )
            mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                lane="background",
                claim_token="timing-token",
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=job["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="timing-token",
                started_at="2026-08-30T20:00:00+00:00",
            )
            mushroom_worker_jobs.update_progress(
                path,
                job_id=job["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="timing-token",
                phase="Calculating",
                message="Started",
                overall_percent=10,
                checked_at="2026-08-30T20:00:05+00:00",
                precompute_milestone="calculation_started",
            )
            mushroom_worker_jobs.update_progress(
                path,
                job_id=job["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="timing-token",
                phase="Uploading",
                message="Started",
                overall_percent=85,
                checked_at="2026-08-30T20:10:05+00:00",
                precompute_milestone="calculation_finished",
            )
            mushroom_worker_jobs.record_precompute_publication(
                path,
                job_id=job["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="timing-token",
                telemetry={
                    "upload_received_at": "2026-08-30T20:10:25+00:00",
                    "ha_activation_finished_at": "2026-08-30T20:10:28+00:00",
                    "ha_publish_seconds": 3.0,
                    "artifact_size_bytes": 462_000_000,
                },
            )
            receipt_body = {
                "schema_version": "1.0",
                "desired_revision": 1,
                "artifact_id": identity.artifact_id,
                "file_sha256": "sha256:" + "f" * 64,
                "size_bytes": 462_000_000,
            }
            receipt = {
                **receipt_body,
                "receipt_id": "sha256:"
                + hashlib.sha256(
                    json.dumps(receipt_body, sort_keys=True, separators=(",", ":")).encode()
                ).hexdigest(),
            }
            finished = mushroom_worker_jobs.finish_job(
                path,
                job_id=job["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="timing-token",
                status="complete",
                finished_at="2026-08-30T20:10:30+00:00",
                result={
                    "publication_receipt": receipt,
                    "worker_activation": "active",
                    "precompute_telemetry": {
                        "runtime_sync_seconds": 4.5,
                        "calculation_seconds": 600.0,
                        "upload_round_trip_seconds": 23.0,
                        "estimated_transfer_seconds": 20.0,
                        "worker_activation_seconds": 2.0,
                        "worker_activation_finished_at": "2026-08-30T20:10:30+00:00",
                    },
                },
            )

            telemetry = finished["precompute_telemetry"]
            self.assertEqual("2026-08-30T20:00:05+00:00", telemetry["calculation_started_at"])
            self.assertEqual(600.0, telemetry["calculation_seconds"])
            self.assertEqual(20.0, telemetry["estimated_transfer_seconds"])
            self.assertEqual(3.0, telemetry["ha_publish_seconds"])
            self.assertEqual(2.0, telemetry["worker_activation_seconds"])
            self.assertEqual("Predictor precompute completed", finished["phase"])

    def test_precompute_telemetry_rejects_unknown_or_negative_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown fields"):
            mushroom_worker_jobs.normalize_precompute_telemetry({"surprise": 1})
        with self.assertRaisesRegex(ValueError, "calculation_seconds"):
            mushroom_worker_jobs.normalize_precompute_telemetry(
                {"calculation_seconds": -1}
            )
    def predictor_request(self) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "kind": "rainmapper_mushroom_predictor_request",
            "view": "week",
            "species_id": "boletus",
            "area_id": "",
            "target_date": "2026-08-10",
            "trained_species_ids": ["boletus"],
        }

    def predictor_response(self, *, padding: int = 0) -> dict[str, object]:
        return {
            "schema_version": "1.0",
            "kind": "rainmapper_mushroom_predictor_response",
            "request": self.predictor_request(),
            "data": {"padding": "x" * padding},
            "metrics": {},
        }

    def test_finish_retry_is_idempotent_but_cannot_change_terminal_status(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            mushroom_worker_jobs.create_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                request=self.predictor_request(),
                runtime_manifest={
                    "schema_version": "1.0",
                    "kind": "rainmapper_mushroom_predictor_runtime",
                    "fingerprint": "sha256:" + "a" * 64,
                    "files": [
                        {
                            "path": "models/model.joblib",
                            "sha256": "sha256:" + "b" * 64,
                            "size_bytes": 0,
                        }
                    ],
                },
                job_id="worker_job_finishretry",
            )
            mushroom_worker_jobs.claim_next(
                path, worker_id="worker_aaaaaaaa", claim_token="claim-secret"
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id="worker_job_finishretry",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            first = mushroom_worker_jobs.finish_job(
                path,
                job_id="worker_job_finishretry",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
                result={"response": self.predictor_response(), "cold": False},
            )
            retried = mushroom_worker_jobs.finish_job(
                path,
                job_id="worker_job_finishretry",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
            )
            self.assertEqual("complete", first["status"])
            self.assertTrue(retried["finish_reused"])
            with self.assertRaisesRegex(ValueError, "different status"):
                mushroom_worker_jobs.finish_job(
                    path,
                    job_id="worker_job_finishretry",
                    worker_id="worker_aaaaaaaa",
                    claim_token="claim-secret",
                    status="failed",
                )

    def test_predictor_result_is_externalized_from_hot_queue_and_hydrated(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            mushroom_worker_jobs.create_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                request=self.predictor_request(),
                runtime_manifest={
                    "schema_version": "1.0",
                    "kind": "rainmapper_mushroom_predictor_runtime",
                    "fingerprint": "sha256:" + "a" * 64,
                    "files": [
                        {
                            "path": "models/model.joblib",
                            "sha256": "sha256:" + "b" * 64,
                            "size_bytes": 0,
                        }
                    ],
                },
                job_id="worker_job_predictresult",
            )
            mushroom_worker_jobs.claim_next(
                path, worker_id="worker_aaaaaaaa", claim_token="claim-secret"
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id="worker_job_predictresult",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id="worker_job_predictresult",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
                result={"response": self.predictor_response(padding=2 * 1024 * 1024), "cold": False},
            )

            queue_bytes = path.stat().st_size
            stored = json.loads(path.read_text(encoding="utf-8"))["jobs"][0]
            hydrated = mushroom_worker_jobs.get_job(
                path, job_id="worker_job_predictresult"
            )

        self.assertLess(queue_bytes, 100_000)
        self.assertNotIn("response", stored["result"])
        self.assertIn("predictor_result_ref", stored)
        self.assertEqual(len(hydrated["result"]["response"]["data"]["padding"]), 2 * 1024 * 1024)

    def test_predictor_result_body_uses_media_while_queue_stays_in_share(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "share/mushroom-data/jobs.json"
            media = root / "media"
            with mock.patch.dict(
                os.environ,
                {
                    "RAINMAPPER_SHARE_ROOT": str(root / "share"),
                    "RAINMAPPER_MEDIA_ROOT": str(media),
                },
            ):
                mushroom_worker_jobs.create_predictor_job(
                    path,
                    worker_id="worker_aaaaaaaa",
                    worker_display_name="Worker A",
                    request=self.predictor_request(),
                    runtime_manifest=self.predictor_manifest(),
                    job_id="worker_job_mediaresult",
                )
                mushroom_worker_jobs.claim_next(
                    path, worker_id="worker_aaaaaaaa", claim_token="claim-secret"
                )
                mushroom_worker_jobs.start_job(
                    path,
                    job_id="worker_job_mediaresult",
                    worker_id="worker_aaaaaaaa",
                    claim_token="claim-secret",
                )
                mushroom_worker_jobs.finish_job(
                    path,
                    job_id="worker_job_mediaresult",
                    worker_id="worker_aaaaaaaa",
                    claim_token="claim-secret",
                    status="complete",
                    result={"response": self.predictor_response(), "cold": False},
                )
                hydrated = mushroom_worker_jobs.get_job(
                    path, job_id="worker_job_mediaresult"
                )

            self.assertTrue(path.is_file())
            self.assertTrue(
                (
                    media
                    / "mushroom-derived/worker/predictor-results"
                    / "worker_job_mediaresult.json"
                ).is_file()
            )
            self.assertFalse(
                (path.parent / ".worker-predictor-results/worker_job_mediaresult.json").exists()
            )
            self.assertIn("response", hydrated["result"])

    def test_media_layout_can_hydrate_a_legacy_share_predictor_result(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "share/mushroom-data/jobs.json"
            with mock.patch.dict(
                os.environ,
                {"RAINMAPPER_SHARE_ROOT": str(root / "share")},
            ):
                os.environ.pop("RAINMAPPER_MEDIA_ROOT", None)
                mushroom_worker_jobs.create_predictor_job(
                    path,
                    worker_id="worker_aaaaaaaa",
                    worker_display_name="Worker A",
                    request=self.predictor_request(),
                    runtime_manifest=self.predictor_manifest(),
                    job_id="worker_job_legacyresult",
                )
                mushroom_worker_jobs.claim_next(
                    path, worker_id="worker_aaaaaaaa", claim_token="claim-secret"
                )
                mushroom_worker_jobs.start_job(
                    path,
                    job_id="worker_job_legacyresult",
                    worker_id="worker_aaaaaaaa",
                    claim_token="claim-secret",
                )
                mushroom_worker_jobs.finish_job(
                    path,
                    job_id="worker_job_legacyresult",
                    worker_id="worker_aaaaaaaa",
                    claim_token="claim-secret",
                    status="complete",
                    result={"response": self.predictor_response(), "cold": False},
                )

            with mock.patch.dict(
                os.environ,
                {
                    "RAINMAPPER_SHARE_ROOT": str(root / "share"),
                    "RAINMAPPER_MEDIA_ROOT": str(root / "media"),
                },
            ):
                hydrated = mushroom_worker_jobs.get_job(
                    path, job_id="worker_job_legacyresult"
                )

            self.assertIn("response", hydrated["result"])

    def test_exact_predictor_result_can_be_reused_only_for_same_worker_request_and_runtime(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            fingerprint = "sha256:" + "a" * 64
            mushroom_worker_jobs.create_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                request=self.predictor_request(),
                runtime_manifest={
                    "schema_version": "1.0",
                    "kind": "rainmapper_mushroom_predictor_runtime",
                    "fingerprint": fingerprint,
                    "files": [
                        {
                            "path": "models/model.joblib",
                            "sha256": "sha256:" + "b" * 64,
                            "size_bytes": 0,
                        }
                    ],
                },
                job_id="worker_job_reusable123",
            )
            mushroom_worker_jobs.claim_next(
                path, worker_id="worker_aaaaaaaa", claim_token="claim-secret"
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id="worker_job_reusable123",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id="worker_job_reusable123",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
                result={"response": self.predictor_response(), "cold": False},
            )

            reusable = mushroom_worker_jobs.find_reusable_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                request=self.predictor_request(),
                runtime_fingerprint=fingerprint,
            )
            wrong_worker = mushroom_worker_jobs.find_reusable_predictor_job(
                path,
                worker_id="worker_bbbbbbbb",
                request=self.predictor_request(),
                runtime_fingerprint=fingerprint,
            )
            wrong_runtime = mushroom_worker_jobs.find_reusable_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                request=self.predictor_request(),
                runtime_fingerprint="sha256:" + "c" * 64,
            )
            changed_request = {
                **self.predictor_request(),
                "target_date": "2026-08-11",
            }
            wrong_request = mushroom_worker_jobs.find_reusable_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                request=changed_request,
                runtime_fingerprint=fingerprint,
            )

        self.assertEqual(reusable["job_id"], "worker_job_reusable123")
        self.assertIsInstance(reusable["result"]["response"], dict)
        self.assertIsNone(wrong_worker)
        self.assertIsNone(wrong_runtime)
        self.assertIsNone(wrong_request)

    def test_corrupt_predictor_result_is_not_reused(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            fingerprint = "sha256:" + "a" * 64
            job = {
                "job_id": "worker_job_corrupt123",
                "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR,
                "target_worker_id": "worker_aaaaaaaa",
                "status": "complete",
                "created_at": "2026-08-28T01:00:00+00:00",
                "finished_at": "2026-08-28T01:01:00+00:00",
                "predictor_request": self.predictor_request(),
                "runtime_manifest": {"fingerprint": fingerprint},
                "result": {"response": self.predictor_response()},
            }
            mushroom_worker_jobs._write_atomic(
                path,
                {"schema_version": mushroom_worker_jobs.SCHEMA_VERSION, "jobs": [job]},
            )
            result_path = (
                path.parent
                / mushroom_worker_jobs.PREDICTOR_RESULTS_DIRNAME
                / "worker_job_corrupt123.json"
            )
            result_path.write_text("{}", encoding="utf-8")

            reusable = mushroom_worker_jobs.find_reusable_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                request=self.predictor_request(),
                runtime_fingerprint=fingerprint,
            )

        self.assertIsNone(reusable)

    def test_predictor_result_limit_allows_growth_beyond_one_mib(self) -> None:
        response = self.predictor_response(padding=2 * 1024 * 1024)

        normalized = mushroom_worker_jobs._normalized_result(
            {"job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR},
            {"response": response, "cold": False},
        )

        self.assertGreater(len(json.dumps(normalized).encode()), 1024 * 1024)

    def test_predictor_result_preserves_runtime_reuse_telemetry(self) -> None:
        normalized = mushroom_worker_jobs._normalized_result(
            {"job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR},
            {
                "response": self.predictor_response(),
                "cold": False,
                "runtime_cache_status": "reused",
                "runtime_transferred_size_bytes": 0,
                "runtime_verification_status": "receipt",
                "runtime_hashed_file_count": 0,
                "runtime_reused_file_count": 713,
                "runtime_fetched_file_count": 0,
                "runtime_sync_seconds": 0.004321,
            },
        )

        self.assertEqual(normalized["runtime_verification_status"], "receipt")
        self.assertEqual(normalized["runtime_hashed_file_count"], 0)
        self.assertEqual(normalized["runtime_reused_file_count"], 713)
        self.assertEqual(normalized["runtime_fetched_file_count"], 0)
        self.assertEqual(normalized["runtime_sync_seconds"], 0.004321)

    def test_predictor_result_limit_is_exactly_sixty_four_mib(self) -> None:
        self.assertEqual(
            mushroom_worker_jobs.PREDICTOR_RESULT_MAX_BYTES,
            64 * 1024 * 1024,
        )
        base = self.predictor_response()
        base_size = len(json.dumps(base, ensure_ascii=False).encode("utf-8"))
        at_limit = self.predictor_response(
            padding=mushroom_worker_jobs.PREDICTOR_RESULT_MAX_BYTES - base_size
        )
        self.assertEqual(
            mushroom_worker_jobs.validate_predictor_result_size(at_limit),
            mushroom_worker_jobs.PREDICTOR_RESULT_MAX_BYTES,
        )
        response = self.predictor_response(
            padding=mushroom_worker_jobs.PREDICTOR_RESULT_MAX_BYTES - base_size + 1
        )

        with self.assertRaisesRegex(ValueError, "exceeds 64 MiB"):
            mushroom_worker_jobs._normalized_result(
                {"job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR},
                {"response": response, "cold": False},
            )

    def test_predictor_heavy_result_expiry_keeps_newest_ten_or_last_day(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            jobs = []
            for day in range(1, 13):
                job_id = f"worker_job_expiry{day:02d}"
                jobs.append(
                    {
                        "job_id": job_id,
                        "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR,
                        "status": "complete",
                        "created_at": f"2026-08-{day:02d}T10:00:00+00:00",
                        "finished_at": f"2026-08-{day:02d}T10:01:00+00:00",
                        "result": {"response": self.predictor_response(padding=day)},
                    }
                )
            jobs.append(
                {
                    "job_id": "worker_job_expiryrecent",
                    "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR,
                    "status": "complete",
                    "created_at": "2026-08-23T08:00:00+00:00",
                    "finished_at": "2026-08-23T08:01:00+00:00",
                    "result": {"response": self.predictor_response(padding=20)},
                }
            )
            mushroom_worker_jobs._write_atomic(
                path,
                {"schema_version": mushroom_worker_jobs.SCHEMA_VERSION, "jobs": jobs},
            )
            before_queue = path.read_bytes()
            result_dir = path.parent / mushroom_worker_jobs.PREDICTOR_RESULTS_DIRNAME
            before_files = sorted(child.name for child in result_dir.iterdir())

            plan = mushroom_worker_jobs.plan_predictor_result_expiration(
                path,
                now=datetime(2026, 8, 23, 12, tzinfo=UTC),
            )

            self.assertEqual(
                [entry["job_id"] for entry in plan["planned"]],
                ["worker_job_expiry01", "worker_job_expiry02", "worker_job_expiry03"],
            )
            self.assertEqual(plan["errors"], [])
            self.assertEqual(path.read_bytes(), before_queue)
            self.assertEqual(sorted(child.name for child in result_dir.iterdir()), before_files)

            applied = mushroom_worker_jobs.expire_predictor_results(
                path,
                plan,
                expired_at=datetime(2026, 8, 23, 12, tzinfo=UTC),
            )
            stored = json.loads(path.read_text(encoding="utf-8"))
            expired = {
                job["job_id"]: job
                for job in stored["jobs"]
                if job.get("predictor_result_detail", {}).get("status") == "expired"
            }

        self.assertEqual(applied["errors"], [])
        self.assertEqual(set(applied["expired"]), set(expired))
        self.assertEqual(len(expired), 3)
        self.assertNotIn("predictor_result_ref", expired["worker_job_expiry01"])
        self.assertIn("result", expired["worker_job_expiry01"])

    def test_predictor_claim_uses_interactive_prediction_message(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            mushroom_worker_jobs.create_predictor_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                request={
                    "schema_version": "1.0",
                    "kind": "rainmapper_mushroom_predictor_request",
                    "view": "recommender",
                    "species_id": "boletus",
                    "area_id": "",
                    "target_date": "2026-08-09",
                    "trained_species_ids": ["boletus"],
                },
                runtime_manifest={
                    "schema_version": "1.0",
                    "kind": "rainmapper_mushroom_predictor_runtime",
                    "fingerprint": "sha256:" + "a" * 64,
                    "files": [
                        {
                            "path": "models/model.joblib",
                            "sha256": "sha256:" + "b" * 64,
                            "size_bytes": 0,
                        }
                    ],
                },
                job_id="worker_job_predict123",
            )

            claimed = mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            started = mushroom_worker_jobs.start_job(
                path,
                job_id="worker_job_predict123",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )

        self.assertIsNotNone(claimed)
        self.assertEqual(
            claimed["message"],
            "The assigned worker claimed the interactive prediction.",
        )
        self.assertEqual(started["phase"], "Predictor working")
        self.assertEqual(
            started["message"],
            "The prediction was launched. Please wait for the result.",
        )

    def test_discard_candidate_waits_for_the_assigned_worker_acknowledgement(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            job_id = "worker_job_discard123"
            created = mushroom_worker_jobs.create_candidate_rebuild(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": job_id,
                    "job_spec_id": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "input_file_count": 7,
                    "input_size_bytes": 1234,
                },
                job_id=job_id,
            )
            with self.assertRaisesRegex(ValueError, "after the job has finished"):
                mushroom_worker_jobs.request_candidate_discard(path, job_id=job_id)
            mushroom_worker_jobs.claim_next(
                path, lane="background",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=job_id,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id=job_id,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="failed",
                error="expected test failure",
            )

            discarded = mushroom_worker_jobs.request_candidate_discard(path, job_id=job_id)

            self.assertEqual(discarded["discard_status"], "requested")
            self.assertEqual(
                mushroom_worker_jobs.pending_candidate_discards(
                    path,
                    worker_id="worker_aaaaaaaa",
                ),
                [job_id],
            )
            self.assertEqual(
                mushroom_worker_jobs.acknowledge_candidate_discards(
                    path,
                    worker_id="worker_bbbbbbbb",
                    job_ids=[job_id],
                ),
                [],
            )
            self.assertEqual(
                mushroom_worker_jobs.acknowledge_candidate_discards(
                    path,
                    worker_id="worker_aaaaaaaa",
                    job_ids=[job_id],
                ),
                [job_id],
            )
            retained = mushroom_worker_jobs.get_job(path, job_id=created["job_id"])
            self.assertEqual(retained["discard_status"], "acknowledged")
            self.assertEqual(retained["phase"], "Candidate discarded")
            self.assertEqual(
                mushroom_worker_jobs.pending_candidate_discards(
                    path,
                    worker_id="worker_aaaaaaaa",
                ),
                [],
            )

    def test_terminal_worker_cleanup_is_acknowledged_without_removing_history(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            job_id = "worker_job_cleanup123"
            mushroom_worker_jobs.create_snapshot_transport_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": job_id,
                    "job_spec_id": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "input_file_count": 4,
                    "input_size_bytes": 1234,
                },
                job_id=job_id,
            )
            mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=job_id,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id=job_id,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
            )

            self.assertEqual(
                mushroom_worker_jobs.pending_worker_job_cleanups(
                    path,
                    worker_id="worker_aaaaaaaa",
                ),
                [job_id],
            )
            self.assertEqual(
                mushroom_worker_jobs.acknowledge_worker_job_cleanups(
                    path,
                    worker_id="worker_aaaaaaaa",
                    job_ids=[job_id],
                ),
                [job_id],
            )
            retained = mushroom_worker_jobs.get_job(path, job_id=job_id)
            self.assertEqual(retained["worker_cleanup_status"], "complete")
            self.assertEqual(
                mushroom_worker_jobs.pending_worker_job_cleanups(
                    path,
                    worker_id="worker_aaaaaaaa",
                ),
                [],
            )

    def test_candidate_rebuild_rejects_duplicate_active_full_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"

            def bundle(job_id: str) -> dict[str, object]:
                return {
                    "job_id": job_id,
                    "job_spec_id": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "input_file_count": 7,
                    "input_size_bytes": 1234,
                }

            first = mushroom_worker_jobs.create_candidate_rebuild(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle=bundle("worker_job_full_aaaa"),
                job_id="worker_job_full_aaaa",
                profile_keys=["altitude_v2/common_idw", "biology_v4/extended_weather"],
            )
            with self.assertRaises(mushroom_worker_jobs.DuplicateActiveWorkError):
                mushroom_worker_jobs.create_candidate_rebuild(
                    path,
                    worker_id="worker_bbbbbbbb",
                    worker_display_name="Worker B",
                    input_bundle=bundle("worker_job_full_bbbb"),
                    job_id="worker_job_full_bbbb",
                )
            self.assertEqual("all", first["reconstruction_scope"])
            self.assertTrue(first["full_update"])
            self.assertTrue(first["promotion_eligible"])
            self.assertEqual(
                first["profile_keys"],
                ["altitude_v2/common_idw", "biology_v4/extended_weather"],
            )

    def test_candidate_preparation_is_visible_cancelable_and_not_claimable(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            job_id = "worker_job_preparing123"
            created = mushroom_worker_jobs.create_candidate_preparation(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id=job_id,
                profile_keys=["biology_v4/extended_weather"],
            )

            self.assertEqual(created["status"], "preparing")
            self.assertEqual(created["phase"], "Reconciling GIS and SoilGrids")
            self.assertIsNone(
                mushroom_worker_jobs.claim_next(
                    path, lane="background",
                    worker_id="worker_aaaaaaaa",
                    claim_token="claim-secret",
                )
            )
            updated = mushroom_worker_jobs.update_candidate_preparation(
                path,
                job_id=job_id,
                phase="Reconciling GIS and SoilGrids",
                message="2/4 micro-areas",
                overall_percent=5,
                telemetry={"processed_micro_areas": 2},
            )
            self.assertEqual(updated["preparation_telemetry"]["processed_micro_areas"], 2)
            cancelled = mushroom_worker_jobs.request_cancel(path, job_id=job_id)
            self.assertEqual(cancelled["status"], "cancelled")
            self.assertTrue(
                mushroom_worker_jobs.candidate_preparation_cancelled(
                    path, job_id=job_id
                )
            )

    def test_candidate_preparation_becomes_claimable_only_after_bundle_is_frozen(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            job_id = "worker_job_prepared1234"
            mushroom_worker_jobs.create_candidate_preparation(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id=job_id,
            )
            queued = mushroom_worker_jobs.finalize_candidate_preparation(
                path,
                job_id=job_id,
                input_bundle={
                    "job_id": job_id,
                    "job_spec_id": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "input_file_count": 7,
                    "input_size_bytes": 1234,
                },
                telemetry={"duration_ms": 12, "warnings": []},
            )

            self.assertEqual(queued["status"], "queued")
            self.assertEqual(queued["preparation_telemetry"]["duration_ms"], 12)
            claimed = mushroom_worker_jobs.claim_next(
                path, lane="background",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            self.assertEqual(claimed["job_id"], job_id)

    def test_candidate_rebuild_requires_claim_and_trusted_result_summary(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            input_bundle = {
                "schema_version": "0.1",
                "kind": "rainmapper_worker_input_bundle",
                "job_id": "worker_job_candidate123",
                "job_spec_id": "sha256:" + "a" * 64,
                "snapshot_id": "sha256:" + "b" * 64,
                "input_file_count": 7,
                "input_size_bytes": 1234,
            }
            created = mushroom_worker_jobs.create_candidate_rebuild(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle=input_bundle,
                job_id="worker_job_candidate123",
            )
            claimed = mushroom_worker_jobs.claim_next(
                path, lane="background",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=created["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            authorized = mushroom_worker_jobs.authorize_result_upload(
                path,
                job_id=created["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            finished = mushroom_worker_jobs.finish_job(
                path,
                job_id=created["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
                result={
                    "verification_status": "verified",
                    "snapshot_id": input_bundle["snapshot_id"],
                    "job_spec_id": input_bundle["job_spec_id"],
                    "input_file_count": 7,
                    "input_size_bytes": 1234,
                    "dataset_fingerprint": "sha256:" + "c" * 64,
                    "result_manifest_id": "sha256:" + "d" * 64,
                    "verified_artifacts": 9,
                    "comparison_status": "equivalent",
                },
            )
            promoting = mushroom_worker_jobs.begin_candidate_promotion(
                path,
                job_id=created["job_id"],
            )
            progressing = mushroom_worker_jobs.update_candidate_promotion_progress(
                path,
                job_id=created["job_id"],
                percent=64,
                phase="Validating live inputs (8/12)",
                message="Checking GIS freshness.",
            )
            promoted = mushroom_worker_jobs.finish_candidate_promotion(
                path,
                job_id=created["job_id"],
                promoted=True,
                result={"artifact_count": 9},
            )

        self.assertEqual(claimed["job_type"], "worker_candidate_rebuild")
        self.assertEqual(authorized["status"], "running")
        self.assertEqual(finished["phase"], "Candidate result verified")
        self.assertEqual(finished["result"]["comparison_status"], "equivalent")
        self.assertEqual(promoting["promotion_status"], "promoting")
        self.assertEqual(progressing["promotion_percent"], 64)
        self.assertEqual(progressing["phase"], "Validating live inputs (8/12)")
        self.assertEqual(promoted["promotion_status"], "promoted")
        self.assertEqual(promoted["promotion_percent"], 100)
        self.assertEqual(promoted["promotion_result"]["artifact_count"], 9)

    def test_snapshot_transport_job_requires_exact_claim_for_input_download(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            input_bundle = {
                "schema_version": "0.1",
                "kind": "rainmapper_worker_input_bundle",
                "job_id": "worker_job_transport123",
                "job_spec_id": "sha256:" + "a" * 64,
                "snapshot_id": "sha256:" + "b" * 64,
                "input_file_count": 4,
                "input_size_bytes": 1234,
            }
            created = mushroom_worker_jobs.create_snapshot_transport_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle=input_bundle,
                job_id="worker_job_transport123",
            )
            claimed = mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )

            authorized = mushroom_worker_jobs.authorize_input_download(
                path,
                job_id=created["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            with self.assertRaisesRegex(ValueError, "no longer valid"):
                mushroom_worker_jobs.authorize_input_download(
                    path,
                    job_id=created["job_id"],
                    worker_id="worker_aaaaaaaa",
                    claim_token="wrong-secret",
                )
            mushroom_worker_jobs.start_job(
                path,
                job_id=created["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
            )
            completed = mushroom_worker_jobs.finish_job(
                path,
                job_id=created["job_id"],
                worker_id="worker_aaaaaaaa",
                claim_token="claim-secret",
                status="complete",
                result={
                    "verification_status": "verified",
                    "snapshot_id": input_bundle["snapshot_id"],
                    "job_spec_id": input_bundle["job_spec_id"],
                    "input_file_count": input_bundle["input_file_count"],
                    "input_size_bytes": input_bundle["input_size_bytes"],
                    "dataset_cache_status": "reused",
                    "dataset_transferred_size_bytes": 0,
                },
            )

        self.assertEqual(claimed["input_bundle"]["endpoint"], "/api/mushrooms/workers/jobs/input")
        self.assertEqual(
            claimed["input_bundle"]["dataset_endpoint"],
            "/api/mushrooms/workers/jobs/dataset",
        )
        self.assertEqual(authorized["job_type"], "worker_snapshot_transport_probe")
        self.assertEqual(completed["result"]["dataset_cache_status"], "reused")
        self.assertEqual(completed["result"]["dataset_transferred_size_bytes"], 0)

    def test_equivalent_active_work_is_globally_unique_but_distinct_work_can_run(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            first = mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id="worker_job_aaaaaaaa",
                work_key="rebuild:v0:snapshot-a:all",
            )
            with self.assertRaisesRegex(
                mushroom_worker_jobs.DuplicateActiveWorkError,
                "already active",
            ):
                mushroom_worker_jobs.create_claim_probe(
                    path,
                    worker_id="worker_bbbbbbbb",
                    worker_display_name="Worker B",
                    job_id="worker_job_bbbbbbbb",
                    work_key="rebuild:v0:snapshot-a:all",
                )
            distinct = mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_bbbbbbbb",
                worker_display_name="Worker B",
                job_id="worker_job_cccccccc",
                work_key="rebuild:v0:snapshot-a:species:amanita_caesarea",
            )
            mushroom_worker_jobs.request_cancel(path, job_id=first["job_id"])
            replacement = mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_bbbbbbbb",
                worker_display_name="Worker B",
                job_id="worker_job_dddddddd",
                work_key="rebuild:v0:snapshot-a:all",
            )

        self.assertEqual(distinct["status"], "queued")
        self.assertEqual(replacement["status"], "queued")

    def test_probe_is_persisted_and_only_target_worker_claims_it_once(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            created = mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id="worker_job_12345678",
                created_at="2026-07-19T12:00:00+00:00",
            )

            self.assertEqual(created["status"], "queued")
            self.assertIsNone(mushroom_worker_jobs.claim_next(path, worker_id="worker_bbbbbbbb"))
            claimed = mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claimed_at="2026-07-19T12:00:05+00:00",
                claim_token="claim-token-a",
            )
            self.assertIsNotNone(claimed)
            self.assertEqual(claimed["job_id"], "worker_job_12345678")
            self.assertEqual(claimed["status"], "claimed")
            self.assertIsNone(
                mushroom_worker_jobs.claim_next(
                    path,
                    worker_id="worker_aaaaaaaa",
                    claimed_at="2026-07-19T12:00:06+00:00",
                )
            )

            recent = mushroom_worker_jobs.recent_jobs(path)

        self.assertEqual(len(recent), 1)
        self.assertEqual(recent[0]["target_display_name"], "Worker A")
        self.assertEqual(recent[0]["overall_percent"], 5)

    def test_claim_can_be_reassigned_before_start_and_old_claim_is_revoked(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id="worker_job_12345678",
            )
            mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claimed_at="2026-07-19T12:00:00+00:00",
                claim_token="old-claim-token",
            )
            reassigned = mushroom_worker_jobs.reassign_job(
                path,
                job_id="worker_job_12345678",
                worker_id="worker_bbbbbbbb",
                worker_display_name="Worker B",
                reassigned_at="2026-07-19T12:00:01+00:00",
            )

            with self.assertRaisesRegex(ValueError, "different worker|no longer valid"):
                mushroom_worker_jobs.start_job(
                    path,
                    job_id="worker_job_12345678",
                    worker_id="worker_aaaaaaaa",
                    claim_token="old-claim-token",
                    started_at="2026-07-19T12:00:02+00:00",
                )
            claimed_by_b = mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_bbbbbbbb",
                claimed_at="2026-07-19T12:00:03+00:00",
                claim_token="new-claim-token",
            )

        self.assertEqual(reassigned["status"], "queued")
        self.assertEqual(reassigned["assignment_revision"], 2)
        self.assertEqual(claimed_by_b["target_display_name"], "Worker B")

    def test_queued_or_claimed_job_cancels_immediately(self) -> None:
        for claim_first in (False, True):
            with self.subTest(claim_first=claim_first), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "worker_jobs.json"
                mushroom_worker_jobs.create_claim_probe(
                    path,
                    worker_id="worker_aaaaaaaa",
                    worker_display_name="Worker A",
                    job_id="worker_job_12345678",
                )
                if claim_first:
                    mushroom_worker_jobs.claim_next(
                        path,
                        worker_id="worker_aaaaaaaa",
                        claim_token="claim-token",
                    )
                cancelled = mushroom_worker_jobs.request_cancel(
                    path,
                    job_id="worker_job_12345678",
                    requested_at="2026-07-19T12:00:05+00:00",
                )

            self.assertEqual(cancelled["status"], "cancelled")
            self.assertEqual(cancelled["claim_token"], "")

    def test_running_job_cooperatively_cancels_and_cannot_be_reassigned(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id="worker_job_12345678",
            )
            mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claimed_at="2026-07-19T12:00:00+00:00",
                claim_token="claim-token",
            )
            started = mushroom_worker_jobs.start_job(
                path,
                job_id="worker_job_12345678",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-token",
                started_at="2026-07-19T12:00:01+00:00",
            )
            requested = mushroom_worker_jobs.request_cancel(
                path,
                job_id="worker_job_12345678",
                requested_at="2026-07-19T12:00:02+00:00",
            )
            forced = mushroom_worker_jobs.request_cancel(
                path,
                job_id="worker_job_12345678",
                requested_at="2026-07-19T12:00:03+00:00",
                force=True,
            )
            control = mushroom_worker_jobs.poll_job(
                path,
                job_id="worker_job_12345678",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-token",
                checked_at="2026-07-19T12:00:03+00:00",
            )
            with self.assertRaisesRegex(ValueError, "not started"):
                mushroom_worker_jobs.reassign_job(
                    path,
                    job_id="worker_job_12345678",
                    worker_id="worker_bbbbbbbb",
                    worker_display_name="Worker B",
                )
            cancelled = mushroom_worker_jobs.finish_job(
                path,
                job_id="worker_job_12345678",
                worker_id="worker_aaaaaaaa",
                claim_token="claim-token",
                status="cancelled",
                finished_at="2026-07-19T12:00:04+00:00",
            )

        self.assertEqual(started["status"], "running")
        self.assertEqual(requested["status"], "cancel_requested")
        self.assertEqual(requested["cancel_mode"], "cooperative")
        self.assertEqual(forced["cancel_mode"], "force")
        self.assertEqual(control["status"], "cancel_requested")
        self.assertEqual(control["cancel_mode"], "force")
        self.assertEqual(cancelled["status"], "cancelled")

    def test_heartbeat_single_queue_snapshot_handles_both_acks_and_lanes(self):
        jobs = mushroom_worker_jobs
        worker = "worker_aaaaaaaa"
        other = "worker_bbbbbbbb"
        common = dict(target_worker_id=worker, job_type=jobs.JOB_TYPE_CANDIDATE_REBUILD)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            queue = jobs.empty_queue()
            terminal = dict(**common, status="complete", discard_status="requested")
            queue["jobs"] = [
                dict(**terminal, job_id="worker_job_cleanup1"),
                dict(**terminal, job_id="worker_job_cleanup2"),
                dict(**common, status="queued", job_id="worker_job_waiting1"),
                dict(**common, status="queued", job_id="worker_job_waiting2"),
                dict(target_worker_id=other, status="queued", job_id="worker_job_another1",
                     job_type=jobs.JOB_TYPE_PREDICTOR),
            ]
            jobs._write_atomic(path, queue)
            ack = ["worker_job_cleanup1", "worker_job_another1"]
            with mock.patch.object(jobs, "load_queue", wraps=jobs.load_queue) as load, \
                 mock.patch.object(jobs, "_write_atomic", wraps=jobs._write_atomic) as write:
                state = jobs.heartbeat_queue_state(
                    path, worker_id=worker, cleaned_job_ids=ack, discarded_job_ids=ack,
                )
                load.assert_called_once_with(path)
                self.assertEqual(write.call_count, 1)
            self.assertEqual(state, {
                "claim_lanes": ["background"],
                "discard_job_ids": ["worker_job_cleanup2"],
                "cleanup_job_ids": ["worker_job_cleanup2"],
            })
            rows = jobs.load_queue(path)["jobs"]
            self.assertEqual(rows[0]["discard_status"], "acknowledged")
            self.assertEqual(rows[0]["worker_cleanup_status"], "complete")
            self.assertNotIn("worker_cleanup_status", rows[-1])
            jobs.create_claim_probe(path, worker_id=worker, worker_display_name="A")
            args = dict(cleaned_job_ids=[], discarded_job_ids=[])
            with mock.patch.object(jobs, "_write_atomic") as write:
                self.assertEqual(jobs.heartbeat_queue_state(path, worker_id=worker, **args)["claim_lanes"],
                                 ["background", "foreground"])
                self.assertEqual(jobs.heartbeat_queue_state(path, worker_id=other, **args)["claim_lanes"],
                                 ["foreground"])
                write.assert_not_called()

    def test_heartbeat_hint_only_advertises_recoverable_claims(self):
        jobs = mushroom_worker_jobs
        worker = "worker_aaaaaaaa"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"

            def lanes(at):
                with mock.patch.object(jobs, "utc_now", return_value=at):
                    return jobs.heartbeat_queue_state(
                        path, worker_id=worker, cleaned_job_ids=[], discarded_job_ids=[],
                    )["claim_lanes"]

            self.assertEqual(lanes("2026-07-19T12:00:00+00:00"), [])
            self.assertFalse(path.exists())
            jobs.create_claim_probe(path, worker_id=worker, worker_display_name="A")
            jobs.claim_next(path, worker_id=worker, claimed_at="2026-07-19T12:00:00+00:00",
                            lease_seconds=5, claim_token="old-token")
            before = path.read_bytes()
            self.assertEqual(lanes("2026-07-19T12:00:05+00:00"), [])
            self.assertEqual(lanes("2026-07-19T12:00:06+00:00"), ["foreground"])
            self.assertEqual(path.read_bytes(), before)
            job = jobs.claim_next(path, worker_id=worker, claimed_at="2026-07-19T12:00:06+00:00")
            self.assertEqual(job["assignment_revision"], 2)
            jobs.start_job(path, worker_id=worker, job_id=job["job_id"], claim_token=job["claim_token"],
                           started_at="2026-07-19T12:00:07+00:00")
            self.assertEqual(lanes("2026-07-19T12:01:00+00:00"), [])

    def test_expired_unstarted_claim_returns_to_same_worker_queue(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            mushroom_worker_jobs.create_claim_probe(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id="worker_job_12345678",
            )
            mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claimed_at="2026-07-19T12:00:00+00:00",
                lease_seconds=5,
                claim_token="old-token",
            )
            reclaimed = mushroom_worker_jobs.claim_next(
                path,
                worker_id="worker_aaaaaaaa",
                claimed_at="2026-07-19T12:00:06+00:00",
                lease_seconds=5,
                claim_token="new-token",
            )

        self.assertEqual(reclaimed["claim_token"], "new-token")
        self.assertEqual(reclaimed["assignment_revision"], 2)

    def test_invalid_worker_id_does_not_create_queue(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            with self.assertRaisesRegex(ValueError, "Worker ID"):
                mushroom_worker_jobs.create_claim_probe(
                    path,
                    worker_id="short",
                    worker_display_name="Worker",
                )
            self.assertFalse(path.exists())

    def test_full_update_reserves_linked_rebuild_and_training_together(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            rebuild_id = "worker_job_rebuildfull"
            training_id = "worker_job_trainingfull"
            mushroom_worker_jobs.create_candidate_rebuild(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": rebuild_id,
                    "job_spec_id": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "input_file_count": 7,
                    "input_size_bytes": 1234,
                },
                job_id=rebuild_id,
            )
            mushroom_worker_jobs.claim_next(
                path, lane="background", worker_id="worker_aaaaaaaa", claim_token="rebuild-secret"
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=rebuild_id,
                worker_id="worker_aaaaaaaa",
                claim_token="rebuild-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id=rebuild_id,
                worker_id="worker_aaaaaaaa",
                claim_token="rebuild-secret",
                status="complete",
                result={
                    "verification_status": "verified",
                    "comparison_status": "equivalent",
                    "verified_artifacts": 9,
                },
            )
            mushroom_worker_jobs.create_ml_train_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": training_id,
                    "features_digest": "sha256:" + "c" * 64,
                    "job_spec_id": "sha256:" + "d" * 64,
                },
                job_id=training_id,
                triggered_by_job_id=rebuild_id,
            )
            mushroom_worker_jobs.claim_next(
                path, lane="background", worker_id="worker_aaaaaaaa", claim_token="training-secret"
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=training_id,
                worker_id="worker_aaaaaaaa",
                claim_token="training-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id=training_id,
                worker_id="worker_aaaaaaaa",
                claim_token="training-secret",
                status="complete",
                result={"verification_status": "verified"},
            )

            rebuild, training = mushroom_worker_jobs.begin_full_update_promotion(
                path,
                rebuild_job_id=rebuild_id,
                training_job_id=training_id,
            )

            self.assertEqual(rebuild["promotion_status"], "promoting")
            self.assertEqual(training["promotion_status"], "promoting")

    def test_failed_multiversion_result_can_retry_without_new_job_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            job_id = "worker_job_multiretry"
            mushroom_worker_jobs.create_ml_multiversion_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": job_id,
                    "bundle_digest": "sha256:" + "a" * 64,
                    "files": [{"path": "job_spec.json", "size_bytes": 1, "sha256": "b" * 64}],
                },
                job_id=job_id,
                profile_keys=["biology_v3/core"],
            )
            mushroom_worker_jobs.claim_next(
                path, lane="background", worker_id="worker_aaaaaaaa", claim_token="retry-secret"
            )
            mushroom_worker_jobs.start_job(
                path,
                job_id=job_id,
                worker_id="worker_aaaaaaaa",
                claim_token="retry-secret",
            )
            mushroom_worker_jobs.finish_job(
                path,
                job_id=job_id,
                worker_id="worker_aaaaaaaa",
                claim_token="retry-secret",
                status="failed",
                error="HTTP Error 404: Not Found",
            )

            retried = mushroom_worker_jobs.retry_ml_multiversion_result(
                path, job_id=job_id
            )

            self.assertEqual(retried["status"], "queued")
            self.assertTrue(retried["result_retry"])
            self.assertEqual(retried["overall_percent"], 90)
            self.assertEqual(retried["assignment_revision"], 2)
            self.assertEqual(retried["job_id"], job_id)

    def test_multiversion_job_accepts_standard_snapshot_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            job_id = "worker_job_multisnapshot"
            job = mushroom_worker_jobs.create_ml_multiversion_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": job_id,
                    "bundle_digest": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "job_spec_id": "sha256:" + "c" * 64,
                    "input_file_count": 4,
                    "multiversion_spec": {
                        "kind": "mushroom_ml_multiversion_job",
                    },
                },
                job_id=job_id,
                profile_keys=["biology_v3/core"],
            )

        self.assertEqual(job["input_bundle"]["snapshot_id"], "sha256:" + "b" * 64)
        self.assertEqual(job["job_purpose"], "benchmark")
        self.assertEqual(job["profile_keys"], ["biology_v3/core"])
        self.assertFalse(job["promotion_eligible"])

    def test_multiversion_preparation_is_visible_before_bundle_is_ready(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            job_id = "worker_job_multiprepare"
            preparing = mushroom_worker_jobs.create_ml_multiversion_preparation(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                job_id=job_id,
                job_purpose="operational",
                profile_keys=["biology_v3/core"],
                triggered_by_job_id="worker_job_linkedtrain",
            )

            self.assertEqual(preparing["status"], "preparing")
            self.assertEqual(preparing["overall_percent"], 1)
            self.assertIsNone(
                mushroom_worker_jobs.claim_next(path, lane="background", worker_id="worker_aaaaaaaa")
            )

            queued = mushroom_worker_jobs.finalize_ml_multiversion_preparation(
                path,
                job_id=job_id,
                input_bundle={
                    "job_id": job_id,
                    "bundle_digest": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "job_spec_id": "sha256:" + "c" * 64,
                    "input_file_count": 4,
                    "multiversion_spec": {"kind": "mushroom_ml_multiversion_job"},
                },
            )

        self.assertEqual(queued["status"], "queued")
        self.assertEqual(queued["created_at"], preparing["created_at"])
        self.assertEqual(queued["input_bundle"]["snapshot_id"], "sha256:" + "b" * 64)

    def test_operational_multiversion_result_identity_is_enforced(self) -> None:
        job = {
            "job_type": mushroom_worker_jobs.JOB_TYPE_ML_MULTIVERSION,
            "job_purpose": "operational",
        }
        normalized = mushroom_worker_jobs._normalized_result(
            job,
            {
                "verification_status": "verified",
                "operational_candidate_trained": True,
                "operational_scope_id": "sha256:" + "a" * 64,
                "operational_plan_id": "sha256:" + "b" * 64,
            },
        )

        self.assertEqual(normalized["job_purpose"], "operational")
        self.assertTrue(normalized["operational_candidate_trained"])
        with self.assertRaisesRegex(ValueError, "does not match"):
            mushroom_worker_jobs._normalized_result(
                job,
                {
                    "operational_candidate_trained": False,
                    "operational_scope_id": "sha256:" + "a" * 64,
                    "operational_plan_id": "sha256:" + "b" * 64,
                },
            )

    def test_operational_multiversion_job_keeps_selected_complete_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            job_id = "worker_job_operationalmulti"
            job = mushroom_worker_jobs.create_ml_multiversion_job(
                path,
                worker_id="worker_aaaaaaaa",
                worker_display_name="Worker A",
                input_bundle={
                    "job_id": job_id,
                    "bundle_digest": "sha256:" + "a" * 64,
                    "snapshot_id": "sha256:" + "b" * 64,
                    "job_spec_id": "sha256:" + "c" * 64,
                    "input_file_count": 4,
                    "multiversion_spec": {
                        "kind": "mushroom_ml_multiversion_job",
                    },
                },
                job_id=job_id,
                job_purpose="operational",
                profile_keys=[
                    "biology_v3/core",
                    "biology_v3/common_idw_plus_physical_state",
                ],
                triggered_by_job_id="worker_job_linkedtrain",
            )

        self.assertEqual(job["job_purpose"], "operational")
        self.assertEqual(len(job["profile_keys"]), 2)
        self.assertTrue(job["promotion_eligible"])

    def test_benchmark_job_requires_selection_and_verified_report_identity(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "worker_jobs.json"
            with self.assertRaisesRegex(ValueError, "selected profiles"):
                mushroom_worker_jobs.create_ml_multiversion_job(
                    path,
                    worker_id="worker_aaaaaaaa",
                    worker_display_name="Worker A",
                    input_bundle={
                        "job_id": "worker_job_noprofiles",
                        "bundle_digest": "sha256:" + "a" * 64,
                    },
                    job_id="worker_job_noprofiles",
                )

        job = {
            "job_type": mushroom_worker_jobs.JOB_TYPE_ML_MULTIVERSION,
            "job_purpose": "benchmark",
        }
        normalized = mushroom_worker_jobs._normalized_result(
            job,
            {
                "verification_status": "verified_and_archived",
                "report_id": "sha256:" + "b" * 64,
                "benchmark_report_available": True,
                "operational_candidate_trained": False,
            },
        )
        self.assertTrue(normalized["benchmark_report_available"])
        self.assertEqual(normalized["report_id"], "sha256:" + "b" * 64)
        with self.assertRaisesRegex(ValueError, "report_id"):
            mushroom_worker_jobs._normalized_result(
                job, {"operational_candidate_trained": False}
            )

    def test_ml_training_result_persists_exact_verified_species_scope(self) -> None:
        normalized = mushroom_worker_jobs._normalized_result(
            {"job_type": mushroom_worker_jobs.JOB_TYPE_ML_TRAIN},
            {
                "verification_status": "verified",
                "trained_species_count": 2,
                "trained_species": ["boletus_edulis", "amanita_caesarea"],
                "result_manifest_id": "sha256:" + "a" * 64,
            },
        )

        self.assertEqual(
            normalized["trained_species"],
            ["boletus_edulis", "amanita_caesarea"],
        )
        with self.assertRaisesRegex(ValueError, "does not match"):
            mushroom_worker_jobs._normalized_result(
                {"job_type": mushroom_worker_jobs.JOB_TYPE_ML_TRAIN},
                {
                    "trained_species_count": 1,
                    "trained_species": ["boletus_edulis", "amanita_caesarea"],
                },
            )

    def test_precompute_heavy_payload_is_externalized_and_hydrated_on_demand(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "share" / "worker_jobs.json"
            derived = root / "media" / "worker"
            selections = {
                "boletus": [{"profile": "extended_weather", "padding": "x" * 200_000}]
            }
            with mock.patch.dict(
                os.environ,
                {"RAINMAPPER_MUSHROOM_WORKER_STORAGE_DIR": str(derived)},
            ):
                created = mushroom_worker_jobs.create_predictor_precompute_job(
                    path,
                    worker_id="worker_aaaaaaaa",
                    worker_display_name="Worker A",
                    identity=self.precompute_identity().as_dict(),
                    runtime_manifest=self.predictor_manifest(),
                    operational_selections=selections,
                    desired_revision=1,
                    job_id="worker_job_payload_test",
                )
                stored = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(
                    mushroom_worker_jobs.QUEUE_STORAGE_VERSION,
                    stored["storage_version"],
                )
                self.assertNotIn("runtime_manifest", stored["jobs"][0])
                self.assertNotIn("operational_selections", stored["jobs"][0])
                self.assertLess(path.stat().st_size, 20_000)
                payload_path = derived / "job-payloads" / f"{created['job_id']}.json"
                self.assertTrue(payload_path.is_file())

                claimed = mushroom_worker_jobs.claim_next(
                    path,
                    worker_id="worker_aaaaaaaa",
                    lane="background",
                    claim_token="payload-token",
                )
                hydrated = mushroom_worker_jobs.authorize_input_download(
                    path,
                    job_id=created["job_id"],
                    worker_id="worker_aaaaaaaa",
                    claim_token=str(claimed["claim_token"]),
                )
                self.assertEqual(self.predictor_manifest(), hydrated["runtime_manifest"])
                self.assertEqual(selections, hydrated["operational_selections"])

    def test_legacy_migration_discards_history_without_parsing_large_payloads(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / "share" / "worker_jobs.json"
            derived = root / "media" / "worker"
            path.parent.mkdir(parents=True)
            manifest = self.predictor_manifest()
            legacy = {
                "schema_version": mushroom_worker_jobs.SCHEMA_VERSION,
                "jobs": [
                    {
                        "job_id": "worker_job_terminal_old",
                        "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR,
                        "status": "complete",
                        "runtime_manifest": manifest,
                    },
                    {
                        "job_id": "worker_job_active_new",
                        "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR,
                        "status": "running",
                        "runtime_manifest": manifest,
                    },
                ],
            }
            path.write_text(json.dumps(legacy), encoding="utf-8")
            with mock.patch.dict(
                os.environ,
                {"RAINMAPPER_MUSHROOM_WORKER_STORAGE_DIR": str(derived)},
            ):
                with mock.patch.object(json, "loads", wraps=json.loads) as loads:
                    migrated = mushroom_worker_jobs.load_queue(path)
                self.assertEqual([], migrated["jobs"])
                loads.assert_not_called()
                stored = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(
                    mushroom_worker_jobs.QUEUE_STORAGE_VERSION,
                    stored["storage_version"],
                )
                self.assertFalse((derived / "job-payloads").exists())

    def test_prunes_only_superseded_terminal_history_after_activation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "jobs.json"
            queue = mushroom_worker_jobs.empty_queue()
            queue["jobs"] = [
                {
                    "job_id": "old-complete",
                    "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR_PRECOMPUTE,
                    "status": "complete",
                },
                {
                    "job_id": "old-failed",
                    "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR_PRECOMPUTE,
                    "status": "failed",
                },
                {
                    "job_id": "current-active",
                    "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR_PRECOMPUTE,
                    "status": "running",
                },
                {
                    "job_id": "unrelated",
                    "job_type": mushroom_worker_jobs.JOB_TYPE_PREDICTOR,
                    "status": "complete",
                },
            ]
            mushroom_worker_jobs._write_atomic(path, queue)

            result = mushroom_worker_jobs.prune_superseded_terminal_jobs(
                path,
                job_types={mushroom_worker_jobs.JOB_TYPE_PREDICTOR_PRECOMPUTE},
                keep_job_ids={"current-active"},
            )

            self.assertEqual(result["removed"], 2)
            self.assertEqual(
                {row["job_id"] for row in mushroom_worker_jobs.load_queue(path)["jobs"]},
                {"current-active", "unrelated"},
            )


if __name__ == "__main__":
    unittest.main()
