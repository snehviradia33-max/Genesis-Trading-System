# Validation log
Validator: [name, not the owner] | Date: [date] | Commit: [ID]
Language and version: [ ]   Server command: [ ]

Write your prediction BEFORE you run each case.

| Case | My prediction | What the clients received | Pass/Fail |
|------|---------------|---------------------------|-----------|
| Ten actions by hand (worksheet.csv) | Final bid 99 x 1, no ask | | |
| verify.py on our engine | PASS | | |
| Step 5: price before time | | | |
| Step 6: cancel after a partial fill | | | |
| Step 7: market order, 2 expire | | | |
| Step 10: cancel a filled order | | | |
| Bob cancels Alice's order | | | |
| Bad JSON, then a valid order | | | |
| Both clients see the same quote | | | |
| Our own case (guide section 10) | | | |

Problems found, the fix commit, and the rerun:
Not checked yet:
Signed: [validator]
