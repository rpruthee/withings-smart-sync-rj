# Worked example: adding an endpoint

<!-- TEMPLATE: paste one real, idiomatic endpoint from this repo here (route, schema, test).
     A single concrete example teaches Claude more than a page of rules. -->

1. `<<src/schemas/order.ts>>`: request/response schema
2. `<<src/routes/orders.ts>>`: handler that validates, calls the service, maps errors
3. `<<tests/routes/orders.test.ts>>`: happy path + one failure path
