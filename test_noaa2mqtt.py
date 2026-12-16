import unittest
from unittest import mock

from metar import Metar

import noaa2mqtt
from noaa2mqtt import mqtt_connection

KEWR_REPORT = "KEWR 162151Z 31012KT 10SM FEW250 03/M09 A3012"


class MqttConnectionTest(unittest.TestCase):
    def test_defaults_to_anonymous_plaintext_krypton(self):
        self.assertEqual(mqtt_connection({}), {"hostname": "krypton", "port": 1883})

    def test_credentials_and_tls(self):
        connection = mqtt_connection(
            {
                "MQTT_HOST": "krypton.i.thepromisedlan.club",
                "MQTT_PORT": "8883",
                "MQTT_USERNAME": "noaa2mqtt",
                "MQTT_PASSWORD": "hunter2",
                "MQTT_TLS": "true",
            }
        )

        self.assertEqual(
            connection,
            {
                "hostname": "krypton.i.thepromisedlan.club",
                "port": 8883,
                "auth": {"username": "noaa2mqtt", "password": "hunter2"},
                "tls": {},
            },
        )

    def test_tls_only_when_true(self):
        self.assertNotIn("tls", mqtt_connection({"MQTT_TLS": "yes"}))

    def test_invalid_port_fails_loudly(self):
        with self.assertRaises(ValueError):
            mqtt_connection({"MQTT_PORT": "not-a-port"})


class MainTest(unittest.TestCase):
    def test_publishes_observation_with_connection_from_env(self):
        env = {
            "MQTT_HOST": "krypton.i.thepromisedlan.club",
            "MQTT_PORT": "8883",
            "MQTT_USERNAME": "noaa2mqtt",
            "MQTT_PASSWORD": "hunter2",
            "MQTT_TLS": "true",
        }
        with mock.patch.object(
            noaa2mqtt, "fetch_metar", return_value=Metar.Metar(KEWR_REPORT)
        ), mock.patch.dict(noaa2mqtt.os.environ, env, clear=True), mock.patch.object(
            noaa2mqtt.publish, "single"
        ) as single:
            noaa2mqtt.main()

        topic, payload = single.call_args.args
        self.assertEqual(topic, "metar/observation/KEWR")
        self.assertIn('"temperature": 3.0', payload)
        self.assertEqual(single.call_args.kwargs, mqtt_connection(env))


if __name__ == "__main__":
    unittest.main()
