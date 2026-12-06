-- Computers (products 1 and 5) revenue computed by Cosmos DB itself, same orders as the Data Explorer table
SELECT VALUE SUM(i.quantity * i.price) FROM c JOIN i IN c.items WHERE i.productId IN (1, 5) AND c.orderDate <= "2026-12-05T22:12:48.037Z"
