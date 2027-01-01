1) Open point: if a customer pays, but the repository FAILS and it's hold expires before a retry, then the customer pays but does not get a seat.

Options to fix this:
- Refund the customer
- Change the domain, so it takes into account the payment lifecycle

Option 2 is the "better" way, however more complex


2) When cancelling a purchase, the refund is treated as successful even if the customer has not received his money. This is intended, as otherwise a customer might fail to cancel a purchase in time, and not get the right refunding value. Instead, refunds that need to be reconciliated are expected, and should be handled in a background job or reconciliation process.


3) Similarly, when cancelling a performance, multiple refunds are issued, following the same logic as (2). The show is cancelled, and refunds are issued on a best effort case. A reconciliation job is required to ensure these are fulfilled.

In both (2) and (3), the actual refund can be seen as outside of the core aggregate block, since for the Theather, taking some time to refund is OK.

This is different than receiving a payment, where proceeding with a failed payment is not acceptable.

4) The payment provider is kept unrealistically simple. Real payment providers are much more complex, which is outside of the scope of this exercise to model.

5) The SQLite adapter is simple and not well tested. It's just to exercise swapping an adapter.