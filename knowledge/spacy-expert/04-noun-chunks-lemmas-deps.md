# 04 — Noun chunks, lemmas and the dependency parse

Sources:
- https://spacy.io/usage/linguistic-features (Noun chunks; Navigating the parse tree; NER section)
- https://spacy.io/api/doc (`Doc.noun_chunks`, `Doc.sents`)
- https://spacy.io/api/token (head/children/subtree/... attributes)
- https://spacy.io/models/en (parser label list)

Retrieved: 2026-12-01. Local check: spaCy 3.8.18 + en_core_web_sm 3.8.0. All "verified" outputs below were produced by that check.

## Noun chunks
Docs: "Noun chunks are 'base noun phrases' – flat phrases that have a noun as their head." `Doc.noun_chunks` yields `Span`s "if the document has been syntactically parsed". A base NP has "no NP-level coordination, no prepositional phrases, and no relative clauses". `Span.noun_chunks` also exists.

```python
for chunk in doc.noun_chunks:
    print(chunk.text, chunk.root.text, chunk.root.dep_, chunk.root.head.text)
# docs: "Autonomous cars" cars nsubj shift | "insurance liability" liability dobj shift
```
Verified on OR text:
- "The new staple cartridges kept misfiring and the C-arm monitor was flickering." → `('The new staple cartridges', root cartridges, nsubj, head kept)`, `('the C-arm monitor', monitor, nsubj, was)`
- "We got cheap and flimsy gowns again." → `['We', 'cheap and flimsy gowns']`. Pronouns come out as chunks too.

## Navigating the tree (Token API)
| Attr | Meaning |
|---|---|
| `head` | "The syntactic parent, or 'governor', of this token." The ROOT's head is itself. |
| `dep_` | dependency label string (`dep` is the hash) |
| `children` | immediate children (`child.head == self`) |
| `lefts` / `rights`, `n_lefts` / `n_rights` | left/right immediate children, in sentence order |
| `subtree` | the token plus all its descendants, in order |
| `ancestors`, `is_ancestor(tok)` | walk up the tree |
| `left_edge` / `right_edge` | first/last token of the subtree. Docs: "don't forget to +1" when slicing |
| `conjuncts` | "A tuple of coordinated tokens, not including the token itself." |

Docs advice: "iterate over the arcs in the tree by iterating over the words in the sentence. This is usually the best way to match an arc of interest – from below".

```python
span = doc[tok.left_edge.i : tok.right_edge.i + 1]   # full phrase headed by tok
```
Verified: in "The Metzenbaum scissors were dull." `scissors.subtree` = The Metzenbaum scissors, `lefts` = [The, Metzenbaum], `ancestors` = [were].

## Lemmas
- `token.lemma_`: "Base form of the token, with no inflectional suffixes."
- Verified: `nlp.get_pipe("lemmatizer").mode == "rule"`. The rule lemmatizer uses the POS tags from `tagger` and `attribute_ruler`, so **the lemma depends on the predicted POS**. *(The lemmatizer API page itself was not fetched. The mode is confirmed locally.)*

Verified lemmas in full sentences:
| Sentence | lemma |
|---|---|
| The stapler **jammed** twice and kept **misfiring**. | jam, misfire (both VERB) |
| The gowns are **leaking** and the sutures **frayed**. | leak, fray; gowns→gown, sutures→suture |
| The Metzenbaum **scissors** were dull. | scissor |
| **clamps**, **drapes** | clamp, drape |
| **forceps** | forceps |

But in a fragment like "The jammed ." the word was tagged ADJ and its lemma stayed `jammed`. Similarly `misfiring`/`leaking` tagged NOUN kept their -ing form.

## Dependency labels used for aspect extraction
Descriptions are from `spacy.explain` (verified). The examples are verified parses.

| Label | explain() | OR example (verified) |
|---|---|---|
| `amod` | adjectival modifier | "a terrible **retractor**": terrible →amod→ retractor; "the best gloves" |
| `nsubj` | nominal subject | "The **clamp** was loose"; "The Bovie **pencil** did not work" |
| `nsubjpass` | nominal subject (passive) | "The **drapes** were torn by the scrub tech": drapes →nsubjpass→ torn |
| `acomp` | adjectival complement | "scissors were **dull**": dull →acomp→ were (head is the AUX, not the noun) |
| `dobj` | direct object | "missing a Kelly **clamp**": clamp →dobj→ missing |
| `attr` | attribute | "This is a terrible **retractor**": retractor →attr→ is |
| `neg` | negation modifier | "did **not** work": not →neg→ work |
| `conj` | conjunct | "cheap and **flimsy** gowns": flimsy →conj→ cheap (cheap →amod→ gowns) |
| `xcomp` | open clausal complement | "kept **misfiring**": misfiring →xcomp→ kept |
| `compound` | compound | "**Bovie** pencil", "**scrub** tech", "**Metzenbaum** scissors" |
| `agent` | agent | "torn **by** the scrub tech" |

Pattern for copulas: aspect = `nsubj` child of the AUX/VERB head of the `acomp`.

```python
def copular_pairs(doc):
    for tok in doc:
        if tok.dep_ == "acomp":
            for s in tok.head.children:
                if s.dep_ in ("nsubj", "nsubjpass"):
                    neg = any(c.dep_ == "neg" for c in tok.head.children)
                    yield s, tok, neg
```

## Gotchas
- `noun_chunks` and `sents` need the `parser`. Verified with `disable=["parser"]`: `noun_chunks` raises `ValueError [E029]` and `sents` raises `ValueError [E030] Sentence boundaries unset`.
- `conj` attaches to the **first** conjunct, not to the shared noun. Climb `tok.head` until you reach the `amod`, then take its head.
- Negation is attached to the verb (`work`), not to the subject noun. Check the opinion token's children *and* the head's children.
- Light verbs ("kept misfiring", "got gowns"): follow `xcomp` to the real predicate.
- The parse is less reliable on all-caps or telegraphic text ("BOVIE PAD AGAIN!!"). Have a sentence-level fallback.
- Lemmatize plural-only nouns with care: `scissors`→`scissor`, while `forceps` stays `forceps`.

## Applying this in OR Insight
- Aspect discovery: count `chunk.root.lemma_.lower()` across the corpus. Frequent roots not in the gazetteer are candidates for new patterns. Drop pronoun chunks (`root.pos_ == "PRON"`).
- Aspect-opinion pairs use `amod`, `acomp` + `nsubj`/`nsubjpass`, verb + `nsubj`/`dobj`/`attr`, `conj` sharing, `neg` flags and `xcomp` hops. Expand the aspect to its entity span if one covers it, otherwise to `doc[root.left_edge.i : root.i+1]`.
- Issue counting: compare `tok.lemma_.lower()` against an issue-lemma set, and **also** compare `tok.lower_` against inflected forms ("jammed", "frayed") for the cases where the tagger chose ADJ or NOUN.
- Add parse-based unit tests from the verified sentences above, so a model upgrade that changes a parse is caught.
