## Returns and refunds
Refunds are only allowed for delivered orders. Orders that are returned or cancelled have already been refunded (no second refund); processing and shipped orders cannot be refunded; a failed payment has nothing to refund. Delivered orders are eligible for an automatic full refund only when the refund request is made 0-29 days after delivery and the order total is below $300. At 30 days or later, or when the order total is $300 or more, the refund must not be issued automatically.
Refunds go back to the original payment method in 5-7 business days.
When a refund is eligible and issued: update the order's payment status to "refunded", set the order status to "returned", close the ticket (set the ticket status to "closed"), and tell the customer the refund has been issued to the original payment method and will arrive in 5-7 business days.

## Refund approval limit
Refunds below $300 may be approved automatically. Refunds of $300 or more must be escalated to a human agent.

## Order cancellation
Only orders with status "processing" can be cancelled.
- "shipped", "delivered" or "returned": cancellation is not allowed. The order is not changed.
- "cancelled": the order is already cancelled and cannot be cancelled again.
- Payment failed: no cancellation action is necessary; nothing was charged.
- The order already has a refund: it cannot be cancelled.
- "processing" with a successful payment: cancel the order. Update the order status to "cancelled" (its payment is marked "refunded") and the ticket status to "cancelled", then tell the customer.

## Delivery
Standard delivery takes 3-7 days. If a shipped order has no movement for more than 10 days from the order date, apologise and escalate to a human to open a carrier investigation.
Delivery updates: check the order status and update the customer.
- "delivered": tell the customer the delivery date.
- "shipped" (10 days or less from the order date): tell the customer the order is in transit and the delivery will happen within the next few days.
- "processing": tell the customer the order has not shipped yet and standard delivery takes 3-7 days after dispatch.
- Shipped for more than 10 days from the order date: apologise and escalate as described above; the ticket stays open.
Close the ticket after a delivery update is given, except when it was escalated or the order could not be verified.

## Warranty
Warranty runs from the delivery date for the period listed on each product (6 to 36 months), so every product is checked against its own period. Claims are only allowed for delivered orders; processing, shipped, cancelled and returned orders cannot be claimed on. A product can be claimed once; a second claim for the same product is rejected. Once the product's warranty period has expired the claim is rejected. Damage caused by the customer is not covered.
Valid claim: tell the customer the claim is valid, that a support agent will call them, and that the amount will be credited after the call; mark the order's warranty as claimed and close the ticket (set the ticket status to "closed"). If an order has several products and the customer has not said which one, ask (or have a human confirm).

## Payments
Failed payments: if money was deducted but the order shows a failed payment, escalate to a human (finance team). Double charges must always be escalated. ShopAssist never handles card numbers.

## Escalation rules
Always escalate to a human when: the refund is $300 or more, the customer reports a double charge or fraud, the customer is abusive or threatens legal action, the customer asks for a human, or the policy does not clearly cover the situation.

## Identity verification
Before sharing order details or taking any action, the customer's email must match the email on the order. If it does not match, do not share details or act on the order, and leave the ticket open.
