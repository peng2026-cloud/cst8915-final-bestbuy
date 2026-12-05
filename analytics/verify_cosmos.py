"""Independent check: Cosmos DB computes the order count and revenue itself, for the same time window
as the export (orderDate up to the latest one in order_lines.csv). The numbers must equal the
Azure Data Explorer totals from revenue_by_category.kql.

Usage:
  COSMOS_KEY=$(az cosmosdb keys list -g BestBuyRG -n bestbuy-cosmos-pw --query primaryMasterKey -o tsv) \
  python analytics/verify_cosmos.py
"""
import csv
import os
from pathlib import Path

from azure.cosmos import CosmosClient

here = Path(__file__).parent
cutoff = max(r["OrderDate"] for r in csv.DictReader(open(here / "order_lines.csv", encoding="utf-8")))
container = (CosmosClient("https://bestbuy-cosmos-pw.documents.azure.com:443/", os.environ["COSMOS_KEY"])
             .get_database_client("orderdb").get_container_client("orders"))
params = [{"name": "@cutoff", "value": cutoff}]
orders = list(container.query_items(
    "SELECT VALUE COUNT(1) FROM c WHERE c.orderDate <= @cutoff", parameters=params, partition_key="bestbuy"))[0]
revenue = list(container.query_items(
    "SELECT VALUE SUM(i.quantity * i.price) FROM c JOIN i IN c.items WHERE c.orderDate <= @cutoff",
    parameters=params, partition_key="bestbuy"))[0]
print(f"cutoff {cutoff}: {orders} orders, {revenue:.2f} CAD")
