// =====================================================================
// style.typ: layout for Quarto reports rendered to PDF with Typst
// Tested with Quarto 1.11.10
//
// HOW TO REUSE
// 1. Copy this file next to your .qmd file.
// 2. Put these settings at the top of the .qmd, between the two --- lines:
//
//      title: "Title"
//      subtitle: "Subtitle"               (optional)
//      author: "Name"
//      date: 2026-12-28
//      date-format: "MMMM D, YYYY"
//      abstract: |-                       (optional)
//        Text of the abstract, indented by two spaces.
//      bibliography: references.bib       (optional)
//      link-citations: true
//      format:
//        typst:
//          citeproc: true
//          number-sections: true
//          papersize: us-letter
//          margin:
//            x: 1in
//            y: 1in
//          fontsize: 11pt
//          mainfont: "Libertinus Serif"
//          include-in-header:
//            - file: style.typ
//
// 3. Render with:  quarto render report.qmd
//
// SNIPPETS FOR THE .qmd FILE
//
// Theorem box (keep the blank lines around the text):
//      ```{=typst}
//      #theorem-box[
//      ```
//
//      **Theorem 1 (Name).** *Statement.*
//
//      ```{=typst}
//      ]
//      ```
//
// Figure, with a bold short title. Refer to it with @fig-name:
//      ![**Short title.** Details.](figures/name.svg){#fig-name width=100%}
//
// Table caption, on the line after the table. Refer to it with @tbl-name:
//      : **Short title.** Details. {#tbl-name tbl-colwidths="[15,85]"}
//
// Numbered equation. Refer to it with @eq-name:
//      $$
//      a = b
//      $$ {#eq-name}
//
// Footnote:       Text.^[See <https://example.com>.]
// Page break:     {{< pagebreak >}}
//
// References with hanging indents, at the very end of the file:
//      ## References {.unnumbered}
//
//      ```{=typst}
//      #show: references-style
//      ```
// =====================================================================

// ---- Colors: change these to restyle the whole report ----
#let accent = rgb("#1F5673")
#let pale = rgb("#F2F6F8")
#let muted = rgb("#5F6B73")

// ---- Text ----
#set text(hyphenate: false)
#set block(spacing: 0.75em)
#set list(indent: 0.6em, spacing: 0.75em, marker: text(fill: accent)[•])
#show list: set block(above: 0.9em, below: 1.1em)

// ---- Headings ----
#show heading: set text(fill: accent)
#show heading.where(level: 1): set text(size: 1.05em)
#show heading.where(level: 1): set block(above: 1.7em, below: 0.8em)
#show heading.where(level: 2): set block(above: 1.4em, below: 0.7em)

// ---- Equations ----
#show math.equation.where(block: true): set block(above: 1em, below: 1em)

// ---- Links and cross-references ----
#show link: set text(fill: accent)
#show ref: set text(fill: accent)

// ---- Figures and tables ----
#show figure: set block(above: 1.6em, below: 1.8em)
#show figure.caption: it => block(width: 100%, inset: (x: 1.5em))[
  #set align(left)
  #set par(justify: false)
  #set text(size: 0.9em)
  #text(fill: accent)[#strong[#it.supplement #context it.counter.display(it.numbering).]]
  #it.body
]
#show table.cell.where(y: 0): strong
#show table: it => block(
  stroke: (top: 0.9pt + accent, bottom: 0.9pt + accent),
  inset: (y: 2pt),
  it,
)

// ---- Theorem box ----
#let theorem-box(body) = block(
  width: 100%,
  above: 1.3em,
  below: 1.3em,
  inset: (left: 1.1em, right: 1em, y: 0.9em),
  fill: pale,
  stroke: (left: 2.5pt + accent),
  body,
)

// ---- References ----
#let references-style(doc) = {
  set par(hanging-indent: 1.5em, justify: false)
  set block(spacing: 1em)
  doc
}

// ---- Title block, and page header from page 2 on ----
#let quarto-article = article
#let article(
  title: none,
  subtitle: none,
  authors: none,
  date: none,
  abstract: none,
  abstract-title: none,
  keywords: (),
  ..rest,
  doc,
) = {
  let names = if authors == none { () } else { authors.map(a => a.name) }
  set document(title: title, keywords: keywords)
  set page(header: context if counter(page).get().first() > 1 {
    set text(size: 0.8em, fill: muted)
    title
    h(1fr)
    names.join(", ")
    v(-0.5em)
    line(length: 100%, stroke: 0.4pt + muted)
  })
  quarto-article(..rest)[
    #align(center)[
      #set par(justify: false)
      #block(below: 1.3em, text(size: 1.6em, weight: "bold", fill: accent, title))
      #if subtitle != none { block(below: 1.3em, text(size: 1.15em, fill: muted, subtitle)) }
      #names.join(", ") #if date != none [ #h(0.4em) · #h(0.4em) #date ]
    ]
    #if abstract != none {
      block(above: 1.6em, below: 1.8em, inset: (x: 2.2em, y: 1em),
        stroke: (top: 0.6pt + accent, bottom: 0.6pt + accent))[
        #set text(size: 0.95em)
        #align(center, text(weight: "bold", fill: accent, abstract-title))
        #abstract
      ]
    }
    #doc
  ]
}