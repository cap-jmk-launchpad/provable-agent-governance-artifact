import unittest

from policy_examples.grant_policy_reference import deploy_agent, grant_contains, policy_allow


class TestGrantPolicyReference(unittest.TestCase):
    def test_in_grant_ok(self) -> None:
        self.assertTrue(grant_contains(0, 0))
        self.assertTrue(policy_allow(0, 0))
        self.assertEqual(deploy_agent(0, 0), 0)

    def test_out_of_grant_rejected(self) -> None:
        self.assertFalse(grant_contains(1, 0))
        with self.assertRaises(PermissionError):
            deploy_agent(1, 0)


if __name__ == "__main__":
    unittest.main()