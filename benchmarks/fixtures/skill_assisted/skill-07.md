# The 3-2-1 backup rule in practice

Three copies, two media types, one off-site copy is the standard advice, and it's good advice that people half follow.

## What it looks like at home

Your laptop is copy one. A USB drive in a drawer is copy two, and a Backblaze B2 bucket costing about 6 dollars per terabyte per month is the off-site one. Restic handles the encryption and deduplication for both targets.

## The part people skip

Test a restore. A backup you've never restored is a hope, not a backup, and I do it twice a year with `restic restore latest` into a temporary folder.
