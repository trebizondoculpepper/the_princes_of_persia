import unittest
from unittest.mock import MagicMock, patch

from image_generation import keychain as kc


class KeychainTests(unittest.TestCase):
    def setUp(self):
        self.api = MagicMock()
        replacement = patch.object(kc, "sec", self.api)
        replacement.start()
        self.addCleanup(replacement.stop)

    def test_copy(self):
        api = self.api
        api.SecItemCopyMatching.side_effect = [
            (-25300, None), (0, b"fixture"), (0, {api.kSecAttrSynchronizable: True})
        ]
        api.SecItemAdd.return_value = (0, None)
        kc.copy_to_sync()
        before, source, after = [
            call.args[0] for call in api.SecItemCopyMatching.call_args_list
        ]
        self.assertEqual(before, after)
        self.assertNotIn(api.kSecReturnData, before)
        self.assertTrue(before[api.kSecReturnAttributes])
        self.assertTrue(source[api.kSecReturnData])
        self.assertNotIn(api.kSecAttrSynchronizable, source)
        added = api.SecItemAdd.call_args.args[0]
        self.assertTrue(added[api.kSecAttrSynchronizable])
        self.assertTrue(added[api.kSecUseDataProtectionKeychain])
        self.assertEqual(added[api.kSecValueData], b"fixture")
        api.SecItemDelete.assert_not_called()
        api.SecItemUpdate.assert_not_called()

    def test_existing_or_inaccessible_destination_stops_before_reading_source(self):
        for result in [(0, {self.api.kSecAttrSynchronizable: True}), (-34018, None)]:
            self.api.SecItemCopyMatching.reset_mock()
            self.api.SecItemCopyMatching.return_value = result
            with self.assertRaises(kc.KeychainError):
                kc.copy_to_sync()
            self.api.SecItemCopyMatching.assert_called_once()
            self.api.SecItemAdd.assert_not_called()

    def test_add_failure_does_not_replace_or_disclose(self):
        for status in [-25299, -34018]:
            self.api.SecItemAdd.return_value = (status, None)
            with self.assertRaises(kc.KeychainError) as error:
                kc.save(b"fixture", sync=True)
            self.assertNotIn("fixture", str(error.exception))
            self.api.SecItemUpdate.assert_not_called()
            self.api.SecItemDelete.assert_not_called()

    def test_missing_sync_key_never_falls_back(self):
        self.api.SecItemCopyMatching.return_value = (-25300, None)
        with self.assertRaises(kc.KeychainError):
            kc.lookup(sync=True)
        self.api.SecItemCopyMatching.assert_called_once()

    def test_reject_blank(self):
        with self.assertRaises(ValueError):
            kc.save(b" ", sync=False)
        self.api.SecItemAdd.assert_not_called()
