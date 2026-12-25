"""Offline contract tests for the synthetic Q21 gate."""

import hashlib
import unittest
from unittest.mock import Mock, call

from gate import check


SHA = "0123456789abcdefabcd" * 2
OUTPUT = b"Q21 synthetic output\n"
DIGEST = hashlib.sha256(OUTPUT).hexdigest()


def record(generation=1):
    return {
        "schema": "Q21-synthetic",
        "generation": generation,
        "approved": True,
        "stopped": False,
        "subject": "fixture-A",
        "digest": DIGEST,
    }


class Q21Tests(unittest.TestCase):
    def test_launch_and_acceptance_require_two_fresh_reads_each(self):
        for sha, generation in ((SHA, 1), ("a" * 40, 23)):
            with self.subTest(sha=sha, generation=generation):
                fetch = Mock(side_effect=[(sha, record(generation)) for _ in range(4)])
                self.assertIs(check(fetch, sha, generation), True)
                self.assertEqual(fetch.call_args_list, [call(), call()])
                self.assertIs(check(fetch, sha, generation, OUTPUT), True)
                self.assertEqual(fetch.call_args_list, [call()] * 4)

    def assert_bad_read_rejected(self, bad):
        for index in (0, 1):
            for result in (None, OUTPUT):
                with self.subTest(read=index + 1, result=result):
                    reads = [(SHA, record()), (SHA, record())]
                    reads[index] = bad
                    self.assertIs(check(Mock(side_effect=reads), SHA, 1, result), False)

    def test_stale_offline_or_malformed_response_on_either_read(self):
        for bad in (
            ("b" * 40, record()),
            (SHA, record(2)),
            ConnectionError("offline"),
            TimeoutError("offline"),
            None,
            (SHA,),
            (SHA, record(), "extra"),
            (SHA, None),
            (SHA, []),
            (SHA, list(record().items())),
        ):
            with self.subTest(response=bad):
                self.assert_bad_read_rejected(bad)

    def test_exact_record_keys(self):
        for key in record():
            with self.subTest(missing=key):
                incomplete = record()
                del incomplete[key]
                self.assert_bad_read_rejected((SHA, incomplete))
        self.assert_bad_read_rejected((SHA, dict(record(), extra=False)))

    def test_record_values_and_revocation_on_either_read(self):
        invalid = {
            "schema": ("Q21", "Q21-synthetic ", None),
            "generation": (True, False, 0, -1, 1.0, "1", None),
            "approved": (False, 1, "true", None),
            "stopped": (True, 0, "false", None),
            "subject": ("fixture-B", "fixture-A ", None),
            "digest": ("0" * 64, DIGEST.upper(), DIGEST + "\n", None),
        }
        for key, values in invalid.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    bad = record()
                    bad[key] = value
                    self.assert_bad_read_rejected((SHA, bad))

    def test_matching_reads_still_require_valid_expected_sha(self):
        for sha in (
            SHA.upper(), SHA[:-1], SHA + "0", SHA + "\n",
            "g" + SHA[1:], "", None, SHA.encode(),
        ):
            for result in (None, OUTPUT):
                with self.subTest(sha=sha, result=result):
                    fetch = Mock(side_effect=[(sha, record()), (sha, record())])
                    self.assertIs(check(fetch, sha, 1, result), False)

    def test_generation_must_be_valid_and_match_the_request(self):
        for expected, current in (
            (2, 1), (1, 2), (True, 1), (1.0, 1), (True, True),
            (False, False), (0, 0), (-1, -1), (1.0, 1.0), ("1", "1"), (None, None),
        ):
            for result in (None, OUTPUT):
                with self.subTest(expected=expected, current=current, result=result):
                    fetch = Mock(side_effect=[(SHA, record(current)) for _ in range(2)])
                    self.assertIs(check(fetch, SHA, expected, result), False)

    def test_only_exact_output_bytes_are_accepted(self):
        for result in (
            b"", OUTPUT[:-1], OUTPUT + b"\n", OUTPUT.replace(b"Q", b"q"),
            OUTPUT.decode(), bytearray(OUTPUT), memoryview(OUTPUT), False,
        ):
            with self.subTest(result=result):
                fetch = Mock(side_effect=[(SHA, record()), (SHA, record())])
                self.assertIs(check(fetch, SHA, 1, result), False)

    def test_matching_digest_cannot_authorize_different_output(self):
        other = b"Q21 synthetic output changed\n"
        digest = hashlib.sha256(other).hexdigest()
        fetch = Mock(side_effect=[(SHA, dict(record(), digest=digest)) for _ in range(2)])
        self.assertIs(check(fetch, SHA, 1, other), False)


if __name__ == "__main__":
    unittest.main()
