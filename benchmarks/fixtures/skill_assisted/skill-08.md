# Time zones in code: store UTC, show local

The rule I repeat to every junior developer is to store timestamps in UTC and convert only when you display them.

## Why local time breaks

Daylight saving makes some local times happen twice and others never happen. Scheduling a job for 02:30 in New York will skip a day in March, and I've seen invoices go out a day late because of it.

## What to do instead

Save an ISO 8601 string with a Z suffix, like `2026-03-08T07:30:00Z`, and keep the user's IANA zone name, such as `America/New_York`, in a separate column. Libraries like Luxon do the conversion without surprises.
