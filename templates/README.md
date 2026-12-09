# Knowledge base

What this repo's people and agents have learned, as linked notes. Open this folder in Obsidian ("Open folder as vault") to browse the graph. Created by the `knowledge-graph` Claude Code plugin.

## Read before working

```
kg search "<what the task is about>"   # ranked notes + linked neighbours
```

Search in both languages if the vault mixes them. Open the notes the results point to.

## Write back while working

When you learn something worth keeping (a definition, a decision, where a thing lives, a dead end, a preference):

```
kg new "Title" --type concept --alias "other name" --desc "one line"
```

Then edit the body. Link related notes with `[[Title]]`. One note per idea. `kg new` refuses a duplicate and prints the existing note: update that one instead.

## Note format

```yaml
---
title: Trial
type: concept            # concept | decision | howto | dead-end | preference | source
aliases: [essai, free trial]
description: One line an agent can read instead of opening the note.
status: auto             # verified | auto | stale
verified: 2026-12-09     # date a person checked it
sources: [docs/billing.md]
superseded_by: ""
---
```

- `auto`: written by an agent, not yet checked. `verified`: a person checked it. `stale`: known to be out of date.
- Never rewrite a `verified` note automatically: append `## Proposed update (<date>)` with `kg propose`.
- Date facts that can change ("as of 2026-12").
- No email addresses, no names of customers or private people.

## Maintenance

```
kg index    # regenerate index.md
kg check    # fields, statuses, broken links, emails
```
