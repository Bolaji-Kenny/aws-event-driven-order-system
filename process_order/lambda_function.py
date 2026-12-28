"""process-order — the consumer of Project 2 (a Lambda function).

Runs for every message in the orders queue. Each ORDER message is accepted or rejected,
and saved in the orders table. The table names come from the PRODUCTS_TABLE and
ORDERS_TABLE environment variables.

Student name: Azeez Kehinde Bolaji
"""

import json
import os

import boto3

# Given to you — do not change. This runs once, when Lambda loads the function.
dynamodb = boto3.resource("dynamodb")
products_table = dynamodb.Table(os.environ["PRODUCTS_TABLE"])
orders_table = dynamodb.Table(os.environ["ORDERS_TABLE"])


def get_product(product_id):
    """Returns the product with this id from the products table, or None if there is none."""
    # TODO: Chapter 9, §9.5 ("Reading One Item: get_item").
    response = products_table.get_item(
        Key={"product_id": product_id}
    )

    return response.get("Item")


def process_order(message):
    """Accepts or rejects one ORDER message and saves the result in the orders table."""
    # TODO: see "The consumer" in project2.md for the rules, in the order given there.
    product_id = message["product_id"]
    order_id = message["order_id"]
    customer = message["customer"]
    quantity = message["quantity"]

    status = "REJECTED"
    total = 0

    if quantity < 1:
        note = "invalid quantity"

    else:
        product = get_product(product_id)

        if product is None:
            note = "unknown product"

        elif quantity > product["quantity"]:
            note = f"only {product['quantity']} {product['name']} in stock"

        else:
            status = "ACCEPTED"
            total = product["price"] * quantity
            note = f"{quantity} x {product['name']}"

            product["quantity"] -= quantity
            products_table.put_item(Item=product)

    orders_table.put_item(
        Item={
            "order_id": order_id,
            "customer": customer,
            "product_id": product_id,
            "quantity": quantity,
            "status": status,
            "total": total,
            "note": note
        }
    )

    print(f"Order {order_id}: {status} ({note})")


def handle_message(body):
    """Decodes one message body and passes it to the function for its type."""
    # TODO: json.loads the body, then call process_order if message["type"] is "ORDER".
    message = json.loads(body)

    if message["type"] == "ORDER":
        process_order(message)

    else:
        print(f"Skipping message with unknown type: {message['type']}")


def lambda_handler(event, context):
    # TODO: loop over event["Records"] and call handle_message with each record's body.
    #       Skip bad messages (Chapter 10, §10.3, "When Something Goes Wrong").
    for record in event["Records"]:
        try:
            handle_message(record["body"])

        except ValueError as e:
            print(f"Skipping message that is not JSON: {e}")

        except KeyError as e:
            print(f"Skipping message with a missing field: {e}")
