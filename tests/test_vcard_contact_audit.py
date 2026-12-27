import unittest

from vcard_contact_audit import audit


GOOD = """BEGIN:VCARD
VERSION:4.0
FN:Example Person
EMAIL:person@example.test
END:VCARD
"""


class VCardAuditTests(unittest.TestCase):
    def test_valid_card(self):
        self.assertEqual(audit(GOOD), [])

    def test_folded_formatted_name(self):
        text = GOOD.replace("FN:Example Person", "FN:Example\n Person")
        self.assertEqual(audit(text), [])

    def test_unicode_line_separator_remains_in_property_value(self):
        text = GOOD.replace("EMAIL:person@example.test", "NOTE:first\u2028second\nEMAIL:person@example.test")
        self.assertEqual(audit(text), [])

    def test_vcard_4_version_must_immediately_follow_begin(self):
        text = GOOD.replace("VERSION:4.0\n", "PRODID:-//Example//EN\nVERSION:4.0\n")
        result = audit(text)
        self.assertTrue(any("VERSION:4.0 must immediately follow BEGIN:VCARD" in issue for issue in result))

    def test_vcard_3_version_may_follow_other_properties(self):
        text = "BEGIN:VCARD\nFN:Example Person\nVERSION:3.0\nEND:VCARD\n"
        self.assertEqual(audit(text), [])

    def test_missing_formatted_name(self):
        result = audit(GOOD.replace("FN:Example Person\n", ""))
        self.assertTrue(any("missing non-empty FN" in issue for issue in result))

    def test_unsupported_version(self):
        result = audit(GOOD.replace("VERSION:4.0", "VERSION:2.1"))
        self.assertTrue(any("supported VERSION" in issue for issue in result))

    def test_unclosed_card(self):
        result = audit(GOOD.replace("END:VCARD\n", ""))
        self.assertTrue(any("not closed" in issue for issue in result))

    def test_duplicate_uid_across_cards(self):
        card = GOOD.replace("EMAIL:person@example.test", "UID:contact-1\nEMAIL:person@example.test")
        result = audit(card + card)
        self.assertTrue(any("duplicate UID" in issue for issue in result))


if __name__ == "__main__":
    unittest.main()
