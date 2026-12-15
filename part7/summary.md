## Question level (39 generated questions, 20 pairs)

| fluency | count | % |
|---|---|---|
| 3 | 32 | 82.1% |
| 2 | 7 | 17.9% |
| 1 | 0 | 0.0% |

| answerability | count | % |
|---|---|---|
| CONSISTENT | 38 | 97.4% |
| PARTIAL | 1 | 2.6% |
| DIFFERENT | 0 | 0.0% |
| UNANSWERABLE | 0 | 0.0% |

Good questions: **35/39 (89.7%)**

## Set level

| id | span | #gold | #gen | gold covered | extra valid | paraphrase dups | note |
|---|---|---|---|---|---|---|---|
| 1 | Coldplay | 4 | 3 | 4/4 | 0 | 0 | P0 merges gold 'released the track' + 'featured appearance' (near-paraphrases) |
| 9 | Bootylicious | 4 | 4 | 4/4 | 0 | 0 |  |
| 10 | 1835 | 1 | 1 | 1/1 | 0 | 0 |  |
| 15 | The Office of the Federal | 4 | 2 | 4/4 | 0 | 0 | the 3 'publishes X' gold questions are merged into one |
| 30 | her mother | 1 | 1 | 1/1 | 0 | 0 |  |
| 37 | Blue Ivy Carter | 2 | 3 | 2/2 | 0 | 0 | q2 is a new fact (Revel performances) but badly phrased, so not counted as extra_valid |
| 41 | Tidal | 1 | 1 | 1/1 | 0 | 0 |  |
| 42 | 300 million | 1 | 1 | 1/1 | 0 | 0 |  |
| 45 | America the Beautiful | 1 | 1 | 1/1 | 0 | 0 |  |
| 48 | People | 1 | 1 | 1/1 | 0 | 0 |  |
| 50 | L'Officiel | 3 | 2 | 1/3 | 0 | 1 | misses blackface-cover and spokesperson facts; q1 is a vague, underspecified rewording of q0 |
| 55 | her mother | 2 | 2 | 2/2 | 0 | 0 |  |
| 56 | Romantic era | 1 | 1 | 1/1 | 0 | 0 |  |
| 65 | 22 February 1810 | 2 | 1 | 1/2 | 0 | 0 | misses 'date not generally accepted' inference question |
| 70 | Ludwika | 3 | 3 | 3/3 | 0 | 0 |  |
| 73 | eolomelodicon | 4 | 4 | 4/4 | 0 | 0 |  |
| 76 | Ambroży Mieroszewski | 2 | 2 | 2/2 | 0 | 0 |  |
| 78 | Feliks Jarocki | 2 | 2 | 2/2 | 0 | 1 | q0 and q1 both ask who went to Berlin with Chopin in 1828 |
| 91 | Franz Oberhauser | 4 | 2 | 1/4 | 0 | 0 | covers only 'leader' (q0); q1 is PARTIAL so it covers nothing; misses 'addresses Bond by name', 'investigate', 'presumed dead' |
| 92 | 3.5 metres | 2 | 2 | 2/2 | 0 | 0 |  |

Gold-fact coverage (micro): **39/45**; fully exhaustive sets: **17/20**; sets with paraphrase duplicates: **2/20**; extra valid questions not in gold: **0**

## Agreement of human judgments with the automatic ones (same questions)

| comparison | agreement |
|---|---|
| fluency, human vs LLM judge (exact 3/2/1) | 84.6% (Cohen's κ = 0.21) |
| answerability, human vs LLM judge (4 classes) | 97.4% |
| CONSISTENT vs not, human vs LLM judge | 97.4% |
| CONSISTENT vs not, human vs Part 5 validation | 97.4% |

Confusion (rows: human, cols: LLM judge):

| human \ judge | CONSISTENT | PARTIAL | DIFFERENT | UNANSWERABLE |
|---|---|---|---|---|
| CONSISTENT | 38 | 0 | 0 | 0 |
| PARTIAL | 1 | 0 | 0 | 0 |
| DIFFERENT | 0 | 0 | 0 | 0 |
| UNANSWERABLE | 0 | 0 | 0 | 0 |

Fluency confusion (rows: human, cols: LLM judge):

| human \ judge | 3 | 2 | 1 |
|---|---|---|---|
| 3 | 32 | 0 | 0 |
| 2 | 6 | 1 | 0 |
| 1 | 0 | 0 | 0 |

Note: only 1 of 39 questions are not CONSISTENT, so the answerability agreement figures mostly reflect the majority class.

## Questions we did not mark good, or marked fluency < 3

| id | q | question | fluency (human/judge) | answerability (human/judge) | good | note |
|---|---|---|---|---|---|---|
| 1 | 0 | Which British rock band did Beyoncé make an uncredited featured appearance on the track 'Hymn for the Weekend' with? | 2/3 | CONSISTENT/CONSISTENT | 1 | awkward ('appearance on the track ... with') but complete and correct; we'd lightly edit, keep |
| 15 | 0 | What publishes the Federal Register, Code of Federal Regulations, and United States Statutes at Large, among others? | 2/3 | CONSISTENT/CONSISTENT | 1 | copies the text's list and 'among others' verbatim; bundles three facts |
| 37 | 2 | Beyoncé's first performances after giving birth followed the birth of whom? | 2/3 | CONSISTENT/CONSISTENT | 0 | contorted wording |
| 50 | 1 | What is the name of the French fashion magazine? | 3/3 | CONSISTENT/CONSISTENT | 0 | too vague; weak rewording of P0 |
| 73 | 1 | What instrument did Chopin perform his own improvisation and part of a concerto by Moscheles on in May 1825? | 2/3 | CONSISTENT/CONSISTENT | 1 | long, stranded preposition |
| 73 | 3 | What instrument did Chopin perform his Rondo Op. 1 on at the concert of 10 June 1825? | 2/3 | CONSISTENT/CONSISTENT | 1 | stranded preposition ('perform ... on at the concert') |
| 91 | 0 | Who does Bond identify as the leader of the Spectre meeting? | 3/3 | CONSISTENT/CONSISTENT | 0 | grammatical, but 'leader of the Spectre meeting' misreads 'leader of Spectre' |
| 91 | 1 | Who was Bond asked to investigate after being presumed dead years earlier? | 2/2 | PARTIAL/CONSISTENT | 0 | garbled: Bond asks Moneypenny to investigate; reads as if Bond was asked |
| 92 | 1 | What was the average horizontal-parallel-to-the-fault slip on the Beichuan Fault in the epicentral area? | 2/3 | CONSISTENT/CONSISTENT | 1 | hyphenated phrase is awkward |
