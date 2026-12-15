# VLOOKUP is fine, honestly

Everyone tells you to switch to XLOOKUP, but VLOOKUP still handles about 90 percent of what I do at work.

## Where it breaks

The lookup column has to be the leftmost one, which is annoying when a client sends a sheet with IDs in column C. Inserting a column also shifts the index number and quietly returns the wrong data.

## My workaround

I use INDEX and MATCH when the layout is awkward, and XLOOKUP only when the file will stay on Excel 365. Sending it to someone on Excel 2016 is the one case where XLOOKUP bites you.
