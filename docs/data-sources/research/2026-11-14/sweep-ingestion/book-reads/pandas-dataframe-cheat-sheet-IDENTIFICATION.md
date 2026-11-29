# Extraction: Anonymous (Mark Graph), Cheat Sheet: The pandas DataFrame Object - IDENTIFICATION

## Bibliographic identity
- Title: "Cheat Sheet: The pandas DataFrame Object", a two-column printed cheat sheet.
- Author and version line, from the final page: "Version 30 April 2017 - [Draft - Mark Graph - mark dot the dot graph at gmail dot com - @Mark_Graph on twitter]". Error reports are directed to markthegraph@gmail.com, with a note defending Australian-English spelling conventions.
- Vintage statement, from the final page: "This cheat sheet was last updated with Python 3.6 and pandas 0.19.2 in mind."
- Publisher: none; self published draft circulated as a PDF.
- PDF pages: 12 (per intake). The final sheet page is numbered 12. Extracted text: 85,407 chars per intake; 85,241 chars as read on disk in this pass.
- Completeness verdict: COMPLETE as a cheat sheet. It opens with Preliminaries and the conceptual model diagram and closes with Basic Statistics, the version and error contact block, and the author's closing joke disclaimer (the sheet was "cobbled together by tireless bots roaming the dark recesses of the Internet"). Nothing is truncated.

## Chapter map
- No chapters; the sheet is organized as two-column topical sections. In order as extracted: Preliminaries (recommended imports: numpy as np, matplotlib.pyplot as plt, pandas as pd, DataFrame and Series from pandas; PYTHONSTARTUP note). Cheat sheet conventions (symbol key: s Series, df DataFrame, idx Index, t tuple, l list, b Boolean, i integer, a numpy array, st string, d dictionary). The conceptual model (DataFrame as a two-dimensional table of Series with a column index df.columns and a row index df.index).
- Get your data into a DataFrame: empty DataFrame, read_csv with header, index_col, quotechar, sep and na_values arguments, inline CSV text via io.StringIO, Excel files via pd.ExcelFile and parse per sheet, and MySQL via pymysql, SQLAlchemy create_engine and pd.read_sql_table.
- Selection and indexing sections (the bulk of the sheet): selecting columns, selecting columns with Python attributes, selecting rows using isin over multiple columns, selecting rows using an index, selecting a cell by row and column labels, selecting and slicing on labels, selecting a cell by integer position, selecting a range of cells by integer position, boolean filtering of the form df[df['col'] > 0.5], and column deletion.
- Grouping section (GroupBy operations), reshaping and manipulation material, string methods (str.replace, str.extract with a capture pattern, endswith tests), date and index filtering examples (for example filtering on df.index.month), and a closing Basic Statistics section.

## Full-depth extraction
- Identification dossier, per assignment; the section level account above is the extraction. Three content points carry the assessment.
- Vintage marker 1, decisive: the sheet teaches the .ix indexer. A full text count finds 9 occurrences of .ix against 31 occurrences of .loc and .iloc combined. The .ix hybrid label and position indexer was deprecated in pandas 0.20 and removed in pandas 1.0; its presence as a taught method dates the sheet to the pre-0.20 era, consistent with its own pandas 0.19.2 version line.
- Vintage marker 2: the Basic Statistics section still lists df.mad() (mean absolute deviation) among the key stats methods alongside df.corr(), df.cov(), df.kurt(), df.sem() and df.var(). The mad method was later deprecated and removed from pandas, a second independent date stamp.
- Still valid content: the import conventions, the DataFrame and Series conceptual model, read_csv argument patterns, value_counts, pd.crosstab, describe, quantile with an explicit quantile list (the sheet uses [0.05, 0.25, 0.5, 0.75, 0.95]), rank, and np.histogram binning examples all remain correct in current pandas. The selection material is correct wherever it uses .loc, .iloc or boolean masks, and wrong or fatal wherever it uses .ix.
- TRANSFER: as a quick orientation to DataFrame anatomy for a new reader, the conceptual model page is still good. As a copy and paste reference it is unsafe: any snippet containing .ix raises an AttributeError on modern pandas, and df.mad() no longer exists.
- IMPLEMENTATION: do not circulate this sheet as a working reference. If it is kept, annotate the .ix and mad entries as removed APIs and point readers to .loc and .iloc, which the sheet itself already documents.

## Honest scope
- Grade: C as a historical quick reference, F as a current working reference without annotation. In 2017 this was a genuinely useful one document summary of the DataFrame API; in current pandas a meaningful share of its indexing advice fails at runtime.
- Keep it for: the conceptual model, the read_csv and Excel loading patterns, and as a dated artifact showing the pre-0.20 pandas API surface. Superseded for daily use by the current pandas documentation and by the data analysis texts already on this shelf.
