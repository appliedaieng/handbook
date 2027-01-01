# Labelling rules (Brief #1's, plus five for the harder documents)

Return these nine fields for every document. Use `null` when the document
doesn't show the field.

| Field | Format | Notes |
|---|---|---|
| `vendor_name` | string | The business that issued the document, exactly as written, even when payment goes to another company ("Remit payment to") |
| `invoice_number` | string or null | As printed, including any prefix such as `INV-` or `2026/`. Receipts often have none |
| `invoice_date` | `YYYY-MM-DD` | The issue date |
| `due_date` | `YYYY-MM-DD` or null | Receipts have none |
| `currency` | ISO code | `USD`, `EUR`, `GBP`, `CAD`, `AUD` or `PKR`. A bare `$` is USD unless the document says otherwise |
| `subtotal` | number | After any discount, before tax. When prices include tax and no subtotal is printed, it is the total minus the tax |
| `tax` | number | The tax amount, not the rate |
| `total` | number | The invoice total including tax. **Not** the amount due after a part payment, and **not** a "Total due" that adds a previous balance |
| `buyer_name` | string | The business billed, not the one goods are shipped to |

Dates written with slashes or dots are day first (`03/04/2026` is 3 April 2026),
unless the document says they are month first ("Dates are MM/DD/YYYY").
Amounts may use `1.234,56` (dot for thousands, comma for decimals); return them
as plain numbers (`1234.56`). A poor scan may show the letter O for 0 and l for 1
inside an amount (`£l,2O4.5O`); read them as the digits.

## How fields are compared

- Names and invoice numbers: case, extra spaces and a leading `#` are ignored.
- Amounts: correct within 0.01.
- Dates and currency: exact.
- `null` is correct only when the expected value is `null`.
