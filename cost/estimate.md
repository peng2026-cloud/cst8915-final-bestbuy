| # | Service | Tier and size | Calculation (CAD) | Monthly cost (CAD) |
|---|---|---|---|---:|
| 1 | AKS control plane | Free tier, no uptime SLA | 730 h | 0.00 |
| 2 | AKS nodes, masterpool | 1 x Standard_E2s_v3, Linux | 730 h x 0.209/h | 152.57 |
| 3 | AKS nodes, workerspool | 2 x Standard_D2s_v3, Linux | 2 x 730 h x 0.1589/h | 231.99 |
| 4 | Node OS disks | 3 x Premium SSD P10 (128 GiB) | 3 x 28.2177/month | 84.65 |
| 5 | Standard Load Balancer | up to 5 rules, 10 GB processed | 730 h x 0.0358/h + 10 GB x 0.0072 | 26.21 |
| 6 | Public IP addresses | 3 x Standard static (store-front, store-admin, outbound) | 3 x 730 h x 0.0072/h | 15.77 |
| 7 | Azure Service Bus | Basic tier, queue orders | 10,000 orders x 3 operations = 0.03 M x 0.0716/M | < 0.01 |
| 8 | Azure Cosmos DB for NoSQL | 400 RU/s provisioned, 1 GB stored | 4 x 730 h x 0.0126/h + 1 GB x 0.3937 | 37.19 |
| 9 | Azure Data Explorer | free cluster (100 GB, no SLA) | free offer | 0.00 |
| 10 | Docker Hub | public images | free plan, not an Azure service | 0.00 |
| | **Total** | | | **548.38** |

| # | Option | Calculation (CAD) | Change per month (CAD) |
|---|---|---|---:|
| 1 | AKS Standard tier (uptime SLA) | 730 h x 0.1431/h | +104.46 |
| 2 | Cosmos DB free tier discount (first 1000 RU/s and 25 GB) | applies to one account per subscription | -37.19 |
| 3 | Drop the E2s_v3 masterpool node and its disk (two D2s_v3 nodes remain) | -(730 h x 0.209/h + 28.2177) | -180.79 |
| 4 | Azure Data Explorer Dev(No SLA) cluster, Standard_E2a_v4 | 730 h x (0.1975 VM + 2 vCores x 0.1575 markup) | +374.12 |
