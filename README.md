# AWS Event-Driven Order Processing System

**Python · Amazon SQS · AWS Lambda · Amazon DynamoDB · Amazon CloudWatch**

PFC710 — Programming for Cloud | Seneca Polytechnic | Fall 2026

A small office supply order system built to demonstrate asynchronous processing on AWS. A Python command-line application submits order events to an SQS queue. An independent Lambda consumer validates each order, records the outcome, and updates product inventory when the order is accepted.

## Architecture

![Architecture: Python client, SQS, Lambda, DynamoDB and CloudWatch](event-driven-order-architecture.png)

1. The Python client serializes an order as JSON and sends it to the Standard SQS queue.
2. An SQS event source mapping delivers messages to the Lambda function (configured batch size: 1).
3. Lambda validates the quantity, product existence and available stock.
4. Lambda writes the order outcome to DynamoDB and updates stock for accepted orders.
5. The client reads products and order history from DynamoDB; CloudWatch captures the consumer's logs.

The client confirms submission rather than acceptance because processing is asynchronous.

## Project capabilities

- Menu-driven product browsing, order submission and order history grouped by status.
- UUID order identifiers and validated user input.
- Accepted and rejected orders recorded with totals and explanatory notes.
- Inventory changes handled by the consumer rather than by the client.
- Logging of accepted, rejected, invalid JSON, missing-field and unsupported event types.
- Configuration via environment variables instead of embedded resource identifiers or credentials.

## Local setup

Use Python 3 and a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Configure AWS access in your authorized environment using the normal AWS credential chain. Do not put secrets into source code.

Create the products and orders DynamoDB tables with string partition keys `product_id` and `order_id`. Seed the products table with items that contain `product_id`, `name`, `price` (number), and `quantity` (number). Use a Standard SQS queue. Deploy `process_order/lambda_function.py` to a Python Lambda function with appropriate IAM permissions and attach the SQS event source mapping. The original AWS Academy environment used us-east-1.

Set the Lambda environment variables `PRODUCTS_TABLE` and `ORDERS_TABLE`. For the local CLI:

```bash
export AWS_DEFAULT_REGION=us-east-1
export PRODUCTS_TABLE=products
export ORDERS_TABLE=orders
export QUEUE_URL='YOUR_AUTHORIZED_QUEUE_URL'
python order_client.py
```

The queue URL placeholder must be replaced with your own actual queue URL. This is a manual deployment guide; no infrastructure provisioning script is included. Cloud resources may incur charges.

## Validation

The original academic evidence includes screenshots of local handler tests, the CLI, CloudWatch and Lambda/SQS configuration. See [evidence summary](evidence/README.md).

Additional portfolio checks use simulated tables and a mocked SQS client, so they do not access AWS:

```bash
python -m unittest discover -s tests -v
```

## Current limitations and production improvements

This is an educational implementation, not a production order-processing service. It uses read/modify/write inventory updates and does not enforce idempotency for duplicate delivery. It reads only the first page of a DynamoDB scan. Unexpected JSON value types are not comprehensively validated. Production improvements would include DynamoDB conditional/transactional writes, idempotency, complete schema validation, pagination, dead-letter handling, least-privilege IAM and broader integration tests.

## Attribution and scope

Academic implementation by Kehinde Bolaji Azeez, based on course-provided starter materials and specifications. The portfolio README, architecture illustration and offline checks were added after the academic submission. The application logic is preserved; the student identification number was removed from the portfolio copies for privacy. The original course evidence and demonstration video remain private. Publish only material permitted by the course and institution, and retain applicable academic disclosures.
