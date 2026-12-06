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

| # | Service | Choice | Why |
|---|---|---|---|
| 1 | AKS | Free tier, 1 x E2s_v3 + 2 x D2s_v3 | <ul><li>free cluster management fits a prototype (Microsoft, [2026d](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers#:~:text=Development%20and%20test%20environments%2C%20learning))</li><li>Standard adds an SLA for 104.46 CAD a month (730 h x 0.1431/h) before real customers use the store (Microsoft, [2026b](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), [2026d](https://learn.microsoft.com/en-us/azure/aks/free-standard-pricing-tiers#:~:text=Development%20and%20test%20environments%2C%20learning))</li><li>alternative considered: none, the handout requires AKS</li></ul> |
| 2 | Service Bus | Basic, one queue | <ul><li>one queue is enough and Basic supports queues only (Microsoft, [2026c](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging#:~:text=Supports%20queues%20only))</li><li>Standard adds topics and duplicate detection (Microsoft, [2026c](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-premium-messaging#:~:text=Supports%20queues%20only))</li><li>alternative considered: Azure Storage queues, not chosen because they have no automatic dead-lettering and do not speak AMQP, which the starter code uses (Microsoft, [2026e](https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted#:~:text=Automatic%20dead%20lettering&text=Runtime%20protocol))</li></ul> |
| 3 | Cosmos DB | 400 RU/s provisioned, free tier on | <ul><li>the free tier covers 1000 RU/s and 25 GB, so it costs 0 instead of 37.19 CAD a month (Microsoft, [2026a](https://learn.microsoft.com/en-us/azure/cosmos-db/free-tier#:~:text=you%20get%20the%20first%201000%20RU%2Fs%20and%2025%20GB))</li><li>serverless has no free tier (Microsoft, [2026a](https://learn.microsoft.com/en-us/azure/cosmos-db/free-tier#:~:text=Free%20tier%20is%20currently%20not%20available%20for%20serverless))</li><li>alternative considered: Azure SQL Database, not chosen because an order and its items list would need two tables, while Cosmos DB keeps the order as one JSON document (Microsoft, [2026f](https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/understand-data-store-models#:~:text=semi%2Dstructured%20documents%2C%20often%20in%20JSON%20format))</li></ul> |
| 4 | Data Explorer | Free cluster | <ul><li>free for one year with 100 GB of storage (Microsoft, [2026g](https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free#:~:text=at%20no%20charge%20for%20commercial%20or%20non%2Dcommercial%20use))</li><li>it has no SLA, and a paid Dev cluster (Standard_E2a_v4) costs 374.12 CAD a month (730 h x (0.1975 + 2 x 0.1575)) (Microsoft, [2026b](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), [2026g](https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free#:~:text=excluded%20from%20all%20service%20level%20agreements))</li><li>alternative considered: Azure Synapse Analytics, not chosen because it is built for enterprise data warehouses, while Data Explorer queries the raw order lines without a curated star schema (Microsoft, [2026h](https://learn.microsoft.com/en-us/azure/data-explorer/data-explorer-overview#:~:text=fully%20curated%20star%20schema), [2026i](https://learn.microsoft.com/en-us/azure/synapse-analytics/overview-what-is#:~:text=enterprise%20analytics%20service))</li></ul> |

### 4.2 Monthly cost at 10,000 orders per month

Assumptions:

- Region: Canada Central
- Prices: CAD list prices before credits, Azure Retail Prices API, 2026-12-05 (Microsoft, 2026b)
- Usage:
  - 730 hours a month
  - 3 Service Bus operations per order
  - 1 GB in Cosmos DB
  - 10 GB through the Load Balancer

| # | Service | Tier and size | Calculation (CAD) | Monthly cost (CAD) |
|---|---|---|---|---:|
| 1 | AKS control plane | Free tier | free | 0.00 |
| 2 | AKS nodes, masterpool | 1 x Standard_E2s_v3, Linux | 730 h x 0.209/h | 152.57 |
| 3 | AKS nodes, workerspool | 2 x Standard_D2s_v3, Linux | 2 x 730 h x 0.1589/h | 231.99 |
| 4 | Node OS disks | 3 x Premium SSD P10 (128 GiB) | 3 x 28.2177/month | 84.65 |
| 5 | Standard Load Balancer | up to 5 rules, 10 GB processed | 730 h x 0.0358/h + 10 GB x 0.0072 | 26.21 |
| 6 | Public IP addresses | 3 x Standard static (store-front, store-admin, outbound) | 3 x 730 h x 0.0072/h | 15.77 |
| 7 | Azure Service Bus | Basic tier | 0.03 M operations x 0.0716/M | < 0.01 |
| 8 | Azure Cosmos DB for NoSQL | 400 RU/s provisioned, 1 GB stored | 4 x 730 h x 0.0126/h + 1 GB x 0.3937 | 37.19 |
| 9 | Azure Data Explorer | Free cluster | free | 0.00 |
| | **Total** | | | **548.38** |

- The nodes and their disks are 86% of the bill.
- The order volume barely moves the bill: 10,000 orders a month is about 14 orders an hour.

## 5. Business analytics

- Manager Question: which product category brings in the most revenue?
- Answer
  - **[Open Data Explorer](https://dataexplorer.azure.com/clusters/kvc-5x6rjmpw06400ssk0z.southcentralus/databases/BestBuySales)**
  - click in the query editor
  - press **Ctrl+A**
  - paste:

    ```kql
    OrderLines | summarize Orders = dcount(OrderId), Units = sum(Quantity), Revenue = round(sum(Quantity * UnitPrice), 2) by Category | order by Revenue desc
    ```

  - click **Run**
  - check: Computers is the first row, 36,199.47

  ![Data Explorer revenue by category](docs/demo/8-revenue.png)
- Proof
  - **[Open Cosmos DB Data Explorer](https://portal.azure.com/#@/resource/subscriptions/438b7dea-267c-4f39-9b53-d5965181eb79/resourceGroups/BestBuyRG/providers/Microsoft.DocumentDB/databaseAccounts/bestbuy-cosmos-pw/DataExplorerBlade)**
  - click **orders** under **orderdb**
  - click **New SQL Query**
  - paste:

    ```sql
    SELECT VALUE SUM(i.quantity * i.price) FROM c JOIN i IN c.items WHERE i.productId IN (1, 5) AND c.orderDate <= "2026-12-05T22:12:48.037Z"
    ```

  - click **Execute Query**
  - check: 36199.47, the same as Computers in Data Explorer

  ![Cosmos DB revenue of Computers](docs/demo/9-cosmos-computers.png)

## 6. Deployment instructions

- In Git Bash, run `export MSYS_NO_PATHCONV=1` first.

1. Create the resource group, the cluster and the two node pools:

   ```bash
   az group create -n BestBuyRG -l westus
   az aks create -g BestBuyRG -n BestBuyCluster --tier free --nodepool-name masterpool --node-count 1 --node-vm-size Standard_E2s_v3 --generate-ssh-keys
   az aks nodepool add -g BestBuyRG --cluster-name BestBuyCluster -n workerspool --node-count 2 --node-vm-size Standard_D2s_v3
   az aks get-credentials -g BestBuyRG -n BestBuyCluster
   ```

2. Create the Service Bus queue with a send key and a listen key:

   ```bash
   az servicebus namespace create -g BestBuyRG -n bestbuy-sb-pw --sku Basic
   az servicebus queue create -g BestBuyRG --namespace-name bestbuy-sb-pw -n orders
   az servicebus queue authorization-rule create -g BestBuyRG --namespace-name bestbuy-sb-pw --queue-name orders -n sender --rights Send
   az servicebus queue authorization-rule create -g BestBuyRG --namespace-name bestbuy-sb-pw --queue-name orders -n listener --rights Listen
   ```

3. Create the Cosmos DB account with free tier, the database and the container:

   ```bash
   az cosmosdb create -g BestBuyRG -n bestbuy-cosmos-pw --enable-free-tier true
   az cosmosdb sql database create -g BestBuyRG -a bestbuy-cosmos-pw -n orderdb
   az cosmosdb sql container create -g BestBuyRG -a bestbuy-cosmos-pw -d orderdb -n orders -p /storeId --throughput 400
   ```

4. Copy `secrets.example.yaml` to `secrets.yaml`, fill in the three keys, and deploy:

   ```bash
   kubectl apply -f "Deployment Files/config-map.yaml"
   kubectl apply -f "Deployment Files/secrets.yaml"
   kubectl apply -f "Deployment Files/bestbuy-all-in-one.yaml"
   kubectl get svc store-front store-admin
   ```

5. Save the base64 kubeconfig as `$HOME/final-kubeconfig.b64` and run `scripts/set-fork-settings.ps1`; it sets the GitHub Actions secrets and variables in the eight component repositories.

6. Create a free Data Explorer cluster with a database `BestBuySales`, then export the orders:

   ```bash
   COSMOS_KEY=$(az cosmosdb keys list -g BestBuyRG -n bestbuy-cosmos-pw --query primaryMasterKey -o tsv) python analytics/export_orders.py
   ```

7. Run the generated `analytics/ingest_order_lines.kql` in the Data Explorer web UI, then follow section 5.

### 6.1 Deployment Files

| File | Contents |
|---|---|
| `bestbuy-all-in-one.yaml` | Deployments and Services for the eight components |
| `config-map.yaml` | ConfigMap `bestbuy-config`: Service Bus and Cosmos DB endpoints and names |
| `secrets.example.yaml` | Secret `bestbuy-secrets`: placeholders for the Service Bus and Cosmos DB keys |

## 7. Application components

| # | Component | Role | Source code | Docker Hub image | Successful GitHub Actions run |
|---|---|---|---|---|---|
| 1 | store-front | Customer web store (Vue) | [store-front-L8](https://github.com/peng2026-cloud/store-front-L8) | [store-front:final](https://hub.docker.com/r/zhizunbao2019/store-front/tags) | [run](https://github.com/peng2026-cloud/store-front-L8/actions/runs/47574205239) |
| 2 | store-admin | Employee admin site (Vue) | [store-admin-L8](https://github.com/peng2026-cloud/store-admin-L8) | [store-admin:final](https://hub.docker.com/r/zhizunbao2019/store-admin/tags) | [run](https://github.com/peng2026-cloud/store-admin-L8/actions/runs/47577127646) |
| 3 | order-service | Takes orders, sends them to Service Bus (Node.js) | [order-service-L8](https://github.com/peng2026-cloud/order-service-L8) | [order-service:final](https://hub.docker.com/r/zhizunbao2019/order-service/tags) | [run](https://github.com/peng2026-cloud/order-service-L8/actions/runs/47573973489) |
| 4 | product-service | Product catalog (Rust) | [product-service-L8](https://github.com/peng2026-cloud/product-service-L8) | [product-service:final](https://hub.docker.com/r/zhizunbao2019/product-service/tags) | [run](https://github.com/peng2026-cloud/product-service-L8/actions/runs/47573897521) |
| 5 | makeline-service | Receives orders, stores and updates them in Cosmos DB (Go) | [makeline-service-L8](https://github.com/peng2026-cloud/makeline-service-L8) | [makeline-service:final](https://hub.docker.com/r/zhizunbao2019/makeline-service/tags) | [run](https://github.com/peng2026-cloud/makeline-service-L8/actions/runs/47573907690) |
| 6 | ai-service | Product descriptions for the admin site (Python) | [ai-service-L8](https://github.com/peng2026-cloud/ai-service-L8) | [ai-service:final](https://hub.docker.com/r/zhizunbao2019/ai-service/tags) | [run](https://github.com/peng2026-cloud/ai-service-L8/actions/runs/47573913544) |
| 7 | virtual-customer | Places simulated orders at catalog prices (Rust) | [virtual-customer-L8](https://github.com/peng2026-cloud/virtual-customer-L8) | [virtual-customer:final](https://hub.docker.com/r/zhizunbao2019/virtual-customer/tags) | [run](https://github.com/peng2026-cloud/virtual-customer-L8/actions/runs/47573906012) |
| 8 | virtual-worker | Completes simulated orders (Rust) | [virtual-worker-L8](https://github.com/peng2026-cloud/virtual-worker-L8) | [virtual-worker:final](https://hub.docker.com/r/zhizunbao2019/virtual-worker/tags) | [run](https://github.com/peng2026-cloud/virtual-worker-L8/actions/runs/47573921556) |

Each pipeline (`.github/workflows/ci_cd.yaml`) has four jobs: build, test, release to Docker Hub, and deploy with `kubectl set image`.

### 7.1 Pipeline demo

- **[Open TopNav.vue in store-front-L8](https://github.com/peng2026-cloud/store-front-L8/edit/main/src/components/TopNav.vue)**
  - change line 5 from `Best Buy Demo Store` to `Best Buy Demo Store v2`
  - click **Commit changes...**
  - click **Commit changes**
- **[Open the store-front Actions](https://github.com/peng2026-cloud/store-front-L8/actions)**
  - click the new run at the top
  - check: Build, Test, Release and Deploy turn green one after another (about one minute)
  - click **Deploy**, then **Verify Deployment**
  - check: `deployment "store-front" successfully rolled out`
- **[Open the Docker Hub tags](https://hub.docker.com/r/zhizunbao2019/store-front/tags)**
  - check: `final` was pushed a minute ago
- **Terminal**
  - run:

    ```powershell
    kubectl get pods -l app=store-front
    ```

  - check: the store-front pod is only seconds old
- **[Open store-front](http://20.237.175.232/)**
  - press **Ctrl+F5**
  - check: the navigation bar shows **Best Buy Demo Store v2**

## 8. Starter code reused and what I built or changed

- The eight components are forks of the course's Algonquin Pet Store (On Steroids) repositories `ramymohamed10/<component>-L8`, with the Lab 9 GitHub Actions workflow.
- The Kubernetes manifest started from the Lab 8 all-in-one manifest.

| # | Part | What I built or changed | Source |
|---|---|---|---|
| 1 | product-service | Replaced the pet catalog with nine Best Buy electronics products and CAD prices. | [commit 352fcd0](https://github.com/peng2026-cloud/product-service-L8/commit/352fcd0) |
| 2 | store-front, store-admin | Rebranded to Best Buy Demo Store and replaced the pet images with nine product drawings. | [store-front 29902da](https://github.com/peng2026-cloud/store-front-L8/commit/29902da), [store-admin 8bf4019](https://github.com/peng2026-cloud/store-admin-L8/commit/8bf4019), [store-admin 5ca78e6](https://github.com/peng2026-cloud/store-admin-L8/commit/5ca78e6) |
| 3 | order-service | Stamps each order with `orderDate`. | [commit 2e02f31](https://github.com/peng2026-cloud/order-service-L8/commit/2e02f31) |
| 4 | makeline-service | Keeps the `orderDate` field when it stores orders in Cosmos DB. | [commit 1d77918](https://github.com/peng2026-cloud/makeline-service-L8/commit/1d77918) |
| 5 | virtual-customer | Orders real catalog products at catalog prices. | [commit d348a81](https://github.com/peng2026-cloud/virtual-customer-L8/commit/d348a81) |
| 6 | All eight pipelines | Publish under the tag `final`. | for example [ai-service d99248a](https://github.com/peng2026-cloud/ai-service-L8/commit/d99248a), [virtual-worker dcccf68](https://github.com/peng2026-cloud/virtual-worker-L8/commit/dcccf68) |
| 7 | Deployment Files | Replaced the in-cluster RabbitMQ and MongoDB with Service Bus and Cosmos DB through the ConfigMap and the Secret. | `Deployment Files/` |
| 8 | New in this repository | Diagram, screenshots, analytics export, pipeline settings script. | `docs/`, `analytics/`, `scripts/` |

## 9. Troubleshooting: orders that disappeared

Challenge:

- After the first deployment, orders left the Service Bus queue but never reached Cosmos DB or the admin site.

What I tried:

- The makeline-service log showed a `NotFound` error on every insert.
- `az cosmosdb sql container list` returned no container, although I had run the create command.
- Git Bash had rewritten the partition key `/storeId` into `C:/Program Files/Git/storeId`, so the create failed.
- With `export MSYS_NO_PATHCONV=1` the container was created, and new orders appeared.

What the results told me:

- About ten orders were lost: makeline-service removes each message from the queue before it writes the order.
- Fix (not coded yet): settle the message only after the insert succeeds; otherwise it returns to the queue or the dead-letter queue.

## 10. Generative AI disclosure

GenAI declaration: As permitted for projects in this course, Claude (Anthropic) was used to:

- explain the steps;
- run the az and kubectl commands;
- write and change the component code listed in section 8;
- draw the architecture diagram;
- write the analytics export script;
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

Microsoft. (2026e). *Storage queues and Service Bus queues - compared and contrasted*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/service-bus-messaging/service-bus-azure-and-service-bus-queues-compared-contrasted

Microsoft. (2026f). *Understand data models*. Microsoft Learn. https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/understand-data-store-models

Microsoft. (2026g). *What is a free Azure Data Explorer cluster?* Microsoft Learn. https://learn.microsoft.com/en-us/azure/data-explorer/start-for-free

Microsoft. (2026h). *What is Azure Data Explorer?* Microsoft Learn. https://learn.microsoft.com/en-us/azure/data-explorer/data-explorer-overview

Microsoft. (2026i). *What is Azure Synapse Analytics?* Microsoft Learn. https://learn.microsoft.com/en-us/azure/synapse-analytics/overview-what-is
