"""Monthly cost estimate (CAD, Canada Central, pay-as-you-go list prices before credits)
for 10,000 orders per month, from cost/prices_canadacentral.json. Writes cost/estimate.md."""
import json
from pathlib import Path

here = Path(__file__).parent
P = json.loads((here / "prices_canadacentral.json").read_text(encoding="utf-8"))
H = 730  # hours in a month

def price(key, **match):
    for i in P[key]:
        if all(i[k] == v for k, v in match.items()):
            return i["retailPrice"]
    raise KeyError((key, match))

ORDERS = 10_000
vm_d2 = price("vm", productName="Virtual Machines DSv3 Series", meterName="D2s v3")
vm_e2 = price("vm", productName="Virtual Machines ESv3 Series", meterName="E2s v3")
p10 = price("disk", meterName="P10 LRS Disk")
ip = price("ip", meterName="Standard IPv4 Static Public IP")
lb_rules = price("lb", meterName="Standard Included LB Rules and Outbound Rules")
lb_gb = price("lb", meterName="Standard Data Processed")
sb_ops = price("servicebus", skuName="Basic", meterName="Basic Messaging Operations")
ru100 = price("cosmos", productName="Azure Cosmos DB", skuName="RUs", meterName="100 RU/s")
cosmos_gb = price("cosmos", productName="Azure Cosmos DB", skuName="RUs", meterName="Data Stored")
aks_std = price("aks", productName="Azure Kubernetes Service", skuName="Standard", meterName="Standard Uptime SLA")
adx_vm = price("vm", productName="Virtual Machines Eav4 Series", meterName="E2a v4/E2as v4")
adx_markup = price("adx", meterName="Standard Engine Cluster Markup")

rows = [
 ("AKS control plane", "Free tier, no uptime SLA", "730 h", 0.0),
 ("AKS nodes, masterpool", "1 x Standard_E2s_v3, Linux", f"730 h x {vm_e2}/h", H * vm_e2),
 ("AKS nodes, workerspool", "2 x Standard_D2s_v3, Linux", f"2 x 730 h x {vm_d2}/h", 2 * H * vm_d2),
 ("Node OS disks", "3 x Premium SSD P10 (128 GiB)", f"3 x {p10}/month", 3 * p10),
 ("Standard Load Balancer", "up to 5 rules, 10 GB processed", f"730 h x {lb_rules}/h + 10 GB x {lb_gb}", H * lb_rules + 10 * lb_gb),
 ("Public IP addresses", "3 x Standard static (store-front, store-admin, outbound)", f"3 x 730 h x {ip}/h", 3 * H * ip),
 ("Azure Service Bus", "Basic tier, queue orders", f"{ORDERS:,} orders x 3 operations = 0.03 M x {sb_ops}/M", ORDERS * 3 / 1e6 * sb_ops),
 ("Azure Cosmos DB for NoSQL", "400 RU/s provisioned, 1 GB stored", f"4 x 730 h x {ru100}/h + 1 GB x {cosmos_gb}", 4 * H * ru100 + cosmos_gb),
 ("Azure Data Explorer", "free cluster (100 GB, no SLA)", "free offer", 0.0),
 ("Docker Hub", "public images", "free plan, not an Azure service", 0.0),
]
total = sum(r[3] for r in rows)
alt = [
 ("AKS Standard tier (uptime SLA)", f"730 h x {aks_std}/h", H * aks_std),
 ("Cosmos DB free tier discount (first 1000 RU/s and 25 GB)", "applies to one account per subscription", -(4 * H * ru100 + cosmos_gb)),
 ("Drop the E2s_v3 masterpool node and its disk (two D2s_v3 nodes remain)", f"-(730 h x {vm_e2}/h + {p10})", -(H * vm_e2 + p10)),
 ("Azure Data Explorer Dev(No SLA) cluster, Standard_E2a_v4", f"730 h x ({adx_vm} VM + 2 vCores x {adx_markup} markup)", H * (adx_vm + 2 * adx_markup)),
]
md = ["| # | Service | Tier and size | Calculation (CAD) | Monthly cost (CAD) |", "|---|---|---|---|---:|"]
md += [f"| {n} | {s} | {t} | {c} | {('< 0.01' if 0 < v < 0.005 else f'{v:,.2f}')} |" for n, (s, t, c, v) in enumerate(rows, 1)]
md += [f"| | **Total** | | | **{total:,.2f}** |", "", "| # | Option | Calculation (CAD) | Change per month (CAD) |", "|---|---|---|---:|"]
md += [f"| {n} | {s} | {c} | {v:+,.2f} |" for n, (s, c, v) in enumerate(alt, 1)]
(here / "estimate.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
