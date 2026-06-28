#include <WiFi.h>
#include <PubSubClient.h>

const char* ssid = "Wahab";
const char* password = "wahab101";

// Laptop IP address
const char* mqtt_server = "192.168.43.117";

WiFiClient espClient;
PubSubClient client(espClient);

// GPIO PINS
#define BULB_RELAY 18
#define FAN_RELAY 19

// ======================================
// MQTT CALLBACK
// ======================================

void callback(char* topic, byte* payload, unsigned int length)
{
  String msg;

  for (int i = 0; i < length; i++)
  {
    msg += (char)payload[i];
  }

  String top = String(topic);

  Serial.print("Topic: ");
  Serial.println(top);

  Serial.print("Message: ");
  Serial.println(msg);

  // ======================================
  // BULB CONTROL
  // ======================================

  if (top == "home/bulb")
  {
    if (msg == "ON")
    {
      digitalWrite(BULB_RELAY, LOW);

      Serial.println("Bulb ON");
    }

    if (msg == "OFF")
    {
      digitalWrite(BULB_RELAY, HIGH);

      Serial.println("Bulb OFF");
    }
  }

  // ======================================
  // FAN CONTROL
  // ======================================

  if (top == "home/fan")
  {
    if (msg == "ON")
    {
      digitalWrite(FAN_RELAY, LOW);

      Serial.println("Fan ON");
    }

    if (msg == "OFF")
    {
      digitalWrite(FAN_RELAY, HIGH);

      Serial.println("Fan OFF");
    }
  }
}

// ======================================
// MQTT RECONNECT
// ======================================

void reconnect()
{
  while (!client.connected())
  {
    Serial.println("Connecting MQTT...");

    if (client.connect("ESP32Client"))
    {
      Serial.println("MQTT Connected");

      client.subscribe("home/bulb");
      client.subscribe("home/fan");
    }
    else
    {
      Serial.print("Failed MQTT, rc=");
      Serial.println(client.state());

      delay(2000);
    }
  }
}

// ======================================
// SETUP
// ======================================

void setup()
{
  pinMode(BULB_RELAY, OUTPUT);
  pinMode(FAN_RELAY, OUTPUT);

  // Relays OFF initially
  digitalWrite(BULB_RELAY, HIGH);
  digitalWrite(FAN_RELAY, HIGH);

  Serial.begin(115200);

  // ======================================
  // WIFI CONNECT
  // ======================================

  WiFi.begin(ssid, password);

  Serial.print("Connecting WiFi");

  while (WiFi.status() != WL_CONNECTED)
  {
    delay(500);

    Serial.print(".");
  }

  Serial.println("");
  Serial.println("WiFi Connected");

  Serial.print("ESP32 IP: ");
  Serial.println(WiFi.localIP());

  // ======================================
  // MQTT SETUP
  // ======================================

  client.setServer(mqtt_server, 1883);

  client.setCallback(callback);

  reconnect();
}

// ======================================
// LOOP
// ======================================

void loop()
{
  if (!client.connected())
  {
    reconnect();
  }

  client.loop();
}