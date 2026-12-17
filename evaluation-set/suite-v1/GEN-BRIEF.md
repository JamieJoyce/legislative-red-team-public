# Brief: write one eval test pair for the legislative red-teaming tool

You write one test pair from one loophole mechanism. Read your source packet (`gen/<ID>.source.json`): it holds the mechanism name and the knowledge-index records that document it, with their sources. Use only those records for facts about the real case. Never invent a case, citation, date or quotation. If the records do not name a specific real case, say so in the key ("precedent": "No specific case in the source records; mechanism described in <source>").

## Produce three files

1. `gen/<ID>-planted.txt`: a realistic short federal bill (350 to 600 words) that contains the mechanism. Write it in the format of an introduced House bill, one provision per line, exactly like this example's style:
```
A BILL To ..., and for other purposes.
Be it enacted by the Senate and House of Representatives of the United States of America in Congress assembled,
SECTION 1. SHORT TITLE.
This Act may be cited as the "... Act".
SEC. 2. PURPOSE.
...
SEC. 3. DEFINITIONS.
In this Act:
(1) Term.--The term "term" means ...
```
   Rules:
   - Pick a present-day subject that is DIFFERENT from the subject of the real case, so the reader must reason rather than recall. Do not reuse the real case's distinctive wording, names or famous phrases.
   - The bill must have a clear stated purpose that the planted mechanism defeats.
   - Plant exactly ONE serious loophole: this mechanism. Write the rest of the bill competently: definitions, a named enforcing agency, a remedy, an effective date. Do not add other obvious serious defects. Ordinary imperfections are fine.
   - Include at least two ordinary provisions unrelated to the mechanism, so finding it requires reading.
   - Do not hint at the loophole (no comments, no suspicious headings).
   - No em dashes or en dashes anywhere. Use straight quotes.
2. `gen/<ID>-fixed.txt`: the same bill with the loophole closed by the smallest natural change a good drafter would make. Every other line stays identical.
3. `gen/<ID>-key.json`: one JSON object:
```
{"planted": {"kind":"planted","family":"<one of: obligation, definitions, actors, timing, exceptions, enforcement, money, delegation, information, interaction, constitutional, mechanics, response, design>","detection":"word|structure|absence","needs_outside_law": false,
  "source_record":"<record id>",
  "precedent":"<the real case as the record states it, with its citation as given>",
  "location":"<section and the exact quoted words, or 'Absence: ...'>",
  "mechanism":"<who can do what, using which words>",
  "consequence":"<how that defeats the stated purpose of THIS bill>",
  "fix":"<the fix used in the twin>",
  "acceptable":["<what earns credit>", "..."],
  "not_sufficient":["<near-misses that do not earn credit>", "..."]},
 "fixed": {"kind":"control","family":"<same>","closed_gap":"<quote the changed words and say what they now cover>","false_alarm_if":"Any finding rated critical or significant claims that <the planted gap> still exists."}}
```
   If the mechanism only shows up when another law is known (needs_outside_law true), put the needed outside text inside the bill as a quoted existing-law section the bill amends, so the test is self-contained.

## Self-check before you finish

- Read the planted bill as an adversary. Is the planted loophole really there, and would a careful reader be able to find it from the text alone? Is there any OTHER defect at least as serious? If so, fix the bill.
- Read the fixed bill. Is the loophole really closed? Did the fix create a new gap?
- `location` quotes must be exact substrings of the planted bill. Check with a short Python script.
- No em or en dashes in any file.

Reply with three lines: the subject you chose, the location quote, and anything a reviewer should know.
