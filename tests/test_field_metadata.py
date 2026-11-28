import unittest

from packdelta.scan import _metadata


class FieldMetadataTests(unittest.TestCase):
    def test_literal_newline_in_description(self):
        raw = b'{"schemaVersion":1,"id":"example","version":"2","description":"one\ntwo"}'
        self.assertEqual(_metadata(raw)["version"], "2")

    def test_literal_newline_in_version_still_rejected(self):
        raw = b'{"schemaVersion":1,"id":"example","version":"1\n2"}'
        with self.assertRaises(ValueError):
            _metadata(raw)
