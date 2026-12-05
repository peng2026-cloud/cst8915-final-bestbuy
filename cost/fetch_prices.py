"""Fetch the Canada Central list prices (CAD, pay-as-you-go) used in the cost estimate
from the Azure Retail Prices API and save them to cost/prices_canadacentral.json."""
import json, time, urllib.parse, urllib.request
from pathlib import Path

QUERIES = {
    "vm": "serviceName eq 'Virtual Machines' and (armSkuName eq 'Standard_D2s_v3' or armSkuName eq 'Standard_E2s_v3' or armSkuName eq 'Standard_E2a_v4')",
    "disk": "serviceName eq 'Storage' and productName eq 'Premium SSD Managed Disks' and skuName eq 'P10 LRS'",
    "aks": "serviceName eq 'Azure Kubernetes Service'",
    "lb": "serviceName eq 'Load Balancer'",  # Standard Load Balancer is priced in region 'Global'

    "ip": "serviceName eq 'Virtual Network' and productName eq 'IP Addresses'",
    "servicebus": "serviceName eq 'Service Bus'",
    "cosmos": "serviceName eq 'Azure Cosmos DB'",
    "adx": "serviceName eq 'Azure Data Explorer'",
}
out = {}
for key, flt in QUERIES.items():
    url = "https://prices.azure.com/api/retail/prices?" + urllib.parse.urlencode(
        {"currencyCode": "CAD", "$filter": f"armRegionName eq '{'Global' if key == 'lb' else 'canadacentral'}' and type eq 'Consumption' and {flt}"})
    items = []
    while url:
        for attempt in range(5):
            try:
                data = json.load(urllib.request.urlopen(url, timeout=60)); break
            except Exception as e:
                time.sleep(5 * (attempt + 1))
        items += data["Items"]; url = data.get("NextPageLink")
    out[key] = [{k: i[k] for k in ("serviceName", "productName", "skuName", "meterName", "retailPrice", "unitOfMeasure", "effectiveStartDate")} for i in items]
    print(key, len(items)); time.sleep(2)
Path(__file__).with_name("prices_canadacentral.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
