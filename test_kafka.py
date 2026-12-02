import json
import time
import uuid

from confluent_kafka import Consumer, Producer

BOOTSTRAP_SERVERS = "localhost:9092"
TOPIC = "retraits"


def main():
    consumer = Consumer({"bootstrap.servers": BOOTSTRAP_SERVERS,
        "group.id": f"test-kafka-{uuid.uuid4()}", "auto.offset.reset": "earliest",
        "enable.auto.commit": False})
    producer = Producer({"bootstrap.servers": BOOTSTRAP_SERVERS})
    event = {"test_id": str(uuid.uuid4()), "agent": "boulangere", "montant": 500, "temps_sim": 1}
    try:
        consumer.subscribe([TOPIC])
        producer.produce(TOPIC, json.dumps(event).encode("utf-8"))
        if producer.flush(10):
            raise RuntimeError("Le message Kafka n'a pas été livré")
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            message = consumer.poll(1)
            if message is None:
                continue
            if message.error():
                raise RuntimeError(str(message.error()))
            received = json.loads(message.value().decode("utf-8"))
            if received.get("test_id") == event["test_id"]:
                print("Kafka OK :", received)
                return
        raise TimeoutError("Message de test non reçu en 10 secondes")
    finally:
        consumer.close()


if __name__ == "__main__":
    main()
