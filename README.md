# CST8915 Final Project: A Cloud-Native Store for Best Buy

## 1. Overview

Who uses the store:

- Customers order electronics in the store front.
- Employees fulfil the orders in the admin site.
- The store manager sees which product category brings in the most revenue.

Azure services:

- Azure Kubernetes Service (AKS) runs the application.
- Azure Service Bus hands orders from the store to the fulfilment service.
- Azure Cosmos DB keeps the orders and their status.
- Azure Data Explorer answers the sales question.

## 2. Manager pitch

- YouTube: *link to be added*

### 2.1 Order demo

- **Terminal**
  - run:

    ```powershell
    kubectl get pods
    ```

  - check: the six services are Running

  ![kubectl get pods shows six services running](docs/demo/1-pods.png)
- **[Open store-front](http://20.237.175.232/)**
  - click **Add to Cart** under **15-inch Laptop, 16 GB RAM, 512 GB SSD** (1099.99)
  - click **Add to Cart** under **Smartphone, 128 GB, Unlocked** (799.99)
  - click **Cart (2)**
  - click **Checkout**
  - click **OK**

  ![store-front cart with two products and the Checkout button](docs/demo/2-cart.png)
- **[Open the Service Bus queue](https://portal.azure.com/#@/resource/subscriptions/438b7dea-267c-4f39-9b53-d5965181eb79/resourceGroups/BestBuyRG/providers/Microsoft.ServiceBus/namespaces/bestbuy-sb-pw/queues/orders/overview)**
  - click **Refresh**
  - check: Active = 1

  ![Service Bus queue orders with one active message](docs/demo/3-queue-1.png)
- **[Open store-admin](http://168.62.223.95/)**
  - click **Orders**
  - check: the new order is the last row, total 1899.98
  - do not click the order yet; go to the Service Bus queue tab

  ![store-admin Orders page with the new order](docs/demo/4-orders.png)
- **Service Bus queue tab**
  - click **Refresh**
  - check: Active = 0

  ![Service Bus queue orders back to zero active messages](docs/demo/4-queue-0.png)
- **[Open Cosmos DB Data Explorer](https://portal.azure.com/#@/resource/subscriptions/438b7dea-267c-4f39-9b53-d5965181eb79/resourceGroups/BestBuyRG/providers/Microsoft.DocumentDB/databaseAccounts/bestbuy-cosmos-pw/DataExplorerBlade)**
  - click **orders** under **orderdb**
  - click **New SQL Query**
  - paste:

    ```sql
    SELECT TOP 1 c.orderId, c.status, c.orderDate, c.items FROM c ORDER BY c._ts DESC
    ```

  - click **Execute Query**
  - check: `status` 0
  - go back to the store-admin tab

  ![Cosmos DB query result with status 0](docs/demo/5-cosmos-pending.png)
- **store-admin tab**
  - click the new order ID
  - click **Complete Order**
  - click **OK**

  ![store-admin order detail with the Complete Order button](docs/demo/6-complete-order.png)
- **Cosmos DB tab**
  - click **Execute Query**
  - check: `status` 2

  ![Cosmos DB query result with status 2](docs/demo/7-cosmos-complete.png)

### 2.2 Analytics demo

- **Manager question: which product category brings in the most revenue?**
- **Answer**
  - [open Data Explorer](https://dataexplorer.azure.com/clusters/kvc-5x6rjmpw06400ssk0z.southcentralus/databases/BestBuySales)
  - click in the query editor
  - press **Ctrl+A**
  - paste:

    ```kusto
    OrderLines | summarize Orders = dcount(OrderId), Units = sum(Quantity), Revenue = round(sum(Quantity * UnitPrice), 2) by Category | order by Revenue desc
    ```

  - click **Run**
  - check: Computers is the first row, 36,199.47
  - check: Audio has the most units, 63

  ![Data Explorer revenue by category](docs/demo/8-revenue.png)
- **Proof**
  - [open Cosmos DB Data Explorer](https://portal.azure.com/#@/resource/subscriptions/438b7dea-267c-4f39-9b53-d5965181eb79/resourceGroups/BestBuyRG/providers/Microsoft.DocumentDB/databaseAccounts/bestbuy-cosmos-pw/DataExplorerBlade)
  - click **orders** under **orderdb**
  - click **New SQL Query**
  - paste:

    ```sql
    SELECT VALUE SUM(i.quantity * i.price) FROM c JOIN i IN c.items WHERE i.productId IN (1, 5) AND c.orderDate <= "2026-12-05T22:12:48.037Z"
    ```

  - click **Execute Query**
  - check: 36199.47, the same as Computers in Data Explorer

  ![Cosmos DB revenue of Computers](docs/demo/9-cosmos-computers.png)

### 2.3 Design and cost

- **[Open 4.1](#41-azure-service-choices)**
  - check row 1: AKS Free tier; Standard tier adds an uptime SLA for 104.46 CAD a month
  - check row 2: Service Bus Basic, one queue; Standard once a second subscriber is added
  - check row 3: Cosmos DB provisioned with free tier; serverless has no free tier
  - check row 4: Data Explorer free cluster; a paid cluster costs 374.12 CAD a month
- **[Open 4.2](#42-monthly-cost-at-10000-orders-per-month)**
  - check: Canada Central, 10,000 orders a month
  - check: total 548.38 CAD a month
  - check: nodes and disks are 86% of the bill
  - check: pilot with options 1, 2 and 3: 434.86 CAD a month

## 3. Architecture diagram

![Architecture of the Best Buy store on Azure](docs/architecture.png)

Four chains, following the step numbers in the diagram. Each action is written as a verb and its object; the label from the diagram follows in brackets.

- **Customer**
  - (1) store-front → send order (`POST /order`) → order-service
  - (2) order-service → queue order (AMQP send) → Service Bus queue `orders`
- **Employee**
  - (3) Service Bus → deliver order (AMQP receive) → makeline-service
  - (4) makeline-service → save order as Pending (`CreateItem`) → Cosmos DB
  - (5) makeline-service → return orders (`GET /order/fetch`) → store-admin
  - (6) store-admin → complete order (`PUT /order`) → makeline-service
  - (7) makeline-service → update order to Complete (`PatchItem`) → Cosmos DB
- **Store manager**
  - (8) Cosmos DB → copy orders (`.set-or-replace`) → Data Explorer
  - (9) Data Explorer → return revenue by category (KQL query) → store manager
- **Developer**
  - (10) developer → push code (`git push`) → GitHub Actions
  - (11) GitHub Actions → push image (`docker push`) → Docker Hub
  - (12) GitHub Actions → update deployment (`kubectl set image`) → AKS
  - (13) Docker Hub → send image (image pull) → AKS

Configuration:

- The ConfigMap [`bestbuy-config`](Deployment%20Files/config-map.yaml) holds the endpoints and names; the Secret [`bestbuy-secrets`](Deployment%20Files/secrets.example.yaml) holds the Service Bus and Cosmos DB keys.

## 4. Design and pricing rationale

### 4.1 Azure service choices

| # | Requirement | Technology | Why | Trade-off considered | Sizing | Source |
|---|---|---|---|---|---|---|
| 1 | Run the containers | AKS, Free tier, 1 x Standard_E2s_v3 + 2 x Standard_D2s_v3 | The Free tier charges nothing for cluster management and is meant for "development and test environments, learning, evaluation, and non-production workloads", which is what a prototype is. | The Standard tier adds a financially backed uptime SLA for 104.46 CAD per month; Best Buy should switch to it before real customers use the store. | 8 deployments, one replica each | [Microsoft, 2026d, “AKS pricing tiers comparison” section, table](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers#:~:text=Development%20and%20test%20environments%2C%20learning); [Microsoft, 2026d, “AKS pricing tiers comparison” section, table](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers#:~:text=Production%20workloads%20requiring%20uptime%20SLA%20coverage) |
| 2 | Hand orders to fulfilment asynchronously | Azure Service Bus, Basic tier, queue `orders` | The store needs one queue and nothing else, and Basic "supports queues only". | Standard "adds topics and subscriptions, sessions, transactions, and duplicate detection". Duplicate detection would protect against a resent order; it becomes worth paying for when a second subscriber (for example email receipts) is added. | 30,000 operations per month | [Microsoft, 2026c, “Choosing a tier” section, para. 2](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging#:~:text=Supports%20queues%20only); [Microsoft, 2026c, “Choosing a tier” section, para. 3](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging#:~:text=Adds%20topics%20and%20subscriptions) |
| 3 | Keep orders and their status | Azure Cosmos DB for NoSQL, 400 RU/s provisioned on the container, free tier on | With free tier on, "you get the first 1000 RU/s and 25 GB of storage in the account for free", so the prototype database costs nothing. | Serverless suits "intermittent or unpredictable traffic", which fits a store with about 14 orders an hour, but "free tier is currently not available for serverless accounts". Provisioned also gives the store "predictable performance" during sales peaks. | 400 RU/s, 1 GB | [Microsoft, 2026a, “Azure Cosmos DB lifetime free tier” section, para. 1](https://learn.microsoft.com/en-us/azure/cosmos-db/free-tier#:~:text=you%20get%20the%20first%201000%20RU%2Fs%20and%2025%20GB); [Microsoft, 2026a, “Azure Cosmos DB lifetime free tier” section, note](https://learn.microsoft.com/en-us/azure/cosmos-db/free-tier#:~:text=Free%20tier%20is%20currently%20not%20available%20for%20serverless%20accounts); [Microsoft, 2026e, “Detailed comparison” section, table](https://learn.microsoft.com/en-us/azure/cosmos-db/throughput-serverless#:~:text=Workloads%20with%20intermittent%20or%20unpredictable%20traffic) |
| 4 | Answer the manager's question | Azure Data Explorer, free cluster | The free cluster needs no subscription, and Microsoft grants its use "at no charge for commercial or non-commercial use for a period of one year". Its storage of about 100 GB is far more than the store needs: the 182 order lines take about 16 KB. | Free clusters "are excluded from all service level agreements". A paid Dev(No SLA) cluster costs 374.12 CAD per month; that money is better spent once Best Buy needs the data in its own subscription. | 182 rows today | [Microsoft, 2026g, “What is a free Azure Data Explorer cluster?” section, para. 3](https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free#:~:text=at%20no%20charge%20for%20commercial%20or%20non%2Dcommercial%20use); [Microsoft, 2026g, “Specifications” section, table](https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free#:~:text=Storage%20%28uncompressed%29); [Microsoft, 2026g, “Disclaimer” section, para. 2](https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free#:~:text=are%20excluded%20from%20all%20service%20level%20agreements) |

### 4.2 Monthly cost at 10,000 orders per month

Region and prices:

- The estimate is for Canada Central, the region a Canadian store would choose. The prototype itself runs in West US on the student subscription.
- Prices are pay-as-you-go list prices in CAD before any credit, read from the Azure Retail Prices API on 2026-12-05 by [cost/fetch_prices.py](cost/fetch_prices.py) and saved in [cost/prices_canadacentral.json](cost/prices_canadacentral.json) ([Microsoft, 2026b, “Azure Retail Prices overview” section, para. 1](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices#:~:text=get%20retail%20prices%20for%20all%20Azure%20services)).

Assumptions:

- Every resource runs 730 hours a month.
- Each order costs three Service Bus operations: send, receive and settle.
- One order is about 1 KB in Cosmos DB, so 10,000 orders take about 10 MB and the bill rounds up to 1 GB.
- The Load Balancer processes 10 GB a month.
- ai-service calls the OpenAI API, which is not an Azure service and is left out.

| # | Service | Tier and size | Calculation (CAD) | Monthly cost (CAD) | Source |
|---|---|---|---|---:|---|
| 1 | AKS control plane | Free tier, no uptime SLA | 730 h | 0.00 | [Microsoft, 2026d, “AKS pricing tiers comparison” section, table](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers#:~:text=Free%20cluster%20management) |
| 2 | AKS nodes, masterpool | 1 x Standard_E2s_v3, Linux | 730 h x 0.209/h | 152.57 | [meter](cost/prices_canadacentral.json) `E2s v3` |
| 3 | AKS nodes, workerspool | 2 x Standard_D2s_v3, Linux | 2 x 730 h x 0.1589/h | 231.99 | [meter](cost/prices_canadacentral.json) `D2s v3` |
| 4 | Node OS disks | 3 x Premium SSD P10 (128 GiB) | 3 x 28.2177/month | 84.65 | [meter](cost/prices_canadacentral.json) `P10 LRS Disk` |
| 5 | Standard Load Balancer | up to 5 rules, 10 GB processed | 730 h x 0.0358/h + 10 GB x 0.0072 | 26.21 | [meters](cost/prices_canadacentral.json) `Standard Included LB Rules and Outbound Rules`, `Standard Data Processed` |
| 6 | Public IP addresses | 3 x Standard static (store-front, store-admin, outbound) | 3 x 730 h x 0.0072/h | 15.77 | [meter](cost/prices_canadacentral.json) `Standard IPv4 Static Public IP` |
| 7 | Azure Service Bus | Basic tier, queue orders | 10,000 orders x 3 operations = 0.03 M x 0.0716/M | < 0.01 | [meter](cost/prices_canadacentral.json) `Basic Messaging Operations` |
| 8 | Azure Cosmos DB for NoSQL | 400 RU/s provisioned, 1 GB stored | 4 x 730 h x 0.0126/h + 1 GB x 0.3937 | 37.19 | [meters](cost/prices_canadacentral.json) `100 RU/s`, `Data Stored` |
| 9 | Azure Data Explorer | free cluster (100 GB, no SLA) | free offer | 0.00 | [Microsoft, 2026g, “What is a free Azure Data Explorer cluster?” section, para. 3](https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free#:~:text=at%20no%20charge%20for%20commercial%20or%20non%2Dcommercial%20use) |
| | **Total** | | | **548.38** | [cost/estimate.py](cost/estimate.py), [cost/estimate.md](cost/estimate.md) |

- The nodes and their disks are 86% of the bill.
- The order volume barely moves the bill: 10,000 orders a month is about 14 orders an hour.

| # | Option | Calculation (CAD) | Change per month (CAD) | Source |
|---|---|---|---:|---|
| 1 | AKS Standard tier (uptime SLA) | 730 h x 0.1431/h | +104.46 | [meter](cost/prices_canadacentral.json) `Standard Uptime SLA` |
| 2 | Cosmos DB free tier discount (first 1000 RU/s and 25 GB) | applies to one account per subscription | -37.19 | [Microsoft, 2026a, “Azure Cosmos DB lifetime free tier” section, para. 1](https://learn.microsoft.com/en-us/azure/cosmos-db/free-tier#:~:text=you%20get%20the%20first%201000%20RU%2Fs%20and%2025%20GB) |
| 3 | Drop the E2s_v3 masterpool node and its disk (two D2s_v3 nodes remain) | -(730 h x 0.209/h + 28.2177) | -180.79 | [meters](cost/prices_canadacentral.json) `E2s v3`, `P10 LRS Disk` |
| 4 | Azure Data Explorer Dev(No SLA) cluster, Standard_E2a_v4 | 730 h x (0.1975 VM + 2 vCores x 0.1575 markup) | +374.12 | [meters](cost/prices_canadacentral.json) `E2a v4/E2as v4`, `Standard Engine Cluster Markup` |

Recommendation for a pilot:

- Take the table total with options 1, 2 and 3: 548.38 + 104.46 - 37.19 - 180.79 = 434.86 CAD per month.
- This gives an uptime SLA, and two nodes so that one can be upgraded while the other serves.

## 5. Business analytics

Question:

- Which product category brings in the most revenue?
- The answer tells the manager where to put floor space, stock and promotions.

Data:

- The orders that the running store wrote to Cosmos DB.
- [analytics/export_orders.py](analytics/export_orders.py) turns each order into one row per product and maps the product to its category.
- It writes [analytics/order_lines.csv](analytics/order_lines.csv) and the command [analytics/ingest_order_lines.kql](analytics/ingest_order_lines.kql).
- That command uses `.set-or-replace`, where the "data replaces the data in the table" ([Microsoft, 2026f, “Ingest from query” section, table](https://learn.microsoft.com/en-us/kusto/management/data-ingestion/ingest-from-query?view=azure-data-explorer#:~:text=Data%20replaces%20the%20data%20in%20the%20table)), so loading again never counts an order twice.

Query ([analytics/revenue_by_category.kql](analytics/revenue_by_category.kql)):

```kusto
OrderLines
| summarize Orders = dcount(OrderId), Units = sum(Quantity), Revenue = round(sum(Quantity * UnitPrice), 2) by Category
| order by Revenue desc
```

Result, for the orders up to 2026-12-05 22:12:48 UTC:

| Category | Orders | Units | Revenue (CAD) | Source |
|---|---:|---:|---:|---|
| Computers | 33 | 53 | 36,199.47 | revenue query in Data Explorer |
| Cameras | 18 | 30 | 29,999.70 | revenue query in Data Explorer |
| Phones | 22 | 35 | 27,999.65 | revenue query in Data Explorer |
| TV and Home Theatre | 24 | 31 | 20,149.69 | revenue query in Data Explorer |
| Gaming | 22 | 28 | 18,199.72 | revenue query in Data Explorer |
| Audio | 32 | 63 | 15,889.37 | revenue query in Data Explorer |
| Wearables | 23 | 33 | 9,899.67 | revenue query in Data Explorer |

- Computers (laptops and tablets) earn the most.
- Audio sells the most units but ranks sixth in revenue, because headphones and speakers are cheaper.

How I know the result is correct:

| # | Check | Computed by | Orders | Revenue (CAD) | Source |
|---|---|---|---:|---:|---|
| 1 | Data Explorer totals | Kusto | 90 | 158,337.27 | second query in [revenue_by_category.kql](analytics/revenue_by_category.kql) |
| 2 | Totals from the exported rows | Python | 90 | 158,337.27 | [export_orders.py](analytics/export_orders.py) |
| 3 | `COUNT(1)` and `SUM(i.quantity * i.price)` over the same time window | Cosmos DB itself | 90 | 158,337.27 | [verify_cosmos.py](analytics/verify_cosmos.py) |

- The per-category revenue from Python matches the Kusto result line by line.
- Cosmos DB computes the Computers revenue itself ([computers_revenue_cosmos.sql](analytics/computers_revenue_cosmos.sql)): 36,199.47, the same as Kusto.
- Revenue uses the price stored with each order, and every order uses the catalog price, so a category's revenue can also be checked by hand: Cameras is one product at 999.99, and 30 units x 999.99 = 29,999.70.

## 6. Deployment instructions

- In Git Bash, run `export MSYS_NO_PATHCONV=1` first (see section 9).

1. Create the resource group, the cluster and the two node pools:

   ```bash
   az group create -n BestBuyRG -l westus
   az aks create -g BestBuyRG -n BestBuyCluster --tier free --nodepool-name masterpool --node-count 1 --node-vm-size Standard_E2s_v3 --generate-ssh-keys
   az aks nodepool add -g BestBuyRG --cluster-name BestBuyCluster -n workerspool --node-count 2 --node-vm-size Standard_D2s_v3
   az aks get-credentials -g BestBuyRG -n BestBuyCluster
   ```

2. Create the Service Bus queue with one key that can only send and one that can only listen:

   ```bash
   az servicebus namespace create -g BestBuyRG -n bestbuy-sb-pw --sku Basic
   az servicebus queue create -g BestBuyRG --namespace-name bestbuy-sb-pw -n orders
   az servicebus queue authorization-rule create -g BestBuyRG --namespace-name bestbuy-sb-pw --queue-name orders -n sender --rights Send
   az servicebus queue authorization-rule create -g BestBuyRG --namespace-name bestbuy-sb-pw --queue-name orders -n listener --rights Listen
   ```

3. Create the Cosmos DB account with free tier, the database and the container (makeline-service does not create the container):

   ```bash
   az cosmosdb create -g BestBuyRG -n bestbuy-cosmos-pw --enable-free-tier true
   az cosmosdb sql database create -g BestBuyRG -a bestbuy-cosmos-pw -n orderdb
   az cosmosdb sql container create -g BestBuyRG -a bestbuy-cosmos-pw -d orderdb -n orders -p /storeId --throughput 400
   ```

4. Fill in the Secret and deploy:
   - Copy `Deployment Files/secrets.example.yaml` to `Deployment Files/secrets.yaml` (ignored by Git).
   - Fill in the keys from `az servicebus queue authorization-rule keys list ... --query primaryKey` and `az cosmosdb keys list ... --query primaryMasterKey`.
   - Apply the configuration and the application:

   ```bash
   kubectl apply -f "Deployment Files/config-map.yaml"
   kubectl apply -f "Deployment Files/secrets.yaml"
   kubectl apply -f "Deployment Files/bestbuy-all-in-one.yaml"
   kubectl get svc store-front store-admin
   ```

5. Set up the pipelines:
   - Save the base64 kubeconfig as `$HOME/final-kubeconfig.b64`.
   - Run [scripts/set-fork-settings.ps1](scripts/set-fork-settings.ps1) with `gh` signed in as the repository owner.
   - It enables Actions in the eight component repositories and sets the secrets `DOCKER_USERNAME`, `DOCKER_PASSWORD`, `KUBE_CONFIG_DATA` and the variables `DOCKER_IMAGE_NAME`, `DEPLOYMENT_NAME`, `CONTAINER_NAME`.

6. Run the analytics:
   - Create a free cluster with a database `BestBuySales`.
   - Export the orders:

   ```bash
   COSMOS_KEY=$(az cosmosdb keys list -g BestBuyRG -n bestbuy-cosmos-pw --query primaryMasterKey -o tsv) python analytics/export_orders.py
   ```

   - Run `analytics/ingest_order_lines.kql` and then `analytics/revenue_by_category.kql` in the Data Explorer web UI.
   - Compare with `python analytics/verify_cosmos.py` (same `COSMOS_KEY`).

### 6.1 Deployment Files

| File | Contents | Source |
|---|---|---|
| [bestbuy-all-in-one.yaml](Deployment%20Files/bestbuy-all-in-one.yaml) | Deployments and Services for the eight components, images `zhizunbao2019/<component>:final`; order-service and makeline-service read their settings from the ConfigMap and the Secret. | Lab 8 all-in-one manifest, changed (see section 8) |
| [config-map.yaml](Deployment%20Files/config-map.yaml) | ConfigMap `bestbuy-config`: Service Bus host, port, transport and rule names; Cosmos DB endpoint, database, container and partition key. | new |
| [secrets.example.yaml](Deployment%20Files/secrets.example.yaml) | Secret `bestbuy-secrets` with placeholders for the two Service Bus keys and the Cosmos DB key, plus the OpenAI key secrets for ai-service. | new; OpenAI secrets from Lab 8 |

## 7. Application components

| # | Component | Role | Source code | Docker Hub image | Successful GitHub Actions run | Source |
|---|---|---|---|---|---|---|
| 1 | store-front | Customer web store (Vue) | [store-front-L8](https://github.com/peng2026-cloud/store-front-L8) | [zhizunbao2019/store-front:final](https://hub.docker.com/r/zhizunbao2019/store-front/tags) | [run 47574205239](https://github.com/peng2026-cloud/store-front-L8/actions/runs/47574205239) | fork of [ramymohamed10/store-front-L8](https://github.com/ramymohamed10/store-front-L8) |
| 2 | store-admin | Employee admin site (Vue) | [store-admin-L8](https://github.com/peng2026-cloud/store-admin-L8) | [zhizunbao2019/store-admin:final](https://hub.docker.com/r/zhizunbao2019/store-admin/tags) | [run 47577127646](https://github.com/peng2026-cloud/store-admin-L8/actions/runs/47577127646) | fork of [ramymohamed10/store-admin-L8](https://github.com/ramymohamed10/store-admin-L8) |
| 3 | order-service | Takes orders, sends them to Service Bus (Node.js) | [order-service-L8](https://github.com/peng2026-cloud/order-service-L8) | [zhizunbao2019/order-service:final](https://hub.docker.com/r/zhizunbao2019/order-service/tags) | [run 47573973489](https://github.com/peng2026-cloud/order-service-L8/actions/runs/47573973489) | fork of [ramymohamed10/order-service-L8](https://github.com/ramymohamed10/order-service-L8) |
| 4 | product-service | Product catalog (Rust) | [product-service-L8](https://github.com/peng2026-cloud/product-service-L8) | [zhizunbao2019/product-service:final](https://hub.docker.com/r/zhizunbao2019/product-service/tags) | [run 47573897521](https://github.com/peng2026-cloud/product-service-L8/actions/runs/47573897521) | fork of [ramymohamed10/product-service-L8](https://github.com/ramymohamed10/product-service-L8) |
| 5 | makeline-service | Receives orders, stores and updates them in Cosmos DB (Go) | [makeline-service-L8](https://github.com/peng2026-cloud/makeline-service-L8) | [zhizunbao2019/makeline-service:final](https://hub.docker.com/r/zhizunbao2019/makeline-service/tags) | [run 47573907690](https://github.com/peng2026-cloud/makeline-service-L8/actions/runs/47573907690) | fork of [ramymohamed10/makeline-service-L8](https://github.com/ramymohamed10/makeline-service-L8) |
| 6 | ai-service | Product descriptions for the admin site (Python) | [ai-service-L8](https://github.com/peng2026-cloud/ai-service-L8) | [zhizunbao2019/ai-service:final](https://hub.docker.com/r/zhizunbao2019/ai-service/tags) | [run 47573913544](https://github.com/peng2026-cloud/ai-service-L8/actions/runs/47573913544) | fork of [ramymohamed10/ai-service-L8](https://github.com/ramymohamed10/ai-service-L8) |
| 7 | virtual-customer | Places simulated orders at catalog prices (Rust) | [virtual-customer-L8](https://github.com/peng2026-cloud/virtual-customer-L8) | [zhizunbao2019/virtual-customer:final](https://hub.docker.com/r/zhizunbao2019/virtual-customer/tags) | [run 47573906012](https://github.com/peng2026-cloud/virtual-customer-L8/actions/runs/47573906012) | fork of [ramymohamed10/virtual-customer-L8](https://github.com/ramymohamed10/virtual-customer-L8) |
| 8 | virtual-worker | Completes simulated orders (Rust) | [virtual-worker-L8](https://github.com/peng2026-cloud/virtual-worker-L8) | [zhizunbao2019/virtual-worker:final](https://hub.docker.com/r/zhizunbao2019/virtual-worker/tags) | [run 47573921556](https://github.com/peng2026-cloud/virtual-worker-L8/actions/runs/47573921556) | fork of [ramymohamed10/virtual-worker-L8](https://github.com/ramymohamed10/virtual-worker-L8) |

Each pipeline ([.github/workflows/ci_cd.yaml](https://github.com/peng2026-cloud/order-service-L8/blob/main/.github/workflows/ci_cd.yaml)) has four jobs:

- Build the image.
- Test it.
- Release it to Docker Hub under the tag `final`.
- Deploy it with `kubectl set image` and a rollout restart.

## 8. Starter code reused and what I built or changed

- The eight components are forks of the course's Algonquin Pet Store (On Steroids) repositories `ramymohamed10/<component>-L8`, with the Lab 9 GitHub Actions workflow.
- The Kubernetes manifest started from the Lab 8 all-in-one manifest.

| # | Part | What I built or changed | Source |
|---|---|---|---|
| 1 | product-service | Replaced the pet catalog with nine Best Buy electronics products and CAD prices. | [commit 352fcd0](https://github.com/peng2026-cloud/product-service-L8/commit/352fcd0) |
| 2 | store-front, store-admin | Rebranded to Best Buy Demo Store (text logo, Best Buy blue navigation bar, page titles), removed the pet images and logos, and added nine product drawings. | [store-front 29902da](https://github.com/peng2026-cloud/store-front-L8/commit/29902da), [store-admin 8bf4019](https://github.com/peng2026-cloud/store-admin-L8/commit/8bf4019), [store-admin 5ca78e6](https://github.com/peng2026-cloud/store-admin-L8/commit/5ca78e6) |
| 3 | order-service | Stamps each order with `orderDate` when the store receives it, so sales can be analysed by time. | [commit 2e02f31](https://github.com/peng2026-cloud/order-service-L8/commit/2e02f31) |
| 4 | makeline-service | Keeps the `orderDate` field when it stores orders in Cosmos DB. | [commit 1d77918](https://github.com/peng2026-cloud/makeline-service-L8/commit/1d77918) |
| 5 | virtual-customer | Reads the live catalog and orders one to three real products at catalog prices, instead of random product IDs and prices. | [commit d348a81](https://github.com/peng2026-cloud/virtual-customer-L8/commit/d348a81) |
| 6 | All eight pipelines | Publish under the release tag from `DOCKER_IMAGE_NAME` (`final`) and allow the first build of a new tag, which has no cached image to pull. | for example [ai-service d99248a](https://github.com/peng2026-cloud/ai-service-L8/commit/d99248a), [virtual-worker dcccf68](https://github.com/peng2026-cloud/virtual-worker-L8/commit/dcccf68) |
| 7 | Deployment Files | Removed the in-cluster MongoDB and RabbitMQ; order-service and makeline-service now use Service Bus and Cosmos DB through the ConfigMap and the Secret; virtual-customer and virtual-worker run at 600 orders per hour. | [Deployment Files](Deployment%20Files) |
| 8 | New in this repository | Architecture diagram, cost scripts, analytics export, Kusto queries and the Cosmos DB cross-check, and the pipeline settings script. | [docs](docs), [cost](cost), [analytics](analytics), [scripts](scripts) |

## 9. Troubleshooting: orders that disappeared

Challenge:

- After the first deployment, the store accepted orders and the Service Bus queue emptied.
- But the Cosmos DB container stayed empty, and the admin site showed no orders.

What I tried:

- The makeline-service log showed a `NotFound` error on every insert.
- `az cosmosdb sql container list` returned no container, although I had run the create command.
- I had run it in Git Bash, which rewrites arguments that start with `/` into Windows paths: the partition key `/storeId` became `C:/Program Files/Git/storeId`, and the create failed.
- With `export MSYS_NO_PATHCONV=1` the container was created with `/storeId`, and new orders appeared in Cosmos DB and in the admin site.

What the results told me:

- About ten orders placed during the failure never reached the database, although the queue was empty.
- makeline-service accepts (removes) each message from the queue before it writes the order, so a failed write loses the order.
- The fix is to settle each message only after the insert succeeds, and to let failed messages go back to the queue or to its dead-letter queue.
- I have not changed this yet; it is the first change I would make before real customers use the store.

## 10. Generative AI disclosure

GenAI declaration: As permitted for projects in this course, Claude (Anthropic) was used to:

- explain the steps;
- run the az and kubectl commands;
- write and change the component code listed in section 8;
- draw the architecture diagram;
- write the cost and analytics scripts;
- draft this README.

The following were done by the student:

- the Docker Hub token;
- the secrets and variables setup;
- the repository;
- the final check of each pipeline run;
- the pitch video.

## References

Microsoft. (2026a). *Azure Cosmos DB lifetime free tier*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/cosmos-db/free-tier

Microsoft. (2026b). *Azure Retail Prices overview*. Microsoft Learn. https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices

Microsoft. (2026c). *Azure Service Bus premium messaging tier*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging

Microsoft. (2026d). *Cluster management pricing tiers for Azure Kubernetes Service (AKS)*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers

Microsoft. (2026e). *How to choose between provisioned throughput and serverless*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/cosmos-db/throughput-serverless

Microsoft. (2026f). *Ingest from query (.set, .append, .set-or-append, .set-or-replace)*. Microsoft Learn. https://learn.microsoft.com/en-us/kusto/management/data-ingestion/ingest-from-query?view=azure-data-explorer

Microsoft. (2026g). *What is a free Azure Data Explorer cluster?* Microsoft Learn. https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free
