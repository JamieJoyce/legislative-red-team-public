# Showing an analysis while it is still running

Written November 17, 2026 by Claude, from the project lead's description. It was a plan; the
project lead chose a design on November 18, 2026 and it is being built (D104). The spec it
became is `docs/spec-live-analysis.md`, which settles the questions this plan left open about
when findings appear. The project lead asked for it to be planned first: "this live
populating interface is something that would be nice, but we probably need to plan this out
because I don't want it to be clunky. I don't want to have to constantly refresh. And yeah,
we don't want it to be also too expensive."

## What was asked for

"Maybe there's a way in which we can have a more immediate response, like as everything is
being analyzed, it shows the full analysis version of the bill. So it begins with, like, an
animated highlight of specific text, and all of the different tabs that show all the
loopholes and gaps just get populated as the analysis comes back. And then there's some sort
of indication that the analysis is complete."

The purpose the project lead gave it: "almost immediately people are starting to see things
they can read, and they can see the work happening, which will probably give them a little
bit more patience to wait however many minutes it's going to take, especially when it comes
to extremely long omnibus bills."

## Short answer: yes, and most of the parts exist

- The pipeline already finishes in waves. `pipeline.run` completes a wave of independent
  steps before scheduling the next, so there are already six points in a run where new
  material exists (D93).
- The server already models an analysis as a job with an id and a poll address.
  `api/server.py` (retired November 18, 2026 for `api/web.py`, D113) held `JOBS[id]` and served `GET /analysis/<id>`, which then answered
  `running` and then `done`.
- Section review already walks the bill one section at a time, so which section is being
  read is known at every moment. That is what the animated highlight needs, and it needs no
  model call of its own.
- **It adds no model cost.** The same calls are made in the same order. What is added is
  HTTP traffic and the work of writing the interface.

Three things are missing and all three are small: a progress callback on `pipeline.run`, a
growing record on the job rather than one final result, and the page.

## The constraint that decides the whole design

**A finding is not final when the step that found it returns.** The skeptic, P07, exists to
knock findings down, and the nine gates run after the pipeline. A finding shown at wave two
can be dropped at wave three by the skeptic or refused at the end by a gate.

So the obvious implementation, pushing findings to the page as each step returns, would show
a reader a finding and then take it away. That is the clunkiness the project lead does not
want, and it is worse than clunky: it would put an unverified claim in front of a reader,
which is what the gates exist to prevent (`docs/roadmap.md`, "How version 1 is checked").

**The rule this plan proposes: nothing is shown until it is final, and the stream carries
progress rather than conclusions.** A reader sees the work happening and reads what has
settled. Nothing on the page is ever removed or edited once drawn.

## What is honestly final, and when

| When | What can be drawn | Final? |
| --- | --- | --- |
| Immediately, before any model call | The bill's own text, its section tree, the heading of every section, counts of sections and characters | Yes. `api/intake.py` produces all of it with no model call |
| During the run, continuously | Which section is being read right now, which steps have finished, how many are left | Yes, as progress. It is a statement about the tool, not about the bill |
| After wave 1 | Classification: the vehicle, function, stage, legal force, laws amended, committees, money (P01) | Yes. Nothing later revises it, and it is what decides which later steps run |
| After wave 2 | The stated purpose, the findings section, the title, and each promise checked against the text (P02). The questions the measure raises (P03) | Yes. The skeptic reviews findings, not these |
| After wave 3 | Which findings survived the skeptic | Yes for the count, not yet for the text |
| After wave 6 and the gates | Each finding, with its quoted passage, in the register the reader chose | Yes |

So a reader sees the bill and its structure at once, the classification within seconds, the
purpose and the questions within a minute or two, and the findings as they clear the gates.
The tabs fill in that order. On the GRANITE run, waves one and two finished inside the first
of four minutes (D101), so most of the wait is spent with the page already readable.

## Where the gates could run earlier, which is the one real speed-up available

Gates 1, 2, 3 and 9 are per claim and depend on nothing after the step that produced the
claim. Gates 7 and 8 need the skeptic and the current-law check. Running the per-claim gates
as each claim is anchored, rather than all nine at the end, would let a finding appear as
soon as the skeptic has passed it instead of after the whole run. That is a change to
`api/analyse.py`, not to any gate, and it changes no verdict: the same gates run on the same
claims. It should be measured before being assumed to help.

## The mechanism, and why not a refresh

Two options, and this plan recommends the first.

**Polling a small JSON, every two seconds.** `GET /analysis/<id>` already exists and already
returns JSON. It would return the job's growing record: which steps are done, which section
is being read, and the material that has become final. The page keeps what it has drawn and
appends what is new. No page refresh, no server state beyond the job, and it survives a
dropped connection, a sleeping laptop and any proxy in between. The cost is one small request
every two seconds per viewer, which for a four minute analysis is about 120 requests.

**Server-sent events.** The server holds the connection open and pushes each change.
Smoother, no polling interval, and implementable in the standard library with
`text/event-stream`. It costs one held connection per viewer, needs a heartbeat to survive
proxies, and has to be reconnected and caught up when it drops. Worth revisiting if polling
turns out to feel coarse, and not worth the extra failure modes first.

Either way the page never reloads: it is one document whose contents grow.

## What the page needs, which is the part that is not built

- A **progress feed**: the eleven steps as a list, each one pending, running or done, with
  the section being read named while P04 runs.
- The **highlight**: the bill's own text with the current section marked. The section tree
  from intake gives exact character spans, so this is a span lookup, not a search.
- **Tabs that fill**, in the order the table above allows, each with a quiet "still working"
  state rather than an empty one.
- A **completion mark** that is unmistakable, because the difference between "still thinking"
  and "finished and found nothing more" is the whole of a reader's trust.
- No spinner that implies something is stuck. The project lead's own words are the test:
  smooth, no refreshing, and the reader can see the work happening.

## Cost, stated plainly

| | |
| --- | --- |
| Model cost | Unchanged. The same calls in the same order |
| Server cost | About 120 small JSON responses per four minute analysis, per viewer |
| Risk to correctness | None, if the rule above holds: progress is streamed, conclusions are not |
| Engineering | A callback on `pipeline.run`, a growing job record, the page |

## What is not settled and belongs to the project lead

- Whether the per-claim gates should run early so findings appear sooner, which is the only
  change here that touches the analysis path.
- What a reader sees when a run finds nothing at all, and what the completion mark says then.
- Whether a very long bill should show its first sections' findings before the rest are read,
  which would mean the section-review findings clear the gates in batches rather than
  together. That is a real change to how a result is assembled and should be decided with
  measured timings from an omnibus bill, not from GRANITE.
