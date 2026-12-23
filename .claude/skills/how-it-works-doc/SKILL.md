---
name: how-it-works-doc
description: Writes and updates the plain-language document that explains to Matt how the workforce results are put together, so he can follow and weigh in on the method without reading code. Use when asked for the how-it-works doc, the code overview, or the doc for Matt, and after any change to a decision that affects the results.
---

# How-it-works doc for Matt

## What this doc is for
Matt is the PI. He knows the workforce programs, RCTs and labor economics, but he is one
step removed from the code, which is written with AI. This doc is how the method reaches
him. His test: "If I want to learn how this works, I should be able to read this doc
instead of looking at the code." So the doc explains how each result is built and which
choices shape it, in words he can check and respond to. It is not a replication guide or a
map of the code; he doesn't need to know which script does what.

## Output
- paper/how_it_works.tex, compiled to paper/how_it_works.pdf with pdflatex (two passes).
- Aim for 4-6 pages. If it runs longer, cut detail before cutting clarity: Matt reads all
  of a short doc and skims a long one.
- Date it on the first page.

## Suggested structure
The layout will change with Matt's feedback, so treat this as a starting point. The
readability rules below are what must hold.
1. The short version (one page at most). The question, the programs, what the results
   show (the kind of comparison, not the numbers), and how they are built, in a few plain
   paragraphs. A reader who stops here should still know the overall method.
2. How the results are put together. Follow the path a person takes through the method:
   who is in the sample, how their wages are measured, how years are lined up around
   enrollment, how treated and control are compared, and what each table and figure then
   shows. Explain each step in plain words with the reason for it. Carry one invented
   person through the steps where it makes the rule concrete.
3. Decisions that shape the results. One short entry per decision: what we chose, the
   main alternative, why we chose it, and where it comes from (the paper, Ruhi, a program
   report). This is the section Matt is most likely to act on, so keep each entry
   self-contained.
4. What is test-only. A few lines on what exists only because we are working outside
   Census with synthetic data (fake IDs, the synthetic databank, planted effects), so
   Matt knows what to ignore when judging the method.
End with one line saying where the code and the decisions log live, for anyone who wants
to go further.

## Hard writing rules
- The summary box at the top is titled "Summary Box".
- There is no questions-for-Matt section. Open items live in DECISIONS.md and get
  raised in chat, never in the doc.
- Section headers are plain nouns naming the contents: Sample, Wages, Event years,
  Treatment effects, Results and output, Decisions, Synthetic data. Never clever or
  metaphorical headers.
- In Results and output, use the exact titles of the tables and figures as they
  appear in the results PDF, never a paraphrase of what they are.
- Notation for definitions ("effect = treated mean - control mean", "cell = one program
  x one site x one lottery"); plain short sentences for procedures and exceptions. Never
  re-explain a term the reader knows.
- One idea per bullet, usually one clause. A bullet that needs two sentences gets
  split or cut.
- State every rule positively. Banned scaffolds: "X, not Y", "not X but Y", "rather
  than", "instead of", "we do X; we don't do Y". If a rejected alternative matters,
  it goes in the Decisions table and nowhere else.
- Reasons appear only in the Decisions table, one clause each. A section bullet
  states the rule and stops; never defend a choice nobody questioned.
- Never explain a convention inherited from oi-build or already known to Matt. Name
  it with a source tag, like "(oi-build's income rule)", and move on.
- No em dashes, no triads, vary bullet length.
- Owner wording: the user's wording in the doc stays as written; a regeneration changes
  it only to fix a fact. Exceptions, listed here, are wording kept even though it bends a
  hard rule:
  - "(for now)" on the effect line, which flags strata fixed effects as pending.
- Final pass before handover: search the doc for the banned scaffolds, and delete any
  clause whose only job is answering an objection nobody raised.

## Content rules
- Describe the method as it is now; leave out its history ("previously", "we changed",
  "no longer").
- Name things by meaning, never by variable or file name ("enrollment year", not
  enroll_year).
- Use the fixed terms below, one term per idea.
- Don't quote results numbers; refer to the results PDF. Parameters that define the
  method (the wage years, the dollar year, the top-code, the event-year range) belong in
  the doc.
- Never include raw tax variable names, values or counts from real data. The doc lives
  outside Census.
- Invented examples use round numbers and say they are invented.

## Fixed terms
- Program: one of the six evaluations (ERA, SEIS, WorkAdvance, STED, Year Up PACE, Year Up
  PTC).
- Site: a location within a program.
- Cell: one program at one site, the unit within which people were randomized. PTC is one
  cell; STED Los Angeles is one cell.
- Treated / control: the two groups created by random assignment.
- Enrollment year: the year a person was randomly assigned.
- Event year: years since enrollment; event year 0 is the enrollment year.
- Wages: a person's own W-2 wages, in 2025 dollars, top-coded at $200,000 per year.
- Effect: treated mean minus control mean.
- Participant list: the list of people in the six programs with their program, site,
  enrollment year and treatment status.

## Sample entry (the style to match)
The Treatment effects section of the current doc. Maria is the invented participant the
italic lines follow (treated, Year Up PACE Boston, "July 2015" cohort).

```latex
\section{Treatment effects}

\begin{itemize}
\item Effect = treated mean $-$ control mean (for now).
\item Cell = one program $\times$ one site (for PTC it's the whole program). 37 total.
\item Wages over years 2 to 5: person average first.
\item A program's effect averages its cells, weighted by number treated.
\item STED LA's two arms share one control group and count as one pooled cell.
\end{itemize}

\maria{treated in PACE $\times$ Boston: 150 treated, 75 control. PACE = nine cells averaged, Boston's weight = 150.}
```

## Where the content comes from
- Decisions come from code/DECISIONS.md and the code. If the two disagree, stop and report
  it rather than picking one.
- Don't add decisions that aren't in either.
- Update the doc when a decision it describes changes. Keep it at the level of decisions
  and reasons, which change rarely, rather than code details, which change often.

## Reader test (repeat until it passes)
Give a fresh agent with no access to the repo only the doc's text, and have it answer
these questions from the doc alone:
- Who is in the sample, and who is left out and why?
- How is "wages" measured, and what happens in a year with no W-2?
- What does event year 0 mean, and how is it set for Year Up?
- How is a program's effect computed from its sites?
- Why does ERA start in 2002?
- What in this project is test-only?
Check each answer against DECISIONS.md. Fix the doc wherever an answer is wrong, missing or
needs code to answer, then rerun the test. When handing over, report the answers, what was
fixed, and the page count.
