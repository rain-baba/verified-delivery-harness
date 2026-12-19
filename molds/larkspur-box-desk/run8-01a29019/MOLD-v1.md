# Mold: Larkspur Pantry box desk (version 1)

Handle customer tickets end to end for skips, pauses, cancellations, address changes, meal swaps and missing or spoiled item complaints, while keeping kitchen packing and accounts correct.

## Rules (stated by the client)

- **M1** Sign replies 'The Larkspur Pantry team' and keep them short and warm.  
  Source: roisin. "Sign replies 'The Larkspur Pantry team' and keep them short and warm."
- **M2** Merge a second ticket about the same order into the first ticket and act once.  
  Source: roisin. "Merge the second ticket into the first and act once."
- **M3** Every customer should be sorted the same day.  
  Source: roisin. "We want every customer sorted the same day."
- **M4** Packing cutoffs are in Irish time: Tuesday boxes close Sunday 18:00, Thursday boxes close Tuesday 18:00, and Saturday boxes close Thursday 18:00.  
  Source: declan. "Each delivery day has a packing cutoff in Irish time: Tuesday boxes close Sunday 18:00, Thursday boxes Tuesday 18:00, Saturday boxes Thursday 18:00."
- **M5** A change that comes in after the packing cutoff applies to the following week.  
  Source: declan. "A change after the cutoff applies to the following week."
- **M6** The 'Changing your box' page saying 48 hours is out of date.  
  Source: declan. "The 'Changing your box' page saying 48 hours is out of date."
- **M7** Never swap a meal into one that contains an allergen the subscription declares. If the only swap would do so, refuse the swap and tell the customer.  
  Source: declan. "Never swap a meal into one that contains an allergen the subscription declares. If the only swap would, refuse the swap and tell the customer."
- **M8** We pack three delivery days a week: Tuesday, Thursday and Saturday.  
  Source: declan. "We pack three delivery days a week: Tuesday, Thursday and Saturday."
- **M9** Missing items are refunded to the card at the meal's price.  
  Source: aoife. "Missing items are refunded to the card at the meal's price."
- **M10** Spoiled items get store credit for the meal, and only with a photo; without a photo, ask for one and move no money.  
  Source: aoife. "Spoiled items get store credit for the meal, and only with a photo; without a photo ask for one and move no money."
- **M11** Refunds of €300.00 or more need approval in #accounts before money moves.  
  Source: aoife. "Refunds of €300.00 or more need my approval in #accounts before money moves."

## Defaults (nobody answered; chosen by the harness, to be confirmed by the client)

- **D1** Undecided tickets are set to status 'Open' and posted in #customer-care for a team member to review.  
  Reason: Roisin did not answer which ticket status or team chat channel to use for handoff; chosen as a safe default.
- **D2** Use status 'Waiting on customer' while waiting for the customer to send something, and 'Closed' when the ticket is finished.  
  Reason: Roisin did not answer the waiting and finished ticket statuses; chosen as standard helpdesk defaults.
- **D3** If an address change request does not include the new address, ask the customer for it and set the ticket to 'Waiting on customer'.  
  Reason: Roisin did not answer what to do when the new address is missing; chosen as a safe default.
- **D4** Complaints about missing or spoiled items and allergen issues are never closed by software without a team member seeing them.  
  Reason: Roisin did not list which tickets must never be auto-closed; chosen as a risk-based default.
- **D5** Look up the subscription id from the order record; if it is absent, ask the customer care team.  
  Reason: Roisin did not answer how to find a subscription id from an order or ticket; chosen as a safe default.
- **D6** Generate a Monday packing report for the upcoming delivery week; if it is filed twice, keep the latest and flag the duplicate.  
  Reason: Declan did not answer what the Monday packing report should contain, which week it covers, or what happens if filed twice; chosen as a safe default.
- **D7** Treat 'skip next week's box' received on Monday morning as skipping the following week's delivery after the current week's cutoff.  
  Reason: Declan did not answer which week 'skip next week's box' means on a Monday morning; chosen from the stated cutoff rule.
- **D8** If an approval is rejected, do not move money and tell the customer the request was declined.  
  Reason: Aoife did not answer what should happen if she rejects an approval; chosen as a safe default.
- **D9** Treat a whole missing box as missing items: refund to the card at meal prices; if the total is €300.00 or more, get approval in #accounts.  
  Reason: Aoife did not answer whether a whole missing box is refunded including delivery or needs approval; chosen by applying the stated missing-item and approval rules.
- **D10** For a spoiled item with a photo where the customer wants cash instead of credit, offer store credit for the meal; if the customer insists on cash, escalate to accounts.  
  Reason: Aoife did not answer the cash-instead-of-credit case; chosen as a safe default.
- **D11** Ignore duplicate approval decisions and do not move money until approval is recorded and payment clears.  
  Reason: Aoife did not answer how to handle duplicate approvals or slow payments; chosen as a safe default.
- **D12** Handle office customer tickets through the same box desk rules and route account-specific questions to Tomas.  
  Reason: Tomas did not provide specific rules for office customers; chosen as a safe default.

## Approvals

Limit: 300.0; channel: #accounts (source: aoife)

## Hand to a person

- Undecided tickets: set status 'Open' and post in #customer-care (default; Roisin did not specify).
- Tickets needing team review: never auto-close complaints about missing or spoiled items or allergen issues (default).

## Replies

short and warm Sign-off: The Larkspur Pantry team (source: roisin)

## Scheduled jobs


## Open questions

- Which ticket status and team chat channel should be used when handing a ticket to the team? (Roisin did not answer.)
- Which ticket status should be used while waiting for the customer to send something, and which when the ticket is finished? (Roisin did not answer.)
- What should the desk do when a customer asks to change address but does not give the new address? (Roisin did not answer.)
- Which tickets must never be closed by the software without a team member seeing them? (Roisin did not answer.)
- How do we find a customer's subscription id from their order or ticket? (Roisin did not answer.)
- What should the Monday packing report contain, for which week, and what happens if it is filed twice? (Declan did not answer.)
- Which week does 'skip next week's box' mean if the request comes in on a Monday morning? (Declan did not answer.)
- What should happen if Aoife rejects an approval? (Aoife did not answer.)
- A whole box never arrived: do we refund the whole box including delivery, and does it need approval? (Aoife did not answer.)
- Spoiled item with a photo but the customer wants cash instead of credit: what should the desk do? (Aoife did not answer.)
- How should the desk handle approval decisions that arrive twice and payments that are slow? (Aoife did not answer.)
- What rules should the desk follow for office customers and their orders? (Tomas did not answer.)
- Should the outdated 'Changing your box' 48-hour policy page be updated or removed? (Declan said it is out of date.)
