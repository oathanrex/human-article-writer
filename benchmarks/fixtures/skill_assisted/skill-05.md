# SQL indexes, minus the folklore

An index speeds up reads and slows down writes, and most advice is a variation on that one trade.

## When an index helps

Run `EXPLAIN ANALYZE` on the slow query first. If you see a sequential scan over a million rows filtered by one column, an index on that column in PostgreSQL usually cuts it to milliseconds.

## When it doesn't

Low-cardinality columns like a boolean `is_active` rarely benefit, since the planner would read half the table anyway. I also avoid indexing columns I only filter on in a nightly job, because the extra write cost isn't worth it.
