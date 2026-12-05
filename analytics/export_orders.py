"""Export the orders that the running store wrote to Azure Cosmos DB, one row per order line.

Writes analytics/order_lines.csv and analytics/ingest_order_lines.kql (a KQL command that loads
the same rows into the Azure Data Explorer table OrderLines), and prints the Cosmos DB totals
that the KQL answer must match.

Usage (key read from Azure, never stored):
  COSMOS_KEY=$(az cosmosdb keys list -g BestBuyRG -n bestbuy-cosmos-pw --query primaryMasterKey -o tsv) \
  python analytics/export_orders.py
"""
import csv
import os
from pathlib import Path

from azure.cosmos import CosmosClient

ENDPOINT = "https://bestbuy-cosmos-pw.documents.azure.com:443/"
PARTITION = "bestbuy"
CATALOG = {  # product-service catalog (product-service-L8/src/data.rs)
    1: ("15-inch Laptop", "Computers"), 2: ("55-inch 4K TV", "TV and Home Theatre"),
    3: ("Smartphone 128 GB", "Phones"), 4: ("Noise-Cancelling Headphones", "Audio"),
    5: ("11-inch Tablet", "Computers"), 6: ("Smartwatch", "Wearables"),
    7: ("Bluetooth Speaker", "Audio"), 8: ("Game Console", "Gaming"),
    9: ("Mirrorless Camera", "Cameras"),
}
STATUS = {0: "Pending", 1: "Processing", 2: "Complete"}
here = Path(__file__).parent

container = (CosmosClient(ENDPOINT, os.environ["COSMOS_KEY"])
             .get_database_client("orderdb").get_container_client("orders"))
orders = list(container.query_items(
    "SELECT c.orderId, c.orderDate, c.status, c.items FROM c WHERE IS_DEFINED(c.orderDate)",
    partition_key=PARTITION))

rows = []
for o in orders:
    for it in o["items"]:
        name, category = CATALOG[it["productId"]]
        rows.append([o["orderId"], o["orderDate"], STATUS[o["status"]], it["productId"], name,
                     category, it["quantity"], round(it["price"], 2)])

with open(here / "order_lines.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["OrderId", "OrderDate", "Status", "ProductId", "Product", "Category", "Quantity", "UnitPrice"])
    w.writerows(rows)

values = ",\n".join(
    f'"{r[0]}", datetime({r[1]}), "{r[2]}", {r[3]}, "{r[4]}", "{r[5]}", {r[6]}, real({r[7]})' for r in rows)
(here / "ingest_order_lines.kql").write_text(
    ".set-or-replace OrderLines <|\n"
    "datatable(OrderId:string, OrderDate:datetime, Status:string, ProductId:int, Product:string,"
    " Category:string, Quantity:int, UnitPrice:real)\n[\n" + values + "\n]\n", encoding="utf-8")

# Ground truth from the source database, computed here without Kusto
revenue = {}
for r in rows:
    revenue[r[5]] = revenue.get(r[5], 0) + r[6] * r[7]
print(f"orders: {len(orders)}, order lines: {len(rows)}, total revenue: {sum(revenue.values()):.2f} CAD")
for cat, rev in sorted(revenue.items(), key=lambda x: -x[1]):
    print(f"  {cat:20s} {rev:12.2f}")
