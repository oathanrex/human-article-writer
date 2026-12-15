# CSV or JSON for small exports

I'd pick CSV for anything a person will open in Excel, and JSON for anything another program will read.

## Where CSV wins

Spreadsheet users double-click it and it just opens. The catch is encoding, since Excel on Windows wants a UTF-8 BOM or it mangles accented names like Zoë.

## Where JSON wins

Nested data, such as an order with line items, fits JSON cleanly and turns into a mess in CSV. Tools like `jq` also make quick filtering from the terminal easy, which is why I reach for it when debugging an API.
