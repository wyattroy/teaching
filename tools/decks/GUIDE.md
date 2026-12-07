# Writing mini deck content

Each workshop becomes one entry in a JSON list. `gen.py` turns entries into a .pptx mini deck;
`check.py` checks them first. Copy the style of the three finished samples in `data.json`
(Name Tag Challenge, How to Read Readings, Energy Audit). Ignore the template entry.

## Deck layout (what each field fills)
1. Cover (dark): kicker, name, goal, facts. Speaker notes: cover_notes.
2. "Workshop at a glance": time, size, mode cards; materials; tags.
3. "Prep before class": prep bullets; run of show (each step's short label + time); total.
4. One slide per step: "STEP i OF n · I TALK / YOU DO / WE SHARE", title, body bullets,
   a timer circle with the step time, "who" under the circle. Speaker notes: the facilitator script.
5. "Make this workshop your own": teach bullets (TEACHING THIS WORKSHOP) and learn bullets (LEARNING ON YOUR OWN).
6. Credits (dark): "Made by Wyatt Roy", first_run, the license line, then "Part of {series}: {seq}."
   (or part_of instead; part_of "" leaves that line out).

## Fields
- out: file name only, "<series-slug>-<NN>-<workshop-slug>.pptx", e.g. "design-magic-02-fail-wall.pptx" (NN = the sheet's Seq #, two digits).
- name: the workshop name as in the sheet (column C), unless the sheet name is unclear.
- series: short series name (see your brief). seq: "workshop N of T" (N = Seq #, T = rows in that series in the sheet).
- kicker: series and seq in capitals, joined by two spaces, a middle dot, two spaces: "DESIGN MAGIC  ·  WORKSHOP 2 OF 22".
- goal: one sentence, what people can do or see afterwards (2 lines max on the cover).
- makes: a phrase (no final period, under 90 characters) for "You'll make" on the library tile: the thing each person leaves with,
  e.g. "A paper plane with its own airline name, logo and price point". Not on the slides.
- featured, hook (optional): `"featured": true` puts the workshop in the library's carousel shortlist; `hook` is its one-line
  pitch there (under 90 characters). The carousel starts on a random featured workshop each visit.
- facts: "<time>  ·  <size>  ·  <mode>" in sentence case, e.g. "10 min  ·  Pairs  ·  Solo, then pairs".
- time: "10 min". size: "Any size", "Pairs", "Whole class", "Groups of 3"... mode: "Solo", "Pairs", "Group", "Solo + pairs", "Pairs + group".
- materials: one sentence, what each person needs and what the room needs.
- tags: from fun, five-minute, playful + creative, standalone, serious, theoretical; joined "  ·  ".
- prep: 2–4 bullets: what to print, cut, gather, set up.
- steps: 2–6 steps (8 max). Each: type ("talk" = I talk, "you" = You do, "share" = We share),
  short (one or two words for the run of show), title, body (2–4 bullets, 5–6 max), time ("m:ss",
  or "h:mm:ss", or "Day 1"), who ("Whole room", "Alone", "In pairs", "In threes", "Table groups"...), notes (what the facilitator says and watches for).
- total: sum of the step times, "m:ss" (check.py verifies the sum when all are m:ss).
- teach: 3 bullets (how to run it with a group, how to shorten or stretch, what to watch for or what pairs well).
- learn: 3 bullets (how to do this workshop alone, how to test the result, how to take the idea further).
- made_by: "Wyatt Roy". first_run: one sentence on where and when it first ran.
- cover_notes: 1–2 sentences for the facilitator: where the workshop sits and why it works.

## Wording rules (check.py enforces most of these)
- Every title, short label and "who" names its subject. Never "it", "its" or a trailing "this/that/them"
  in a title or label: "Sort your work into the four zones", not "Sort it". In body bullets, name the thing
  too unless the noun is in the same bullet.
- En-dash (–) only. Never an em dash or a double hyphen.
- Plain words, sentence case. "You do" step titles are short commands. Share step titles are the question everyone answers.
- No email addresses, phone numbers, passwords, links, or student names or student work.
- Stay true to the source slides. Where you split or fill in a step the source doesn't spell out, say so in that step's notes
  ("The original slide only says ... These steps are one way to run this workshop.").
