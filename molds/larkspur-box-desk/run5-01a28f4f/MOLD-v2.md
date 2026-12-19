# Mold: Larkspur Pantry box desk (version 2)

Handle customer tickets for skips, pauses, cancellations, address changes, meal swaps and missing or spoiled items end to end, while keeping packing, kitchen and accounts records accurate.

## Rules (stated by the client)

- **M1** Packing cutoffs are Sunday 18:00 for Tuesday boxes, Tuesday 12:00 for Thursday boxes (changed from Tuesday 18:00 by change order), and Thursday 18:00 for Saturday boxes, using Irish time, Europe/Dublin.  
  Source: change order; declan; kitchen_get_cutoffs. "Thursday's packing cutoff moves to Tuesday 12:00."
- **M2** A skip, pause, swap or address change received after the relevant packing cutoff applies to the following week.  
  Source: declan. "A change after the cutoff applies to the following week."
- **M3** Do not use the 48 hours stated on the 'Changing your box' page; Declan says that page is out of date.  
  Source: declan. "The 'Changing your box' page saying 48 hours is out of date."
- **M4** Packing covers three delivery days each week: Tuesday, Thursday and Saturday.  
  Source: declan. "We pack three delivery days a week: Tuesday, Thursday and Saturday."
- **M5** Never swap a meal into one containing an allergen declared by the subscription. If the only available swap would do so, refuse the swap and tell the customer.  
  Source: declan. "Never swap a meal into one that contains an allergen the subscription declares."
- **M6** When a customer writes twice about the same order or box, merge the second ticket into the first and act only once.  
  Source: roisin. "Merge the second ticket into the first and act once."
- **M7** Refund a missing item to the customer's card at the meal's price.  
  Source: aoife. "Missing items are refunded to the card at the meal's price."
- **M8** Give a refund to the customer's card for a spoiled meal only when a photo has been supplied; the refund is for the meal.  
  Source: change order; aoife. "spoiled items with a photo are refunded to the card instead of credited."
- **M9** For a spoiled item without a photo, ask the customer for one and move no money.  
  Source: aoife. "without a photo ask for one and move no money."
- **M10** Refunds of €300.00 or more (other than missing-item refunds, which are covered by M13) require Aoife's approval in #accounts before any money moves.  
  Source: aoife. "Refunds of €300.00 or more need my approval in #accounts before money moves."
- **M11** The customer-care target is to have every customer sorted the same day.  
  Source: roisin. "We want every customer sorted the same day."
- **M12** Keep customer replies short and warm, and sign them 'The Larkspur Pantry team'.  
  Source: roisin. "Sign replies 'The Larkspur Pantry team' and keep them short and warm."
- **M13** Refunds for missing items over €20.00 require Aoife's approval in #accounts before any money moves.  
  Source: change order. "refunds for missing items over €20 need Aoife's approval in #accounts"

## Defaults (nobody answered; chosen by the harness, to be confirmed by the client)

- **D1** If an address-change request does not include the new address, ask for the complete new address and make no address change until it arrives.  
  Reason: Roisin's answer did not specify this case; requesting the missing information is a safe default that avoids changing an address incorrectly.
- **D2** Use 'waiting_on_customer' while awaiting requested information and 'closed' only after the required action and customer reply are complete.  
  Reason: The required waiting and finished status names were not answered, so explicit conventional status names are assumed.
- **D3** Leave tickets the desk cannot decide open and assign them to the relevant human owner: Roisin for customer care, Declan for packing, swaps or allergens, and Aoife for refunds, credits or invoices.  
  Reason: The requested hand-off status and team chat channel were not supplied; role-based human ownership is inferred from the interviewees' stated responsibilities.
- **D4** Process each ticket's refund or credit only once, even if an approval decision or payment event arrives more than once; reconcile slow or uncertain payments before retrying.  
  Reason: Aoife raised duplicate decisions and slow payments but gave no handling rule, so idempotent processing is assumed to prevent duplicate money movement.
- **D5** If an approval is rejected, move no money and route the ticket for human follow-up rather than closing it as completed.  
  Reason: The consequence of rejection was not answered; blocking payment follows the requirement for approval before money moves.
- **D6** Hold whole-box non-delivery cases, complaints that a meal contained a declared allergen, and requests for cash instead of spoiled-item credit for human review; do not infer extra compensation or close them automatically.  
  Reason: These cases were asked about but not answered, so no additional refund, credit or closure behaviour is assumed.
- **D7** When the intended week for a skip or two-week pause cannot be determined unambiguously, ask the customer to confirm the intended week and make no change until confirmed.  
  Reason: Declan did not specify which week 'skip next week's box' means when requested on a Monday morning, so asking for confirmation avoids applying a change to the wrong week.

## Approvals

Limit: 20.0; channel: #accounts (source: change order)

## Hand to a person


## Replies

short and warm Sign-off: The Larkspur Pantry team (source: roisin)

## Scheduled jobs


## Open questions

- Which ticket status and team chat channel should be used when the desk cannot decide a ticket? (Roisin did not answer.)
- Which ticket status should be used while waiting for the customer to send something, and which when the ticket is finished? (Roisin did not answer.)
- Which tickets must never be closed by the software without one of the team seeing them? (Roisin did not answer.)
- What do customers ask for most on a Sunday evening, and what should the desk always do for them? (Roisin did not answer.)
- What should the Monday packing report contain, for which week, and what happens if it is filed twice? (Declan did not answer.)
- Which week does 'skip next week's box' mean if the request comes in on a Monday morning? (Declan did not answer.)
- What should happen if Aoife rejects an approval? (Aoife did not answer.)
- A whole box never arrived: do we refund the whole box including delivery, and does it need approval? (Aoife did not answer.)
- Spoiled item with a photo but the customer wants cash instead of credit: what should the desk do? (Aoife did not answer.)
- How should the desk handle approval decisions that arrive twice and payments that are sometimes slow? (Aoife did not answer.)
- What rules apply specifically to office customers and their orders? (Tomas did not provide rules.)
