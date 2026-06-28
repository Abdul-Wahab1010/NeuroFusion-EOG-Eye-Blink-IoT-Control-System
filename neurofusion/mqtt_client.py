from dataclasses import dataclass
from datetime import datetime
import time

import paho.mqtt.client as mqtt

MQTT_KEEPALIVE = 60
MQTT_CONNECT_TIMEOUT_SECONDS = 5.0

@dataclass
class MqttStatus:
    broker: str
    port: int
    connected: bool = False
    last_topic: str = "-"
    last_message: str = "-"
    last_error: str = "-"
    last_publish_time: str = "-"


class NeuroFusionMqttClient:
    def __init__(self, broker, port, client_id="neurofusion-dashboard"):

        self.status = MqttStatus(
            broker=broker,
            port=int(port)
        )

        self._client = mqtt.Client(
            mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id
        )

        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect

    def connect(self) -> bool:
        try:
            self.status.connected = False
            self.status.last_error = "Connecting..."
            result_code = self._client.connect(
                self.status.broker,
                self.status.port,
                MQTT_KEEPALIVE
            )
            if result_code != mqtt.MQTT_ERR_SUCCESS:
                self.status.last_error = mqtt.error_string(result_code)
                return False

            self._client.loop_start()
            deadline = time.monotonic() + MQTT_CONNECT_TIMEOUT_SECONDS
            while time.monotonic() < deadline:
                if self.status.connected:
                    return True
                if self.status.last_error not in ("Connecting...", "-"):
                    return False
                time.sleep(0.05)

            self.status.last_error = "Timed out waiting for broker response."
            return False
        except Exception as exc:
            self.status.connected = False
            self.status.last_error = str(exc)
            return False

    def disconnect(self) -> None:
        self._client.disconnect()
        self._client.loop_stop()
        self.status.connected = False
        self.status.last_error = "Disconnected by user."

    def publish(self, topic: str, message: str) -> bool:
        if not self.status.connected:
            self.status.last_error = "MQTT client is not connected."
            return False

        result = self._client.publish(topic, message)
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            self.status.last_topic = topic
            self.status.last_message = message
            self.status.last_publish_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            self.status.last_error = "-"
            return True

        self.status.last_error = mqtt.error_string(result.rc)
        return False

    def _on_connect(
        self,
        client,
        userdata,
        flags,
        reason_code,
        properties=None
    ) -> None:
        if self._reason_code_ok(reason_code):
            self.status.connected = True
            self.status.last_error = "-"
            return

        self.status.connected = False
        self.status.last_error = f"Connection refused: {reason_code}"

    def _on_disconnect(
        self,
        client,
        userdata,
        disconnect_flags,
        reason_code,
        properties=None
    ) -> None:
        self.status.connected = False
        if not self._reason_code_ok(reason_code):
            self.status.last_error = f"Disconnected: {reason_code}"

    @staticmethod
    def _reason_code_ok(reason_code) -> bool:
        if reason_code == 0:
            return True
        value = getattr(reason_code, "value", None)
        if value == 0:
            return True
        try:
            return int(reason_code) == 0
        except (TypeError, ValueError):
            return str(reason_code).lower() == "success"
