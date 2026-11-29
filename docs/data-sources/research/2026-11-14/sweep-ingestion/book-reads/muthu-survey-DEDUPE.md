# Dedupe Note: Muthu-Survey.pdf (Princeton COS598B copy) is the writeup already dossiered

## Identification

- File supplied: ~/workspace/user/files/Muthu-Survey.pdf, from the Princeton COS598B course bibliography (cs.princeton.edu/courses/archive/spr04/cos598B/bib/Muthu-Survey.pdf). Local copy: links-2026-11-28/muthu-survey-princeton.pdf (279,028 bytes, 39 pages, PDF 1.2, produced from a dvips file "first.dvi" via AFPL Ghostscript 8.0, stamp 25 February 2004). Extracted text: text/muthu-survey-princeton.txt (1,997 lines, 140,786 characters).
- What it is: S. Muthukrishnan, "Data Streams: Algorithms and Applications", the author's free writeup version of the survey (title page: author at Rutgers University and AT&T Labs-Research; footnote: "This writeup will be periodically updated at my website which can be found by typing 'adorisms' in Google search"). Contents: 1 Introduction (two puzzles), 2 Map, 3 Data Stream Phenomenon, 4 Data Streaming: Formal Aspects, 5 Foundations, 6 Streaming Systems, 7 New Directions, 8 Concluding Remarks, 9 Acknowledgements; references 1 to 124.

## Dedupe verdict: SAME document as the version already read and dossiered

The earlier dossier data-streams-EXTRACTION.md covers this exact writeup, acquired from CiteSeerX (pdf/data-streams-citeseerx.pdf, 293,735 bytes, 39 pages, PDF 1.3, created 1 February 2008; text/data-streams.txt, 1,997 lines, 140,827 characters). Evidence:

- Same title, author, affiliations, writeup footnote, chapter structure and reference list (1-124) in both files; same page count (39).
- Extracted texts have identical line counts (1,997 lines each). A full diff runs to 132 changed lines, and every change is a rendering artifact of the two different Ghostscript productions: the epsilon glyph extracted as a control character in the Princeton file versus the modifier letter in the CiteSeerX file, and formula spacing differences (for example "xj1 ... xji" versus "xj 1 ... xj i"). After stripping spaces and the epsilon glyph from both texts, the residual diff falls to 90 lines of the same glyph/spacing class. No sentence, theorem, section or reference differs in substance.
- Both files lack the Count-Min sketch identically: grep for "Count-Min"/"Count Min" returns 0 in the Princeton text, matching the earlier dossier's verified finding for the CiteSeerX copy.
- The two PDFs are different renderings (2004 Princeton course copy versus 2008 CiteSeerX copy; different producers and byte sizes, MD5 53f6c76e72c8d8a471ca68dc20ff9ab1 for the Princeton file versus 6847b76827bfb97d4e1cc96ba0617bdc for the CiteSeerX file), so this is a duplicate of content, not a duplicate file.

## Relation to the monograph

This writeup is the earlier, shorter survey (2003-2004 circulation) from which the published monograph was updated: the monograph's abstract names it as reference [173] ("an updated version of [173]"). The full monograph text was acquired and dossiered separately tonight (muthukrishnan-data-streams-monograph-EXTRACTION.md, from the IISc copy stream_book.pdf): 67 manuscript pages, 219 references, a third opening puzzle, and the Count-Min treatment this writeup lacks. No separate extraction dossier was written for the Princeton copy, because everything in it is already covered, at greater depth where the monograph expands it, by the two existing dossiers.
