import tempfile
import unittest
from pathlib import Path

from config_layers import ConfigLayers, InvalidLayer


class ConfigTests(unittest.TestCase):
    def setUp(self):
        directory = self.enter_tempdir()
        self.defaults = directory / 'default.json'
        self.site = directory / 'site.json'
        self.defaults.write_text('{"http":{"port":8080,"timeout":30},"feature":true}')
        self.site.write_text('{"http":{"timeout":5},"feature":null}')
        self.publisher = ConfigLayers([('defaults', self.defaults), ('site', self.site)])

    def enter_tempdir(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        return Path(directory.name)

    def test_merge_delete_provenance_and_detached_snapshot(self):
        self.assertEqual(self.publisher.refresh(), 1)
        version, config, origins = self.publisher.snapshot()
        self.assertEqual(version, 1)
        self.assertEqual(config, {'http': {'port': 8080, 'timeout': 5}})
        self.assertEqual(origins, {('http', 'port'): 'defaults', ('http', 'timeout'): 'site'})
        config['http']['port'] = 1
        self.assertEqual(self.publisher.snapshot()[1]['http']['port'], 8080)
        self.assertEqual(self.publisher.refresh(), 1)

    def test_invalid_layer_keeps_previous_generation(self):
        self.publisher.refresh()
        previous = self.publisher.snapshot()
        self.defaults.write_text('{"new":true}')
        self.site.write_text('{"port":1,"port":2}')
        with self.assertRaisesRegex(InvalidLayer, 'layer site.*duplicate key'):
            self.publisher.refresh()
        self.assertEqual(self.publisher.snapshot(), previous)

    def test_scalar_replacement_clears_descendant_provenance(self):
        self.publisher.refresh()
        self.site.write_text('{"http":[80,443]}')
        self.assertEqual(self.publisher.refresh(), 2)
        self.assertEqual(self.publisher.snapshot()[2], {('http',): 'site', ('feature',): 'defaults'})
