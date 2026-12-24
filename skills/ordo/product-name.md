# Product name

> Read once per project, at `ordo` step 6. Kept separate because inclusion in
> `SKILL.md` would load it on every turn of every phase for a ten-minute activity.

## Why a separate phase

The first-phrase slug (`url-shortener`, `invoice-bot`) is a directory name, not
a product name. Left unchanged, it quietly reaches repositories, UI headings,
and customer presentations; renaming later means changing links, domains, and bookmarks.

Name the product after brainstorming and **before** documents: earlier, the
product is insufficiently understood and candidates describe technology rather
than purpose; later, the spec, design reference, and tasks already carry the wrong name.

## Input

The intake, research report, and brainstorm decisions suffice. Establish exactly
four things: **what the product does**, **for whom**, **in which market** (languages
in which the name will be spoken), and **who sees the name** — only the owner, or
also a customer, partner, and their clients.

External visibility changes the filter: readable in market languages, pronounceable
in English, and no collision with another brand in the same niche.

## Building candidates

- **Latin first, not exclusively.** Greek or a market-language word is acceptable
  if it captures the purpose more precisely.
- **The word must mean something.** Choose a literal meaning fitting the product,
  not a vaguely Roman sound. `Promus`, a steward receiving supplies into storage,
  fits invoice receipt; `Vigil`, a night watchman, fits a security review system.
  A beautiful meaningless word is noise that cannot be explained to a customer.
- **Two to four syllables**, readable without instruction.
- **Check pronunciation and meaning in intake market languages**: no ordinary,
  rude, or comical meanings, and no required diacritics.
- **Avoid names resembling a partner's or customer's product.** Do not imply a
  sub-brand of another company; ending the relationship would force a rename.
- Prepare **five candidates**, at least three Latin.

## Check availability before presenting

Never show an unchecked candidate: the owner may choose it, forcing a second pass.
For each:

```bash
dig +short NS <имя>.com <имя>.app <имя>.io          # quick elimination
whois <имя>.com | grep -iE "Creation Date|No match|NOT FOUND|Domain not found"
gh search repos <имя> --limit 5                      # existing same-name project
```

**No NS records does not mean available.** Registered domains can be undelegated.
Use `whois` as the source; `dig` only narrows candidates. Verified on
`annona.com`: no NS, registered since 2000.

If externally visible, also search the niche (<имя> plus a market keyword).
An occupied domain is manageable; a same-segment brand collision is more expensive.
Short Latin-word `.com` domains are usually taken; keep a good candidate and use
a compound domain.

## Presentation

Shortlist: word → literal meaning → product fit → pronunciation risk → availability
result. Recommend one with rationale; present others without persuasion.
**Always** offer another round: owner preference is the main filter; another
round costs less than an unwanted name.

After two unsuccessful rounds, ask for a starting word or image before building
a third around it.

## After selection

1. Record the decision in `decisions.md`, `кто: owner`, as a concise neutral
   requirement with rejected candidates; the rationale for rejecting X will matter later.
2. Align the directory slug with the name. After a rename, **repair worktree
   branches** with `git worktree repair` in the main repository; otherwise
   worktrees silently point to a nonexistent path.
3. If no repository exists, create it with the new name in step 8. Otherwise
   `gh repo rename <имя>` updates the remote and redirects old links; then
   update repository links in documents.
4. Use the name in phase 5 documents and the UI heading.

## Avoid

- **Assigning a name silently.** The owner will revisit even a good name later,
  after links already exist.
- **Recommending unchecked availability.** An impression is not a check.
- **Dragging out the phase.** Ten minutes, not another project: five candidates,
  checks, selection.
