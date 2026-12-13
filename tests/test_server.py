import socket
import unittest
from unittest.mock import patch, MagicMock
import server

class PortDetectionTests(unittest.TestCase):
    def test_virtual_adapter_connection_does_not_count_as_local_listener(self):
        def connect(address, timeout):
            if address[0] == '127.0.0.1':
                raise ConnectionRefusedError()
            return MagicMock()
        with patch.object(socket, 'create_connection', side_effect=connect):
            self.assertFalse(server.port_is_listening(8766, ['100.64.164.2']))

    def test_real_loopback_listener_is_still_protected(self):
        with patch.object(socket, 'create_connection', return_value=MagicMock()):
            self.assertTrue(server.port_is_listening(8766, []))

class DestroyerServingTests(unittest.TestCase):
    def test_ship_runtime_modules_are_served(self):
        for name in ('destroyer.js', 'ship-camera.js', 'naval-models.js', 'ambient-fleet.js', 'campaign.js', 'aircraft-systems.js', 'aircraft-stores.js', 'hangar-workshop.js', 'docs/aircraft-systems.md',
                     'imported-airframe.js', 'j16.js', 'naval-assets.js', 'assets/models/j16.glb', 'assets/models/j16.metadata.json', 'assets/models/fujian.glb', 'assets/models/fujian.metadata.json',
                     'assets/models/enterprise.glb', 'assets/models/enterprise.metadata.json', 'assets/models/burke.glb', 'assets/models/burke.metadata.json',
                     'assets/models/type052d.glb', 'assets/models/type052d.metadata.json',
                     'assets/models/j16-source/J-16.blend', 'assets/models/j16-source/COPYING',
                     'assets/models/f18-source/F-A-18C-flight.blend', 'assets/models/k7.glb',
                     'maps.js', 'assets/snowfield.jpg', 'assets/desert.jpg', 'assets/city-coast.jpg', 'quality.js', 'map-scenery.js', 'sea-ice.js', 'fa18.js', 'fa18-armament.js',
                     'missile-models.js', 'assets/models/missiles/missiles-game.glb', 'assets/models/missiles/missiles-game.metadata.json'):
            with self.subTest(name=name):
                self.assertIsNotNone(server.game_path('/' + name))

    def test_six_hangar_cards_and_flight_models_are_served(self):
        for aircraft in ('fa18c', 'j16', 'j20', 'j35', 'f35', 'f22'):
            with self.subTest(aircraft=aircraft):
                for folder, extension in [('models', 'glb'), ('hangar', 'png')]:
                    url = f'/assets/{folder}/{aircraft}.{extension}'
                    self.assertTrue(server.game_path(url).is_file())

    def test_required_aircraft_metadata_is_served_without_exposing_other_json(self):
        self.assertIsNotNone(server.game_path('/assets/models/fa18c.metadata.json'))
        self.assertIsNotNone(server.game_path('/assets/models/j16.metadata.json'))
        self.assertIsNotNone(server.game_path('/assets/models/missiles/missiles-game.metadata.json'))
        self.assertIsNone(server.game_path('/assets/models/missiles/missiles.metadata.json'))
        self.assertIsNone(server.game_path('/assets/models/unlisted.metadata.json'))

    def test_source_and_verification_stay_private(self):
        for name in ('README.md', 'tests/browser-destroyer.mjs', 'verification/destroyer/metrics.json', '.openai/hosting.json'):
            with self.subTest(name=name):
                self.assertIsNone(server.game_path('/' + name))

if __name__ == '__main__':
    unittest.main()
