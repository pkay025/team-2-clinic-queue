# ADR-002: Identify patients by booking reference and phone number, not an account

| | |
| --- | --- |
| **Status** | Proposed |
| **Date** | 1 December 2026 |
| **Deciders** | Group 2 |
| **Milestone** | M2 |
| **Related** | NFR-05, constraint C-02 (Act 843), constraint C-07, US-01, US-02, US-06 |

## Context

Patients need to reach two things: their own booking, and their own queue position. Staff sign in with named accounts whose role governs what they can do (D-05). The question is what patients do.

The team disagreed on this. One position was that every user needs authentication or the system is not secure. The other was that patient accounts are the wrong tool here. Both have a real argument behind them, and this record exists so the argument is settled in writing rather than relitigated.

What is actually exposed to a patient who identifies themselves: their appointment date and time, their department, their queue position, and the SMS messages sent to them. **No clinical data is held at all** (constraint C-07). That matters, because the strength of the control should match what it protects.

What the users are like: many patients are on basic phones, often paying per megabyte, with varying digital familiarity (SRS 2.3). Booking is also available over a USSD-style menu, which cannot carry a password flow in any usable form.

And there is a cost to accounts that is easy to overlook: a patient credential store is itself an asset that has to be protected, and under Act 843 it is personal data we would be choosing to collect without a clear need.

## Decision

Patients will **not** have accounts. A patient is identified by **the booking reference together with the phone number used to book**. Both must match for any booking detail or queue position to be shown.

Error messages will not reveal which of the two was wrong. "We could not find that appointment" is returned whether the reference does not exist, the phone number does not match, or both.

Staff authentication is unaffected: staff sign in, and their role governs access per D-05.

## Consequences

**Positive**

- Works identically on the web and over USSD, so US-02 does not need a parallel design.
- No patient credential store to protect, breach or reset.
- Nothing to remember, so the service is usable by patients who would be excluded by an account requirement.
- Only the phone number is collected, which satisfies C-07 and keeps the Act 843 data map small.

**Negative**

- **This is weaker than an authenticated session, and we should say so plainly.** Anyone holding both the reference and the phone number can see that booking. A family member with access to the patient's phone can see it.
- A booking reference sent by SMS is visible on a lock screen.
- Patients cannot see a history of past appointments, because there is no account to attach one to.
- Rate limiting becomes the main defence against guessing, rather than authentication.

**Mitigations**

- Booking references are random, not sequential, so neighbouring references do not belong to neighbouring patients.
- The lookup endpoint is rate-limited by phone number and by source address.
- Lookup failures are logged so repeated guessing is visible.

## When this decision should be revisited

**If the system ever displays more than the appointment time, department and queue position**, this decision no longer holds and patient authentication becomes necessary. In particular, adding any clinical information, test results, prescriptions or visit history requires moving to at least a one-time code sent by SMS before access is granted.

This is written as a trigger, not a vague intention. The condition is checkable: if a new story adds a field to what a patient can see, the author must check it against this paragraph.

## Alternatives considered

| Alternative | Why rejected, or when it would win |
| --- | --- |
| **Booking reference alone** | Too weak. A reference can be read off a screen or guessed, and it is the only thing standing between a stranger and a patient's appointment details. |
| **One-time code sent by SMS before showing details** | Genuinely stronger, and it works over USSD. Rejected for now because it adds a round trip and an SMS cost to every lookup, and because the data protected does not yet justify it. **This is the option we move to** when the revisit trigger above fires. |
| **Full patient accounts with passwords** | Highest friction, excludes the least digitally confident patients, cannot work over USSD, and creates a credential store we would then have to protect. The cost is real and the benefit over a one-time code is small for this data. |
