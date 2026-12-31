# renewdate: spec

**For:** someone in a small office who holds a contract that may renew by itself and wants to know the last day to stop it.

**Done when:**
1. It reads dates and lengths of time in the forms contracts use, including "ninety (90) days" and "the 1st day of June".
2. The date arithmetic is right at month ends, in leap years and for business days.
3. From a whole contract it gives the end date, whether it renews by itself, the notice period and the last day to cancel. If that day has passed, it says so and gives the next one.
4. Each answer comes with the sentence it was taken from, and doubts are listed.
5. It writes a calendar file with a reminder.
6. `renewdate demo` works offline. The reader is measured on contracts from companies set aside, against a simple rule.

**Out of scope:** legal advice, scanned pages and PDF files, public holidays, ending a contract early for other reasons, languages other than English.
