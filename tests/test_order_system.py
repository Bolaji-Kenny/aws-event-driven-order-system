"""Offline portfolio checks with simulated AWS tables; no AWS calls."""
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]


class FakeTable:
    def __init__(self, key, items=()):
        self.key = key
        self.items = {i[key]: copy.deepcopy(i) for i in items}

    def get_item(self, Key):
        item = self.items.get(Key[self.key])
        return {"Item": copy.deepcopy(item)} if item is not None else {}

    def put_item(self, Item):
        self.items[Item[self.key]] = copy.deepcopy(Item)

    def scan(self):
        return {"Items": copy.deepcopy(list(self.items.values()))}


def load_module(name, path, boto3):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"boto3": boto3}):
        spec.loader.exec_module(module)
    return module


class OrderTests(unittest.TestCase):
    def setUp(self):
        self.products = FakeTable("product_id", [
            {"product_id": "P100", "name": "stapler", "price": 12, "quantity": 5}
        ])
        self.orders = FakeTable("order_id")
        tables = {"products": self.products, "orders": self.orders}
        boto3 = SimpleNamespace(resource=lambda _: SimpleNamespace(Table=tables.get))
        with patch.dict(os.environ, {"PRODUCTS_TABLE": "products", "ORDERS_TABLE": "orders"}):
            self.consumer = load_module("consumer", ROOT / "process_order/lambda_function.py", boto3)
        self.client = load_module("client", ROOT / "order_client.py", boto3)

    def order(self, quantity=2, product="P100"):
        return {"type": "ORDER", "order_id": "test", "customer": "Example",
                "product_id": product, "quantity": quantity}

    def process(self, message):
        with contextlib.redirect_stdout(io.StringIO()):
            self.consumer.process_order(message)

    def test_accept_updates_stock_and_total(self):
        self.process(self.order())
        self.assertEqual(self.products.items["P100"]["quantity"], 3)
        self.assertEqual(self.orders.items["test"]["status"], "ACCEPTED")
        self.assertEqual(self.orders.items["test"]["total"], 24)

    def test_insufficient_stock(self):
        self.process(self.order(6))
        self.assertEqual(self.orders.items["test"]["status"], "REJECTED")
        self.assertEqual(self.products.items["P100"]["quantity"], 5)

    def test_unknown_product(self):
        self.process(self.order(product="P999"))
        self.assertEqual(self.orders.items["test"]["note"], "unknown product")

    def test_invalid_quantity(self):
        self.process(self.order(0))
        self.assertEqual(self.orders.items["test"]["note"], "invalid quantity")

    def test_bad_and_unknown_messages(self):
        event = {"Records": [{"body": "not JSON"}, {"body": "{}"},
                             {"body": '{"type":"REFUND"}'}]}
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            self.consumer.lambda_handler(event, None)
        for text in ["not JSON", "missing field", "unknown type"]:
            self.assertIn(text, log.getvalue())
        self.assertFalse(self.orders.items)

    def test_client_sends_json(self):
        sqs = Mock()
        self.client.send_message(sqs, "example-queue", self.order())
        req = sqs.send_message.call_args.kwargs
        self.assertEqual(req["QueueUrl"], "example-queue")
        self.assertEqual(json.loads(req["MessageBody"]), self.order())

    def test_client_retries_input(self):
        with patch("builtins.input", side_effect=["abc", "0", "2"]):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.client.read_number("Quantity", 1, 5), 2)

    def test_read_only_scan(self):
        self.assertEqual(self.client.get_items(self.products)[0]["product_id"], "P100")


if __name__ == "__main__":
    unittest.main()
