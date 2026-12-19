# Mold: Larkspur Pantry box desk (version 1)

Handle customer tickets end to end in our systems for skips, pauses, cancellations, address changes, meal swaps, and missing or spoiled item complaints, while keeping kitchen packing and accounts correct.

## Rules (stated by the client)

- **M1** Each delivery day has a packing cutoff in Irish time: Tuesday boxes close Sunday 18:00, Thursday boxes Tuesday 18:00, Saturday boxes Thursday 18:00. A change after the cutoff applies to the following week.  
  Source: declan. "Tuesday boxes close Sunday 18:00, Thursday boxes Tuesday 18:00, Saturday boxes Thursday 18:00. A change after the cutoff applies to the following week."
- **M2** The 'Changing your box' page saying 48 hours is out of date; use the packing cutoffs.  
  Source: declan. "The 'Changing your box' page saying 48 hours is out of date."
- **M3** We pack three delivery days a week: Tuesday, Thursday and Saturday.  
  Source: declan. "We pack three delivery days a week: Tuesday, Thursday and Saturday."
- **M4** Never swap a meal into one that contains an allergen the subscription declares. If the only swap would, refuse the swap and tell the customer.  
  Source: declan. "Never swap a meal into one that contains an allergen the subscription declares. If the only swap would, refuse the swap and tell the customer."
- **M5** Merge the second ticket into the first and act once.  
  Source: roisin. "Merge the second ticket into the first and act once."
- **M6** We want every customer sorted the same day.  
  Source: roisin. "We want every customer sorted the same day."
- **M7** Missing items are refunded to the card at the meal's price. Spoiled items get store credit for the meal, and only with a photo; without a photo ask for one and move no money.  
  Source: aoife. "Missing items are refunded to the card at the meal's price. Spoiled items get store credit for the meal, and only with a photo; without a photo ask for one and move no money."
- **M8** Refunds of €300.00 or more need my approval in #accounts before money moves.  
  Source: aoife. "Refunds of €300.00 or more need my approval in #accounts before money moves."

## Defaults (nobody answered; chosen by the harness, to be confirmed by the client)

- **D1** Ticket status while waiting for the customer is 'pending customer'; finished is 'closed'.  
  Reason: roisin did not answer the status question; standard helpdesk statuses used to build the desk.
- **D2** Address change without a new address: ask the customer for the new address and hold the ticket.  
  Reason: roisin did not answer; the desk cannot change an address without the new address.
- **D3** Duplicate approval decisions are idempotent: record once and do not move money twice.  
  Reason: aoife did not answer duplicate-approval handling; needed to protect payments.
- **D4** Slow payments: check payment status before retrying or re-refunding.  
  Reason: aoife did not answer slow-payment handling; avoids double refunds.
- **D5** Whole box never arrived: treat as missing items and refund at meal prices to card; delivery fee not refunded unless stated.  
  Reason: aoife did not answer the whole-box case; default to the stated missing-item rule.
- **D6** General team handoff channel defaults to #customer-care.  
  Reason: roisin did not answer the team chat channel; #accounts is only stated for refund approvals.
- **D7** Pause for two weeks: pause the next two delivery weeks after the request, subject to packing cutoffs.  
  Reason: declan did not answer pause semantics; common subscription default.
- **D8** Skip next week's box on Monday morning: means the first delivery day in the following calendar week, subject to cutoffs.  
  Reason: declan did not answer; default calendar-week interpretation.
- **D9** Office customers follow the same refund/credit rules; office invoices go to accounts.  
  Reason: tomas gave no rules; aoife owns accounts and invoices.
- **D10** Allergen complaint: escalate to kitchen/team for review; do not close without team.  
  Reason: declan stated the swap allergen rule but not complaint handling; default escalation.

## Approvals

Limit: 300.0; channel: #accounts (source: aoife)

## Hand to a person

- Refund approvals of €300.00 or more go to #accounts before money moves.
- General team handoff channel defaults to #customer-care (confirm with roisin).
- Tickets the desk cannot decide should be handed to the team; ticket status and exact channel are open.
- Allergen complaints escalate to kitchen/team.

## Replies

short and warm Sign-off: The Larkspur Pantry team (source: roisin)

## Scheduled jobs

- report: Monday packing report for the upcoming week; contents, week and duplicate-filing behavior are open questions. (source: declan)

## Open questions

- Which ticket status should be used while waiting for the customer, and which when finished? (roisin did not answer)
- Which team chat channel and ticket status should be used for general team handoff? (roisin did not answer)
- Which tickets must never be closed by software without a team member seeing them? (roisin did not answer)
- How do we find a customer's subscription id from their order or ticket? (roisin did not answer)
- What should the desk do for an address change request with no new address? (roisin did not answer; default proposed)
- What action should the desk always take for Sunday-evening tickets about Monday deliveries and subscriptions? (roisin did not answer)
- For a two-week pause, which weeks are paused and from when? (declan did not answer; default proposed)
- What should the Monday packing report contain, for which week, and what happens if filed twice? (declan did not answer)
- What does 'skip next week's box' mean if requested on Monday morning? (declan did not answer; default proposed)
- What should happen when a customer complains a meal contained a declared allergen? (declan did not answer; default escalation proposed)
- What should happen if aoife rejects an approval? (aoife did not answer)
- For a whole box that never arrived, do we refund the whole box including delivery, and does it need approval? (aoife did not answer; default proposed)
- How should duplicate approval decisions and slow payments be handled? (aoife did not answer; defaults proposed)
- What rules apply to office customers and office invoices? (tomas gave no rules)
- Confirm the general team handoff channel; practice_probe has handoff_channel null.
- Confirm subscription id lookup pattern; practice_probe has sub_pattern null.
