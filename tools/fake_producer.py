
import argparse
import json
import os
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv()

sample_events = (
    "payment_intent.succeeded",
    "payment_intent.payment_failed",
    "invoice.paid",
    "invoice.payment_failed",
)

def choose_event():
    options = {}
    for i, event in enumerate(sample_events, start=1):
        options[str(i)] = event
        print(f"{i}. {event}")
    selected = input("Choose an event to send: ").split()
    if not selected or any(number not in options for number in selected):
        raise ValueError("Invalid selection")
    return [options[number] for number in dict.fromkeys(selected)]

def register_endpoint(client, customer_ref, url, event_types):
    return client.post(
        "v1/endpoints",
        json={
            "customer_ref": customer_ref,
            "url": url,
            "event_types": event_types,
        },
    )

def send_event(client, customer_ref, event_type, event_key, payload):
    return client.post(
        "v1/events",
        json={
            "customer_ref": customer_ref,
            "event_type": event_type,
            "event_key": event_key,
            "payload": payload,
        },
    )

def main():
    parser = argparse.ArgumentParser(description="Fake producer")
    commands = parser.add_subparsers(dest="command", required=True)

    register = commands.add_parser(
        "register", help="Save the customer webhook"
    )
    register.add_argument("customer_ref")
    register.add_argument("url")

    send = commands.add_parser("send", help="send the event")
    send.add_argument("customer_ref")
    send.add_argument("event_type", choices=sample_events)
    send.add_argument("event_key")
    send.add_argument("data_file", type=Path)

    args = parser.parse_args()

    api_key = os.getenv("HOOKFORGE_API_KEY")
    if not api_key:
        parser.error("set the hookforge api key")

    base_url = os.getenv(
        "HOOKFORGE_BASE_URL",
        "https://127.0.0.1:8000"
    )
    with httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=5.0,
    ) as client:
        if args.command == "register":
            try:
                event_types = choose_event()
            except ValueError as error:
                parser.error(str(error))

            response = register_endpoint(
                client, args.customer_ref, args.url, event_types
            )
        else:
            try:
                payload = json.loads(
                    args.data_file.read_text(encoding="utf-8-sig")
                )
            except (OSError, ValueError) as error:
                parser.error(f"cant read event data: {error}")

            if not isinstance(payload, dict):
                parser.error("the data must have json object")

            response = send_event(
                client,
                args.customer_ref,
                args.event_type,
                args.event_key,
                payload,
            )

    print(response.status_code, response.text)
    response.raise_for_status()

if __name__ == "__main__":
    main()
