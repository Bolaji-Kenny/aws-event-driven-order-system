"""Office Supply Store client — Project 2.

A menu-driven program for an event-driven order system. It sends ORDER messages to an
SQS queue, and reads the products and orders tables in DynamoDB. It
never changes a table itself: the process-order Lambda function does that.

The queue URL and the table names come from the QUEUE_URL, PRODUCTS_TABLE, and
ORDERS_TABLE environment variables.

Student name: Azeez Kehinde Bolaji
"""

import json
import os
import uuid

import boto3

# Given to you — do not change.
MAX_QUANTITY = 1000


# ---------------------------------------------------------------------------
# Input helpers (no AWS) — write and test these first.
# ---------------------------------------------------------------------------

def read_number(prompt, low, high):
    """Asks until the user types a whole number from low to high, and returns it."""
    # TODO: use try/except ValueError around int(input(prompt)) (Chapter 7, §7.3).
    while True:
        try:
            number = int(input(prompt))

            if low <= number <= high:
                return number

            print(f"Enter a number from {low} to {high}.")

        except ValueError:
            print("Please enter a whole number.")


def read_text(prompt):
    """Asks until the user types something other than spaces, and returns it without
    the spaces at either end."""
    # TODO
    while True:
        text = input(prompt).strip()

        if text:
            return text

        print("Input cannot be empty.")


# ---------------------------------------------------------------------------
# AWS helpers.
# ---------------------------------------------------------------------------

def send_message(sqs, queue_url, message):
    """Sends one message (a dictionary) to the queue as JSON."""
    # TODO: Chapter 10, §10.2.
    sqs.send_message(
        QueueUrl=queue_url,
        MessageBody=json.dumps(message)
    )


def get_items(table):
    """Returns a list of every item in the table."""
    # TODO: Chapter 9, §9.5 ("Listing Every Item: scan").
    response = table.scan()
    return response["Items"]


# ---------------------------------------------------------------------------
# One function per menu option.
# ---------------------------------------------------------------------------

def show_products(products_table):
    """Prints every product, sorted by product id."""
    # TODO
    products = get_items(products_table)

    products = sorted(
        products,
        key=lambda product: product["product_id"]
    )

    print("\nPRODUCTS")
    print("-" * 45)
    print(f"{'ID':<8}{'Name':<15}{'Price':>10}{'Stock':>10}")
    print("-" * 45)

    for product in products:
        print(
            f"{product['product_id']:<8}"
            f"{product['name']:<15}"
            f"{product['price']:>10.2f}"
            f"{product['quantity']:>10}"
        )


def place_order(sqs, queue_url):
    """Reads an order from the user and sends it to the queue as an ORDER message."""
    # TODO
    customer = read_text("Enter customer name: ")
    product_id = read_text("Enter product ID: ").upper()
    quantity = read_number("Enter quantity: ", 1, MAX_QUANTITY)

    order_id = str(uuid.uuid4())
    message = {
        "type": "ORDER",
        "order_id": order_id,
        "customer": customer,
        "product_id": product_id,
        "quantity": quantity
    }

    send_message(sqs, queue_url, message)

    print(f"Order {order_id} submitted.")


def show_orders(orders_table):
    """Prints every order, grouped by status."""
    # TODO
    orders = get_items(orders_table)

    if not orders:
        print("No orders found.")
        return

    groups = {}

    for order in orders:
        status = order["status"]

        if status not in groups:
            groups[status] = []

        groups[status].append(order)

    for status, items in groups.items():
        print(f"\n{status} ORDERS")
        print("-" * 80)

        for order in items:
            print(
                f"Order ID: {order['order_id']} | "
                f"Customer: {order['customer']} | "
                f"Product: {order['product_id']} | "
                f"Quantity: {order['quantity']} | "
                f"Total: ${order['total']:.2f} | "
                f"Note: {order['note']}"
            )


def print_menu():
    """Prints the main menu."""
    print()
    print("=== Office Supply Store ===")
    print("1. Show products")
    print("2. Place an order")
    print("3. Show orders")
    print("0. Quit")


def main():
    # TODO 1: read QUEUE_URL, PRODUCTS_TABLE, and ORDERS_TABLE; if any of them is not
    #         set, print a message and return.
    # TODO 2: create the SQS client and the two DynamoDB tables.
    # TODO 3: show the menu and read a choice with read_number; repeat until the user
    #         chooses 0, calling the matching function for each choice.
    queue_url = os.getenv("QUEUE_URL")
    products_table_name = os.getenv("PRODUCTS_TABLE")
    orders_table_name = os.getenv("ORDERS_TABLE")

    if not queue_url or not products_table_name or not orders_table_name:
        print("Required environment variables are missing.")
        return

    # TODO 2: Create AWS clients and tables
    sqs = boto3.client("sqs")
    dynamodb = boto3.resource("dynamodb")

    products_table = dynamodb.Table(products_table_name)
    orders_table = dynamodb.Table(orders_table_name)

    # TODO 3: Display menu repeatedly
    while True:
        print_menu()
        choice = read_number("Enter choice: ", 0, 3)

        if choice == 1:
            show_products(products_table)

        elif choice == 2:
            place_order(sqs, queue_url)

        elif choice == 3:
            show_orders(orders_table)

        elif choice == 0:
            print("Goodbye!")
            break


if __name__ == "__main__":
    main()
