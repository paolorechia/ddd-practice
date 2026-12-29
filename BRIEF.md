DDD Practice: The Theatre Box Office
Exercises for ports and adapters, the event-sourced domain model and CQRS, to accompany Learning Domain-Driven Design
The case
A small theatre sells numbered seats for its performances. Customers hold seats, pay, and sometimes cancel. The theatre occasionally cancels a whole performance. It is small enough to finish, but it has real invariants, time-based rules, money, and a history people care about.
Ubiquitous language
• Performance: one show at one date and time, with a fixed set of numbered seats and a price per seat.
• Hold: a temporary claim on seats by a customer.
• Purchase: a hold that has been paid for.
• Refund: money returned after a cancellation.
Business rules
1.  A seat can be held or sold to only one customer at a time.
2.  A customer can have at most 6 seats per performance, counting holds and purchases together.
3.  A hold expires 10 minutes after it is made, and an expired hold cannot be paid for.
4.  Sales and holds close when the performance starts.
5.  A customer cancelling a purchase gets 100% back if 48 hours or more remain, 50% if less than 48 hours but at least 2 hours remain, and nothing after that. Cancelled seats go back on sale.
6.  If the theatre cancels a performance, every purchase is refunded in full and every hold is released.
Where a rule is ambiguous, decide it yourself and record the decision in DECISIONS.md.
Ground rules
• Use any language. Keep the domain free of frameworks, ORMs and I/O libraries.
• No event sourcing or CQRS libraries. Build the mechanics by hand once.
• Tag each milestone in git (m1, m2, m3) so the designs can be compared.
• Copy this brief into the repository as BRIEF.md, so any reviewer has the rules.
Milestone 1: ports and adapters
Store current state only. No events yet.
1.1 Domain first. Model Performance as an aggregate with hold, confirm and cancelPurchase. Test every business rule in plain unit tests. The domain receives the current time and never reads the system clock.
1.2 Application layer. Write one use case per intention: hold seats, pay for a hold, cancel a purchase, cancel a performance. Define the ports they need, such as a performance repository, a payment gateway and a clock. Name ports after what the application needs, not after a technology.
1.3 Driven adapters. Write an in-memory repository and then a database one (SQLite is enough). Run the same contract test suite against both. Fake the payment gateway, including declines and timeouts.
1.4 Driving adapters. Expose the use cases through a CLI and then HTTP. Adding HTTP should not change the domain or application code.
1.5 Break it. Two customers try to hold the same seat at once: make exactly one succeed. Then make the payment succeed and the save fail. What happens to the customer’s money?
Done when: the domain imports nothing from outer layers, and all use case tests run without a database or network.
Milestone 2: event-sourced domain model
The events become the source of truth for Performance.
2.1 Discover the events. Before coding, list them in past tense, in business language. SeatsHeld is a good one; PerformanceUpdated is not. Note what data each must carry, including refund amounts.
2.2 Rebuild state. Each command loads the events, folds them into state, checks the rules and returns new events. Applying an event must never reject it or cause side effects. Write tests as given past events, when a command, then new events or an error.
2.3 Event store port. Implement load(streamId) and append(streamId, expectedVersion, events), in memory and in your database. Redo exercise 1.5 using the expected version. Your use case ports should barely change.
2.4 Projections. From the same events, build a seat map, a customer’s purchase list and net revenue per performance. Delete them and rebuild them from scratch.
2.5 Snapshots. Generate a stream with 10,000 events and measure load time. Add snapshots, measure again, and prove that deleting every snapshot changes no behaviour.
2.6 Change your mind. The theatre now wants to record the sales channel (web or box office) on each hold. Handle old events without rewriting the store.
Done when: you can answer “who held seat 12 last Tuesday, and what happened next?” using only the stored events.
Milestone 3: CQRS (after 1 and 2 feel comfortable)
3.1 Split the models. Commands go through the aggregate. Queries read only from read models and never load it.
3.2 Asynchronous projector. Run projections apart from the command side, tracking a checkpoint. Deliver some events twice and keep the results correct.
3.3 Live with staleness. Add a two second projection delay. A customer holds a seat and immediately refreshes the seat map. Choose how to handle that and explain why.
3.4 A second read store. Add a sales report in a different shape or storage, built by replaying history, without touching the write model.
3.5 Stretch: integration. Publish a PerformanceSoldOut integration event through an outbox, then handle theatre cancellations and their refunds with a process that survives a restart halfway through.
What the review will look at
• Boundaries: which way dependencies point, and whether any business rule leaked into an adapter or use case.
• Model: whether names match the language above and the aggregate protects its own invariants.
• Events: whether they describe business facts and carry enough data to be understood later.
• Tests: whether they describe behaviour and survive refactoring.
• Failure cases: concurrency, expiry, payment errors and duplicate delivery.
• Decisions: a few lines in DECISIONS.md on each trade-off.